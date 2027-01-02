"""按场景缓存画面。模型、动作、机位和口型未变时可复用。"""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from . import ASSETS, CACHE, ENGINE, ROOT, catalog
from . import eevee
from .eevee import RenderError


def used(job):
    cast, sets = catalog("cast"), catalog("sets")
    keys = {"props/" + p["id"] for p in job["items"]}
    keys.update("sets/" + m[0] for m in sets[job["set"]]["modules"])
    for actor in job["actors"]:
        keys.update(w["asset"] for w in cast[actor]["wear"])
    return sorted(keys)


@lru_cache(None)
def environment(blender):
    stat = blender.stat()
    digest = sha256(f"{blender}:{stat.st_size}:{stat.st_mtime_ns}".encode())
    for path in sorted(eevee.SCENE.glob("*.py")):
        digest.update(path.read_bytes())
    for name in ("blender/rbx_import.py", "bounce/render/sets.py", "bounce/render/sets_school.py"):
        src = ENGINE / name
        if not src.is_file():
            raise RenderError("缺少 Blender 片场文件，请重新运行本地安装命令")
        digest.update(src.read_bytes())
    modules = ("__init__", "eevee", "qianwen")
    for base in ("red", "mia"):
        for file in sorted((ENGINE / "assets/avatars_classic" / base).glob("*")):
            if file.is_file():
                digest.update(file.read_bytes())
    for module in modules:
        digest.update((ROOT / "studio" / (module + ".py")).read_bytes())
    return digest.digest()


@lru_cache(None)
def textures(face):
    digest = sha256()
    for path in sorted((ASSETS / "cast/eyes").glob(face + "_*.png")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    if face == "qlook":
        digest.update((ASSETS / "cast/qianwen_badge.png").read_bytes())
    return digest.hexdigest()


def cache_key(job, blender):
    cast, props, sets = (catalog(k) for k in ("cast", "props", "sets"))
    state = dict(job)
    state.pop("name")
    if "glm" in job["actors"]:
        state["fox"] = sha256((ROOT / "studio/glm.py").read_bytes()).hexdigest()
    state["set"] = sets[job["set"]], job["set"]
    state["cast"] = [(k, cast[k], textures(cast[k]["face"])) for k in job["actors"]]
    state["specs"] = [props[item["id"]] for item in job["items"]]
    state["models"] = {k: sha256(Path(p).read_bytes()).hexdigest() for k, p in job["models"].items()}
    return sha256(environment(blender) + json.dumps(state, sort_keys=True).encode()).hexdigest()[:24]


def shoot(jobs, models, width, samples, parallel, backend="blender"):
    if backend != "blender":
        raise ValueError("请使用 Blender EEVEE")
    blender = eevee.find_blender()
    if not blender:
        raise RenderError("找不到 Blender 5.x，请运行本地安装命令或设置 BLENDER 可执行文件路径")
    if parallel is None:
        parallel = 1
    parent = CACHE / "scenes"
    parent.mkdir(exist_ok=True, parents=True)

    def one(job):
        job.update(
            resolution=[width, width * 16 // 9], samples=samples, models={k: models[k] for k in used(job)}
        )
        job["backend"] = backend
        key = cache_key(job, blender)
        dst = parent / key
        paths = [dst / f"{i + 1:04}.jpg" for i in range(len(job["frames"]))]
        if all(f.is_file() and f.stat().st_size for f in paths):
            print(f"{job['name']} · 复用 {len(paths)} 帧 · BLENDER", flush=True)
            return paths
        print(f"{job['name']} · {job['set']} · 渲染 {len(paths)} 帧 · BLENDER", flush=True)
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            work = Path(temp)
            eevee.scene(blender, job, work)
            dst.mkdir(exist_ok=True)
            for f in paths:
                (work / f.name).replace(f)
        return paths

    with ThreadPoolExecutor(parallel) as pool:
        return [p for frames in pool.map(one, jobs) for p in frames]
