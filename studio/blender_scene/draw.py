"""在 EEVEE 中连续渲染一场戏，每个 GLB 模型只导入一次。"""
# ruff: noqa: E402

import json
from math import radians, tan
from pathlib import Path
import sys
import bpy
import gpu
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio import ENGINE, catalog
from studio.blender_scene import optics

sys.path[:0] = [str(ENGINE / p) for p in ("blender", "bounce/render")]
import rbx_import
import sets
from studio.blender_scene import wardrobe, locations

args = sys.argv[sys.argv.index("--") + 1 :]
job = json.loads(Path(args[0]).read_text(encoding="utf8"))
out = Path(args[0]).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = job["resolution"]
scene.render.resolution_percentage = 100
scene.render.fps = job["fps"]
scene.frame_start, scene.frame_end = 1, len(job["frames"])
scene.eevee.taa_render_samples = job["samples"]
scene.eevee.shadow_ray_count = 1
scene.eevee.shadow_step_count = 6
scene.eevee.shadow_resolution_scale = 0.5
scene.eevee.use_fast_gi = True
scene.eevee.fast_gi_distance = 6
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.27
scene.render.film_transparent = False
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 98
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = str(out) + "/"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.rotation_mode = "QUATERNION"
library = {}


def load(key):
    root = bpy.data.objects.new(key, None)
    scene.collection.objects.link(root)
    if key not in library:
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=job["models"][key])
        meshes = [ob for ob in scene.objects if ob not in before and ob.type == "MESH"]
        if not meshes or any(ob.parent for ob in meshes):
            raise ValueError(f"{key} 需要无父级的网格节点 GLB")
        # 缓存模板，后续实例共用网格，各自调整位置。
        library[key] = [(ob.name, ob.data, ob.matrix_world.copy()) for ob in meshes]
        for ob in meshes:
            ob.parent = root
    else:
        for name, mesh, matrix in library[key]:
            ob = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(ob)
            ob.parent = root
            ob.matrix_local = matrix
    return root


look = sets.look_for(catalog("sets")[job["set"]]["look"])
locations.build(sets, job["set"], load)
sets.finish(look)
optics.build_compositor(scene, look)
dof = look.get("dof")
cam.data.dof.use_dof = bool(dof)
rigs = {}
for key, base in job["actors"].items():
    folder = ENGINE / "assets/avatars_classic" / base
    rig = rbx_import.import_avatar(str(folder), key)
    rig["root"].rotation_mode = "XYZ"
    rigs[key] = rig
    wardrobe.dress(rig, key, load)

props = catalog("props")
animations = []
for item in job["items"]:
    key = item["id"]
    spec = props[key]
    root = load("props/" + key)
    if "hand" in item:
        root.parent = rigs[item["hand"]]["parts"][item.get("bone", "Right Arm")]
        loc, rot = spec["offset"], spec["rotation"]
    else:
        loc, rot = (0, 0, 0), (0, 0, 0)
    root.location = item.get("at", loc)
    root.rotation_euler = tuple(map(radians, item.get("rotation", rot)))
    root.scale = (item.get("scale", spec.get("scale", 1)),) * 3
    if "open" in item:
        from studio.blender_scene import pod

        animations.append((pod.init(root), *item["open"]))


def apply_frame(scene, *_):
    fr = job["frames"][scene.frame_current - 1]
    t = fr["t"]
    c = fr["cam"]
    sets.update_cutaways(c["pos"], c["target"])
    cam.location = c["pos"]
    cam.rotation_quaternion = optics.cam_quat(c["pos"], c["target"], c["roll"])
    cam.data.angle = radians(c["fov"])
    cam.data.shift_x, cam.data.shift_y = c["sx"], c["sy"]
    if dof:
        dist = (Vector(c["pos"]) - Vector(c["target"])).length
        px = optics.interp(dof, 2 * dist * tan(cam.data.angle / 2))
        cam.data.dof.focus_distance = dist
        cam.data.dof.aperture_fstop = optics.auto_fstop(dist, c["fov"], px, job["resolution"]) or 64
    for key, st in fr["actors"].items():
        rig = rigs[key]
        visible = st.get("vis", True)
        if visible != rig.get("visible", True):
            for obj in rig["root"].children_recursive:
                obj.hide_render = not visible
            rig["visible"] = visible
        rig["root"].location = st["loc"]
        rig["root"].rotation_euler = (0, 0, st["yaw"])
        for part, euler in st["joints"].items():
            joint = rig["joints"][part]
            joint.rotation_mode = job["joint_order"].get(part, "XYZ")
            joint.rotation_euler = euler
        wardrobe.update(rig, key, st, t)
    for drive, start, end in animations:
        drive(min(1, max(0, (t - start) / (end - start))))


bpy.app.handlers.frame_change_pre.append(apply_frame)
scene.frame_set(1)
bpy.ops.render.render(animation=True)
print(
    "TOWN_EEVEE",
    bpy.app.version_string,
    gpu.platform.backend_type_get(),
    gpu.platform.renderer_get(),
    flush=True,
)
