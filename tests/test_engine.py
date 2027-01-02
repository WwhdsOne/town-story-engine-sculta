from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np

from studio import ASSETS, ROOT, FPS, catalog
from studio.export import captions, write_frames
from studio.models import compile_all, verify
from studio.plan import STEP, HZ, MOTIONS, bake, from_text, read, validate
from studio.shoot import cache_key, used


class Production(unittest.TestCase):
    def test_frame_stream(self):
        stream = BytesIO()
        write_frames(stream, lambda i: bytes([i]), iter(range(19)))
        self.assertEqual(stream.getvalue(), bytes(range(19)))
        with self.assertRaises(ValueError):
            write_frames(stream, bytes, [0, -1])

    def test_cast_faces_sets_and_props(self):
        cast, sets, props = [catalog(k) for k in ("cast", "sets", "props")]
        self.assertTrue(
            {"user", "user2", "qianwen", "gemini", "gpt", "deepseek", "grok", "glm", "doubao", "claude"}
            <= cast.keys()
        )
        all_files = set()
        for role in cast.values():
            all_files.update(w["asset"] for w in role["wear"])
            self.assertEqual(len(list((ASSETS / "cast/eyes").glob(role["face"] + "_*.png"))), 15)
        for scene in sets.values():
            all_files.update("sets/" + r[0] for r in scene["modules"])
        all_files.update("props/" + key for key in props)
        for key in all_files:
            self.assertTrue((ASSETS / (key + ".glb")).is_file(), key)
        self.assertTrue({"invitation", "pod", "promise", "pen"} <= props.keys())
        self.assertGreaterEqual(len(all_files), 35)

    def test_showcase(self):
        script = read(ROOT / "examples/reel.json")
        validate(script)
        roles = set()
        for scene in script["scenes"]:
            job, lines, audio = bake(scene)
            roles.update(job["actors"])
            self.assertTrue(used(job))
            self.assertEqual(len(audio), len(job["frames"]) * STEP)
            self.assertNotEqual(job["frames"][0]["cam"], job["frames"][8]["cam"])
            self.assertEqual(len({fr["cut"] for fr in job["frames"]}), len(scene["shots"]))
            for a, b, who, _ in lines:
                self.assertIn(who, job["actors"])
                self.assertTrue(0 <= a < b <= len(job["frames"]))
        self.assertTrue(set(catalog("cast")) <= roles)
        self.assertTrue(set(catalog("sets")) <= {s["set"] for s in script["scenes"]})

    def test_director_and_motion(self):
        script = from_text("@lab\n我：你好？\n千问大小姐：你好！\n\n@vows\n用户 2.0：我愿意。")
        validate(script)
        self.assertEqual(len(script["scenes"]), 2)
        spec = script["scenes"][1]
        for motion in MOTIONS:
            with self.subTest(motion=motion):
                spec["shots"][0].update(motion=motion, to=[0, 2], duration=1.5)
                validate(script)
                job, _, _ = bake(spec)
                self.assertEqual(len(job["frames"]), int(1.5 * FPS))
                json.dumps(job, allow_nan=False)
                if motion in ("walk", "run"):
                    self.assertGreater(job["frames"][-1]["actors"]["user2"]["loc"][1], 1.5)

    def test_invalid_inputs(self):
        for field, value in [
            ("actor", "x"),
            ("motion", "missing"),
            ("camera", [1]),
            ("voice", "../test.wav"),
            ("duration", 0),
        ]:
            script = from_text("user：你好")
            script["scenes"][0]["shots"][0][field] = value
            with self.assertRaises(ValueError):
                validate(script)
        for item in [{"id": "pod", "hand": "user"}, {"id": "pod", "open": [2, 1]}, {"id": "missing"}]:
            script = from_text("user：你好")
            script["scenes"][0]["props"] = [item]
            with self.assertRaises(ValueError):
                validate(script)

    def test_mouth_follows_wav(self):
        scene = from_text("我：你好，今天有空吗？")["scenes"][0]
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "001.wav"
            with wave.open(str(file), "wb") as f:
                f.setparams((1, 2, HZ, 0, "NONE", ""))
                raw = np.zeros(HZ, dtype="<i2")
                raw[: HZ // 2] = 8300
                f.writeframes(raw.tobytes())
            job, parts, audio = bake(scene, voice_dir=Path(d))
            self.assertEqual(len(job["frames"]) * STEP, len(audio))
            lips = [frame["actors"]["user"]["talk"] for frame in job["frames"]]
            self.assertGreater(lips[6], 0.4)
            self.assertEqual(lips[20], 0)
            self.assertEqual(list(captions(parts))[-1][1], len(lips))
            scene["shots"][0]["duration"] = 0.6
            with self.assertRaises(ValueError):
                bake(scene, voice_dir=Path(d))

    @patch("studio.shoot.environment", return_value=b"same-renderer")
    def test_scene_cache(self, _env):
        scene = read(ROOT / "examples/quick.json")["scenes"][0]
        job, _, _ = bake(scene)
        job["models"] = {k: ASSETS / (k + ".glb") for k in used(job)}
        old = cache_key(job, Path("blender"))
        job["name"] = "renumbered"
        self.assertEqual(cache_key(job, Path("blender")), old)
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "invitation.glb"
            model.write_bytes(job["models"]["props/invitation"].read_bytes())
            job["models"]["props/invitation"] = model
            self.assertEqual(cache_key(job, Path("blender")), old)
            model.write_bytes((ASSETS / "props/pen.glb").read_bytes())
            self.assertNotEqual(cache_key(job, Path("blender")), old)

    @patch("subprocess.Popen", side_effect=AssertionError("模型检查不应启动外部程序"))
    def test_models_ready_without_compiler(self, _spawn):
        models = compile_all()
        self.assertGreaterEqual(len(models), 35)
        for key, path in models.items():
            self.assertEqual(Path(path), ASSETS / (key + ".glb"))

    def test_glb_verifier(self):
        with tempfile.TemporaryDirectory() as d:
            fn = Path(d) / "broken.glb"
            fn.write_bytes(b"glTF")
            with self.assertRaises(ValueError):
                verify(fn)
            fn.write_bytes(b"wrong header" * 5)
            with self.assertRaises(ValueError):
                verify(fn)
