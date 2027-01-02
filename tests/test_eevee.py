"""不依赖系统图形设备，验证 Blender 探测和渲染进程交付。"""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from studio import eevee
from studio.eevee import RenderError


class Eevee(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.exe = self.root / "Blender 5"
        self.exe.touch()
        self.job = {"frames": [{}, {}]}

    def test_probe_excludes_incompatible_or_unresponsive_executables(self):
        broken, old = self.root / "broken", self.root / "old"
        broken.touch()
        old.touch()
        with (
            patch.object(eevee, "_candidates", return_value=[broken, old, self.exe]),
            patch(
                "studio.eevee.subprocess.run",
                side_effect=[
                    subprocess.TimeoutExpired("broken", 1),
                    subprocess.CompletedProcess([], 0, b"Blender 4.5.0"),
                    subprocess.CompletedProcess([], 0, b"Blender 5.3.1"),
                ],
            ),
        ):
            self.assertEqual(eevee.find_blender(), self.exe.resolve())

    def fake(self, log, code=0):
        def invoke(args, *, stdin, stdout, stderr):
            self.assertIn("--factory-startup", args)
            self.assertIn("--disable-autoexec", args)
            stdout.write(log)
            return subprocess.CompletedProcess(args, code)

        return patch("studio.eevee.subprocess.run", side_effect=invoke)

    def test_success_requires_every_frame(self):
        with self.fake(b"TOWN_EEVEE 5.3.1 METAL Metal API\n"):
            (self.root / "0001.jpg").write_bytes(b"1")
            (self.root / "0002.jpg").touch()
            with self.assertRaisesRegex(RenderError, "2"):
                eevee.scene(self.exe, self.job, self.root)
            (self.root / "0002.jpg").write_bytes(b"2")
            eevee.scene(self.exe, self.job, self.root)

    def test_reject_callback_errors_even_if_blender_exits_zero(self):
        log = b"Traceback (most recent call last)\nBad pose\nTOWN_EEVEE fake\n"
        with self.fake(log), self.assertRaisesRegex(RenderError, "Bad pose"):
            eevee.scene(self.exe, self.job, self.root)

    def test_device_failure(self):
        with self.fake(b"driver unavailable", 1), self.assertRaisesRegex(RenderError, "driver unavailable"):
            eevee.scene(self.exe, self.job, self.root)
