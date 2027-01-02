"""校验 Blender 直接导入的 GLB 和角色、场景、道具索引。"""

import json
import struct

from . import ASSETS, catalog


def verify(path):
    with path.open("rb") as f:
        header = f.read(20)
        if len(header) != 20:
            raise ValueError(f"GLB 文件头不完整 {path}")
        magic, version, size, length, chunk = struct.unpack("<4sIII4s", header)
        if (magic, version, size, chunk) != (b"glTF", 2, path.stat().st_size, b"JSON"):
            raise ValueError(f"GLB 文件损坏 {path}")
        if not 0 < length <= size - 20:
            raise ValueError(f"GLB 描述长度错误 {path}")
        gltf = json.loads(f.read(length))
        if not isinstance(gltf, dict) or not gltf.get("meshes") or not gltf.get("nodes"):
            raise ValueError(f"模型为空 {path}")
        if any("uri" in part for k in ("buffers", "images") for part in gltf.get(k, [])):
            raise ValueError(f"模型必须内嵌全部网格和贴图 {path}")


def compile_all():
    """保留旧分集的入口名。模型已是成品，无需调用外部编译器。"""
    files = sorted(ASSETS.glob("*/*.glb"))
    sources = {p.relative_to(ASSETS).with_suffix("").as_posix(): p for p in files}
    for kind in ("cast", "sets", "props"):
        if not any(key.startswith(kind + "/") for key in sources):
            raise ValueError(f"缺少 GLB 模型 {kind}")
        entries = catalog(kind)
        for key, record in entries.items():
            if kind == "cast":
                keys = [piece["asset"] for piece in record["wear"]]
                for style in ("blink", "pout", "shock", "shy", "smile"):
                    for level in range(3):
                        image = ASSETS / "cast/eyes" / f"{record['face']}_{style}{level}.png"
                        if not image.is_file():
                            raise ValueError(f"缺少表情 {image}")
            elif kind == "sets":
                keys = ["sets/" + row[0] for row in record["modules"]]
            else:
                keys = ["props/" + key]
                if record["hand"] and not all(len(record[k]) == 3 for k in ("offset", "rotation")):
                    raise ValueError(f"道具握点错误 {key}")
            missing = set(keys) - sources.keys()
            if missing:
                raise ValueError(f"{key} 缺少 {missing}")
        if kind == "props" and set(entries) != {p.stem for p in files if p.parent.name == kind}:
            raise ValueError("道具目录和 index.json 不一致")
    for path in files:
        verify(path)
    print(f"Blender · 已核对 {len(files)} 个 GLB 模型", flush=True)
    return {key: str(path) for key, path in sources.items()}
