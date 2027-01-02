"""用空目录验证逐场缓存和 Blender 失败时的清理。"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import ASSETS, eevee, shoot


class BlenderScenes(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(shoot, "CACHE", self.root))
        self.enterContext(patch.object(shoot, "environment", return_value=b"binary"))
        self.find = self.enterContext(
            patch.object(eevee, "find_blender", return_value=self.root / "blender")
        )
        self.render = self.enterContext(patch.object(eevee, "scene", side_effect=self.draw))
        self.frame = {"actors": {"glm": {"talk": 0.1}}}
        self.job = dict(name="test", set="vows", actors=["glm"], items=[], frames=[self.frame])
        self.models = {k: ASSETS / (k + ".glb") for k in shoot.used(self.job)}

    def draw(self, executable, job, work):
        self.assertFalse(list(work.glob("*.jpg")))
        (work / "0001.jpg").write_bytes(b"frame")

    def capture(self, width=360, samples=1):
        return shoot.shoot([self.job], self.models, width, samples, None)[0]

    def test_scene_cache_reuse_and_invalidation(self):
        first = self.capture()
        self.models["props/pod"] = self.root / "unused.glb"
        self.assertEqual(first, self.capture())
        self.assertEqual(self.render.call_count, 1)
        first.write_bytes(b"")
        self.assertEqual(self.capture().read_bytes(), b"frame")
        self.assertEqual(self.render.call_count, 2)
        self.frame["actors"]["glm"]["talk"] = 0.8
        self.assertEqual(len({first, self.capture(), self.capture(720), self.capture(samples=3)}), 4)

    def test_missing_blender(self):
        self.find.return_value = None
        with self.assertRaisesRegex(eevee.RenderError, "Blender 5"):
            self.capture()
        self.render.assert_not_called()

    def test_interrupted_render_does_not_poison_cache(self):
        def fail(*args):
            self.draw(*args)
            raise eevee.RenderError("device lost")

        self.render.side_effect = fail
        with self.assertRaisesRegex(eevee.RenderError, "device lost"):
            self.capture()
        self.assertFalse(list(self.root.rglob("*.jpg")))
        self.render.side_effect = self.draw
        self.assertEqual(self.capture().read_bytes(), b"frame")

    def test_default_concurrency(self):
        with patch("studio.shoot.ThreadPoolExecutor", wraps=ThreadPoolExecutor) as pool:
            self.capture()
            pool.assert_called_once_with(1)
            shoot.shoot([], {}, 540, 6, 3)
            pool.assert_called_with(3)
