"""Town Story Engine · Blender Edition 本地制作工具。"""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "vendor/town-story-engine"
ASSETS = ROOT / "assets"
CACHE = ROOT / ".cache"
FPS = 24


def catalog(kind):
    return json.loads((ASSETS / kind / "index.json").read_text(encoding="utf-8"))
