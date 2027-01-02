"""在 Blender 后台检查实际骨架、口型和附件动画，无需图形设备。"""

from pathlib import Path
import subprocess
import sys
import unittest


class Runtime(unittest.TestCase):
    def test_blender_rigs(self):
        from studio.eevee import find_blender

        blender = find_blender()
        if not blender:
            self.skipTest("需要 Blender 5.x 验证角色装配")
        subprocess.run(
            [
                blender,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            check=True,
            timeout=120,
        )


def check_rigs():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from studio import ASSETS, ENGINE, catalog
    from studio.blender_scene import pod, wardrobe

    sys.path.insert(0, str(ENGINE / "blender"))
    import rbx_import

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    def load(key):
        root = bpy.data.objects.new(key, None)
        scene.collection.objects.link(root)
        bpy.ops.import_scene.gltf(filepath=str(ASSETS / (key + ".glb")))
        for obj in bpy.context.selected_objects:
            assert obj.type == "MESH" and not obj.parent
            obj.parent = root
        assert root.children
        return root

    for actor, spec in catalog("cast").items():
        folder = ENGINE / "assets/avatars_classic" / spec["base"]
        rig = rbx_import.import_avatar(str(folder), actor)
        wardrobe.dress(rig, actor, load)
        assert len(rig["wearables"]) == len(spec["wear"])
        state = {"face": "joy", "joints": {"Left Leg": [0], "Right Leg": [0]}}
        if actor == "glm":
            assert sorted(sign for sign, ear in rig["flutter"]) == [-1, 1]
            assert all(ear.parent == rig["parts"]["Head"] for _, ear in rig["flutter"])
            assert len(rig["wave"]) == 1 and rig["wave"][0].parent == rig["parts"]["Torso"]
        moving = [ear for _, ear in rig["flutter"]] + rig["wave"]
        rest = None
        for level, volume in enumerate((0.0, 0.3, 0.9)):
            state["talk"] = volume
            wardrobe.update(rig, actor, state, level * 0.25)
            assert rig["qface"].image == rig["qimages"]["blink", level]
            pose = [tuple(part.rotation_euler) for part in moving]
            if rest is not None:
                assert all(a != b for a, b in zip(pose, rest, strict=True))
            else:
                rest = pose

    capsule = load("props/pod")
    animate = pod.init(capsule)
    for progress in (1, 0.5, 0, 1):
        animate(progress)
        for sign, name in ((-1, "PodLeft"), (1, "PodRight")):
            assert abs(bpy.data.objects[name].location.x - sign * 2.57 * progress) < 0.0001


if __name__ == "__main__":
    check_rigs()
