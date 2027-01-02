"""模拟两个平台的安装与无 GPU 试拍，另用可用的 Blender 打开实装模型。"""

import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from studio import ASSETS, catalog, eevee, shoot

source = Path(__file__).resolve().parents[1] / "skills/town-studio/scripts/install.py"
spec = importlib.util.spec_from_file_location("town_install", source)
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


class BlenderSetup(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "小镇 测试"
        self.tools = root / ".cache/studio"
        self.engine = root / "vendor/town-story-engine"
        self.tools.mkdir(parents=True)
        self.engine.mkdir(parents=True)
        self.enterContext(patch.multiple(install, ROOT=root, TOOLS=self.tools, ENGINE=self.engine))
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("BLENDER", None)
        self.fetch = self.enterContext(patch.object(install, "fetch"))
        self.assets = [
            "blender/rbx_import.py",
            "blender/props.py",
            "bounce/render/sets.py",
            "bounce/render/sets_school.py",
        ]
        for part in self.assets:
            path = self.engine / part
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"custom")

    def test_existing_installation_and_intel_need_no_download(self):
        candidate = self.tools.parent / "custom"
        candidate.write_bytes(b"existing")
        find = Mock(return_value=candidate)
        install.prepare_blender("x86_64", find)
        find.assert_called_once_with()
        install.prepare_blender("arm64", find)
        self.assertEqual(find.call_count, 2)
        with self.assertRaisesRegex(ValueError, "Blender 5"):
            install.prepare_blender("x86_64", lambda: None)
        self.assertEqual(os.environ["BLENDER"], str(candidate))
        self.assertEqual(candidate.read_bytes(), b"existing")
        self.fetch.assert_not_called()

    def test_windows_zip_preserves_layout_and_unicode(self):
        def download(url, path, digest):
            self.assertEqual(url, install.BLENDER_URL + path.name)
            self.assertEqual((path.name, digest), install.BLENDER_ARCHIVES["win64"])
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(path.stem + "/blender.exe", b"exe")
                archive.writestr(path.stem + "/5.3/python/lib/test.py", b"lib")

        self.fetch.side_effect = download
        with patch("subprocess.check_output", return_value=b"Blender 5.3.1\r\n"):
            install.prepare_blender("win64", lambda: None)
        folder = self.tools / "blender"
        self.assertEqual(Path(os.environ["BLENDER"]), folder / "blender.exe")
        self.assertEqual((folder / "5.3/python/lib/test.py").read_bytes(), b"lib")

    def test_rejects_escaping_zip_paths(self):
        archive = self.tools / "package.zip"
        for path in ("../outside", "D:/outside", r"..\outside", "/outside"):
            with self.subTest(path=path):
                with zipfile.ZipFile(archive, "w") as package:
                    package.writestr("package/" + path, b"invalid")
                with self.assertRaises(ValueError):
                    install.unpack_windows(archive, self.tools / "tmp")

    def test_dmg_detaches_after_copy_failure(self):
        failure = subprocess.CalledProcessError(1, "ditto")
        with patch.object(install, "run", side_effect=[None, failure, None]) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                install.prepare_blender("arm64", lambda: None)
        attach, copy, detach = [call.args for call in run.call_args_list]
        self.assertIn("-readonly", attach)
        self.assertIn("-nobrowse", attach)
        self.assertEqual(copy[1], attach[-1] / "Blender.app")
        self.assertEqual(detach, ("/usr/bin/hdiutil", "detach", attach[-1]))
        self.assertFalse((self.tools / "blender").exists())

    def test_download_failure_and_existing_directory_are_non_destructive(self):
        self.fetch.side_effect = ValueError("SHA-256 mismatch")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            install.prepare_blender("arm64", lambda: None)
        self.fetch.assert_called_once()
        self.assertFalse((self.tools / "blender").exists())
        existing = self.tools / "blender"
        existing.mkdir()
        data = existing / "custom"
        data.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            install.prepare_blender("win64", lambda: None)
        self.fetch.assert_called_once()
        self.assertEqual(data.read_bytes(), b"keep")
        self.assertNotIn("BLENDER", os.environ)

    def test_old_archive_only_repairs_missing_scene_modules(self):
        def download(url, path, digest):
            with tarfile.open(path, "w:gz") as archive:
                for filename in self.assets + ["bounce/render/setlib/cafe.py", "unrelated.txt"]:
                    member = tarfile.TarInfo(f"town-story-engine-{install.UPSTREAM}/{filename}")
                    member.size = 4
                    archive.addfile(member, io.BytesIO(b"data"))

        self.fetch.side_effect = download
        missing = self.engine / "bounce/render/sets_school.py"
        missing.unlink()
        install.blender_assets()
        install.blender_assets()
        self.fetch.assert_called_once()
        self.assertEqual(missing.read_bytes(), b"data")
        self.assertEqual((self.engine / "bounce/render/setlib/cafe.py").read_bytes(), b"data")
        self.assertEqual((self.engine / "bounce/render/sets.py").read_bytes(), b"custom")
        self.assertFalse((self.engine / "unrelated.txt").exists())

    def test_preview_stops_on_blender_error(self):
        for arch, name in (("arm64", "Blender.app/Contents/MacOS/Blender"), ("win64", "blender.exe")):
            with self.subTest(arch=arch):
                executable = self.tools / name
                find = Mock(return_value=executable)
                install.prepare_blender(arch, find)
                with (
                    patch.object(shoot, "CACHE", self.tools / arch),
                    patch.object(shoot, "environment", return_value=b"binary"),
                    patch.object(eevee, "find_blender", find),
                    patch.object(
                        eevee, "scene", side_effect=eevee.RenderError("GPU unavailable")
                    ) as render,
                ):
                    job = dict(name="preview", set="vows", actors=[], items=[], frames=[{"t": 0}])
                    models = {"sets/arch": ASSETS / "sets/arch.glb"}
                    with self.assertRaisesRegex(eevee.RenderError, "GPU unavailable"):
                        shoot.shoot([job], models, 360, 6, None)
                    render.assert_called_once()


class InstalledBundle(unittest.TestCase):
    def test_open_cast(self):
        from studio.glm import fox

        self.assertTrue(callable(fox))
        models = [ASSETS / "cast" / f"{key}.blend" for key in catalog("cast") if key != "user"]
        for model in models:
            self.assertGreater(model.stat().st_size, 0, model)
        blender = eevee.find_blender()
        if not blender:
            self.skipTest("需要 Blender 5.x 打开试镜工程")
        subprocess.run(
            [
                blender,
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python-expr",
                """
import bpy, sys
from pathlib import Path

for path in sys.argv[sys.argv.index("--") + 1:]:
    actor = Path(path).stem
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    assert (scene.frame_start, scene.frame_end, scene.render.fps / scene.render.fps_base) == (1, 180, 24), actor
    assert bpy.data.images and all(im.packed_file for im in bpy.data.images), actor
    assert not bpy.utils.blend_paths(packed=False), actor
    head = bpy.data.objects[actor + "_Head"]
    scene.frame_set(1)
    front = head.matrix_world.col[1].copy()  # 头部局部 +Y 指向正面。
    scene.frame_set(90)
    assert head.matrix_world.col[1].dot(front) < 0, actor
    if actor == "glm":
        assert all("GLM · " + p in bpy.data.objects for p in ("左耳", "右耳", "狐尾", "白色尾尖"))
""",
                "--",
                *models,
            ],
            check=True,
            timeout=60,
        )
