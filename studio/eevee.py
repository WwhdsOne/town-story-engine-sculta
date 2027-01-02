"""从项目目录或现有安装启动 Blender EEVEE，进程退出后归还整场内存。"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from . import CACHE, ROOT

SCENE = ROOT / "studio/blender_scene"
LOCAL = CACHE / "studio/blender"


class RenderError(RuntimeError):
    """Blender 启动失败或没有交付指定画面。"""


def _candidates():
    if os.environ.get("BLENDER"):
        yield Path(os.environ["BLENDER"]).expanduser()
    mac = Path("Blender.app/Contents/MacOS/Blender")
    yield LOCAL / (mac if sys.platform == "darwin" else "blender.exe" if os.name == "nt" else "blender")
    found = shutil.which("blender")
    if found:
        yield Path(found)
    if sys.platform == "darwin":
        yield Path("/Applications") / mac
        yield Path.home() / "Applications" / mac
        yield from sorted(Path("/Applications").glob("Blender*5*.app/Contents/MacOS/Blender"), reverse=True)
    elif os.name == "nt":
        base = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Blender Foundation"
        yield from sorted(base.glob("Blender 5*/blender.exe"), reverse=True)


def find_blender():
    """合成节点按 Blender 5.x 的接口创建，不接管系统的旧版安装。"""
    for candidate in dict.fromkeys(_candidates()):
        if not candidate.is_file():
            continue
        try:
            result = subprocess.run(
                [candidate, "--version"], capture_output=True, timeout=12, stdin=subprocess.DEVNULL
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if not result.returncode and re.search(rb"(?m)^Blender 5\.", result.stdout):
            return candidate.resolve()
    return None


def scene(executable, job, folder):
    take = folder / "take.json"
    take.write_text(json.dumps(job, separators=(",", ":"), allow_nan=False), encoding="utf8")
    args = [
        executable,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "-t",
        "6",
        "--python-exit-code",
        "1",
        "-P",
        SCENE / "draw.py",
        "--",
        take,
    ]
    report = folder / "draw.log"
    with report.open("wb") as log:
        try:
            proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        except OSError as error:
            raise RenderError(f"Blender 启动失败 · {error}") from error
    lines = report.read_text(encoding="utf8", errors="replace")
    traceback = lines.find("Traceback (most recent call last)")
    finished = re.search(r"(?m)^TOWN_EEVEE (.+)$", lines)
    if proc.returncode or traceback >= 0 or not finished:
        reason = lines[traceback : traceback + 1200] if traceback >= 0 else lines[-700:]
        raise RenderError(f"Blender EEVEE 退出码 {proc.returncode} · {reason.strip()}")
    for i in range(1, len(job["frames"]) + 1):
        path = folder / f"{i:04d}.jpg"
        if not path.is_file() or not path.stat().st_size:
            raise RenderError(f"Blender EEVEE 未交付第 {i} 帧")
    print("Blender EEVEE ·", finished.group(1).strip(), flush=True)
