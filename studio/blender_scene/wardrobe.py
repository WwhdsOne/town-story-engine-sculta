"""Dress a freshly imported R6 rig. The catalog owns colors and attachment anchors."""

from math import sin, cos, pi
import bpy

from studio import ASSETS, catalog

HERE = ASSETS / "cast"
BADGE = HERE / "qianwen_badge.png"
CAST = catalog("cast")
COLORS = ("hair", "dark", "light", "navy", "cloth", "accent", "gold", "jewel")


def dress(rig, cast_id, load):
    """Attach wardrobe once, retaining the rig's local transform and collection."""
    profile = CAST[cast_id]
    _outfit(rig, profile)
    replace_wear(rig, profile["wear"], load)
    return rig


def replace_wear(rig, items, load):
    """仅替换可穿戴模型，保留面部和头发。"""
    for previous in rig.get("wearables", ()):
        for child in previous.children_recursive:
            bpy.data.objects.remove(child, do_unlink=True)
        bpy.data.objects.remove(previous, do_unlink=True)
    rig["wearables"] = []
    for item in items:
        root = load(item["asset"])
        if rig["who"] == "d" and item["asset"] == "cast/whale" and item["parent"] == "Torso":
            root.parent = rig["hem"]
        else:
            root.parent = rig["parts"][item["parent"]]
        root.location = item["loc"]
        root.rotation_euler = item.get("rot", (0, 0, 0))
        root.scale = (item["scale"],) * 3
        col = rig["collection"]
        for part in [root, *root.children_recursive]:
            if part.name not in col.objects:
                col.objects.link(part)
        rig["wearables"].append(root)
    return rig["wearables"]


def _outfit(rig, profile):
    who = profile["variant"]
    palette = profile["palette"]
    face = profile["face"]
    parts = rig["parts"]
    head, tor = parts["Head"], parts["Torso"]
    col = rig["collection"]
    for ob in list(col.objects):
        if who != "m" and ob.type == "MESH" and ob not in parts.values():
            bpy.data.objects.remove(ob, do_unlink=True)

    def mat(name, code, shiny=0.0):
        m = bpy.data.materials.new("q." + name)
        m.use_nodes = True
        n = m.node_tree.nodes.get("Principled BSDF")
        color = tuple((v / 255) ** 2.2 for v in bytes.fromhex(code)) + (1,)
        n.inputs["Base Color"].default_value = color
        n.inputs["Roughness"].default_value = 0.56 - shiny * 0.25
        n.inputs["Metallic"].default_value = shiny
        m.diffuse_color = color
        return m

    rig["who"] = who
    rig["flutter"] = []
    rig["wave"] = []
    rig["locks"] = []
    headmat = head.data.materials[0]
    img = next(n for n in headmat.node_tree.nodes if n.type == "TEX_IMAGE")
    mix = next(n for n in headmat.node_tree.nodes if n.type == "MIX")
    rig["qface"] = img
    rig["qimages"] = {
        (style, i): bpy.data.images.load(str(HERE / "eyes" / f"{face}_{style}{i}.png"), check_existing=True)
        for style in ("blink", "smile", "pout", "shock", "shy")
        for i in range(3)
    }
    img.image = rig["qimages"]["smile", 0]
    if who == "m":
        return
    skin = mat("peach", palette.get("skin", "ffe3d8"))
    mix.inputs[6].default_value = skin.diffuse_color

    def link(data, parent, m, loc):
        ob = bpy.data.objects.new("q." + m.name, data)
        data.materials.append(m)
        col.objects.link(ob)
        ob.parent = parent
        ob.location = loc
        return ob

    def mesh(parent, m, verts, faces, loc=(0, 0, 0), smooth=False):
        me = bpy.data.meshes.new("q." + m.name)
        me.from_pydata(verts, [], faces)
        me.update()
        if smooth:
            for f in me.polygons:
                f.use_smooth = True
        return link(me, parent, m, loc)

    def box(p, m, x, y, z, w, d, h, rot=0, bev=0.012):
        vs = [
            (a * w / 2, b * d / 2, c * h / 2)
            for c in (-1, 1)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        ob = mesh(p, m, vs, fs, (x, y, z))
        ob.rotation_euler.y = rot
        if bev:
            b = ob.modifiers.new("round piping", "BEVEL")
            b.width = bev
            b.segments = 2
        return ob

    def lathe(p, m, loc, rings, k=20, angle=0):
        vs = [(r * cos(i * 2 * pi / k), r * sin(i * 2 * pi / k), z) for z, r in rings for i in range(k)]
        fs = [tuple(reversed(range(k))), tuple(range(len(vs) - k, len(vs)))]
        for j in range(0, len(vs) - k, k):
            for i in range(k):
                a, b = j + i, j + (i + 1) % k
                fs.append((a, b, b + k, a + k))
        ob = mesh(p, m, vs, fs, loc, True)
        ob.rotation_euler.y = angle
        return ob

    def gem(p, m, x, y, z, r, k=8, h=1):
        return lathe(p, m, (x, y, z), [(-h * r, 0.001), (0, r), (h * r, 0.001)], k)

    def cord(p, m, r, pts):
        cu = bpy.data.curves.new("q.cord", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = r
        cu.bevel_resolution = 2
        cu.resolution_u = 5
        cu.use_fill_caps = True
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for a, v in zip(sp.bezier_points, pts):
            a.co = v[:3]
            a.handle_left_type = a.handle_right_type = "AUTO"
            a.radius = v[3] if len(v) > 3 else 1
        return link(cu, p, m, (0, 0, 0))

    if who == "q":
        from studio.qianwen import outfit

        def paint(obj, material):
            obj.data.materials[0] = material

        outfit(parts, palette, skin, mat, paint, box, gem, lathe, cord)
        enamel = mat("emblem", palette["enamel"])
        nt = enamel.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(BADGE), check_existing=True)
        n = nt.nodes.get("Principled BSDF")
        nt.links.new(tex.outputs["Color"], n.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], n.inputs["Emission Color"])
        n.inputs["Emission Strength"].default_value = 0.27
        nt.links.new(tex.outputs["Alpha"], n.inputs["Alpha"])
        ob = mesh(
            head,
            enamel,
            [(0.811, 0.603, 0.046), (0.317, 0.603, 0.046), (0.317, 0.603, 0.924), (0.811, 0.603, 0.924)],
            [(0, 1, 2, 3)],
        )
        uv = ob.data.uv_layers.new()
        for d, v in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            d.uv = v

        return

    hair, dark, light, navy, cloth, accent, gold, jewel = [
        mat(key, palette[key], 0.3 if key == "gold" else 0) for key in COLORS
    ]
    mid = hair
    white = mat("lace", "fffbf9")
    pink = mat("sakura", "ffa0cd")

    def flower(p, x, y, z, r, outer, inside):
        for j in range(6):
            a = j * pi / 3
            lathe(
                p,
                outer,
                (x + 0.74 * r * sin(a), y, z + 0.74 * r * cos(a)),
                [(-r * 0.77, 0.024), (0, 0.56 * r), (r * 0.78, 0.018)],
                8,
                a,
            )
        gem(p, inside, x, y + 0.05, z, r * 0.63, 8)

    def star(p, x, y, z, r, m):
        pts = []
        for j in range(8):
            a = j * pi / 4
            f = r if j % 2 == 0 else 0.36 * r
            pts.append((x + f * sin(a), y, z + f * cos(a)))
        return mesh(p, m, [*pts, (x, y + 0.048, z)], [(j, (j + 1) % 8, 8) for j in range(8)])

    def bow(p, x, y, z, r, m):
        for j in [-1, 1]:
            box(p, m, x + j * 0.63 * r, y, z + 0.04, r * 1.1, r * 0.39, r * 0.91, -j * 0.23, 0.036)
            box(
                p,
                m,
                x + j * 0.34 * r,
                y - 0.018,
                z - r * 0.73,
                r * 0.46,
                r * 0.28,
                r * 1.38,
                -j * 0.3,
                0.017,
            )
        gem(p, gold, x, y + r * 0.23, z, 0.48 * r)
        gem(p, jewel, x, y + r * 0.51, z, 0.35 * r)

    def sheet(p, m, points, loc=(0, 0, 0), thickness=0.05):
        n = len(points)
        ob = mesh(
            p,
            m,
            points + [(x, y - thickness, z) for x, y, z in points],
            [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
            + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)],
            loc,
        )
        return ob

    def heart(parent, x, y, z, r, m):
        v = [
            (
                x + r * sin(j * pi / 16) ** 3,
                y,
                z
                + r
                * (13 * cos(j * pi / 16) - 5 * cos(j * pi / 8) - 2 * cos(j * 3 * pi / 16) - cos(j * pi / 4))
                / 16,
            )
            for j in range(32)
        ]
        return mesh(parent, m, v + [(x, y + r * 0.26, z)], [(j, (j + 1) % 32, 32) for j in range(32)])

    # Keep the skirt, trim and GLB badge in torso coordinates at rest.
    pivot = rig["skirt"] = bpy.data.objects.new("q.waist", None)
    hem = rig["hem"] = bpy.data.objects.new("q.hem", None)
    col.objects.link(pivot)
    col.objects.link(hem)
    pivot.parent = tor
    pivot.location.z = -0.57
    hem.parent = pivot
    hem.location.z = -pivot.location.z

    def skirt(z, r, material):
        n = 48
        ob = mesh(
            hem,
            material,
            [
                (
                    cos(i * 2 * pi / n) * (v + 0.055 * (i % 2)),
                    sin(i * 2 * pi / n) * (v * 0.61 + 0.055 * (i % 2)),
                    h,
                )
                for v, h in [(r, z), (1.29, -1.05), (1.12, -0.57)]
                for i in range(n)
            ],
            [
                (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
                for j in range(2)
                for i in range(n)
            ],
        )
        for i in range(16):
            a = i * pi / 8
            cord(
                hem,
                white,
                0.053,
                [
                    (r * cos(a), r * 0.61 * sin(a), z),
                    ((r + 0.02) * cos(a + pi / 16), (r * 0.61 + 0.02) * sin(a + pi / 16), z - 0.046),
                    (r * cos(a + pi / 8), r * 0.61 * sin(a + pi / 8), z),
                ],
            )
        return ob

    tor.data.materials[0] = cloth
    for s in [-1, 1]:
        arm = parts["Left Arm" if s < 0 else "Right Arm"]
        leg = parts["Left Leg" if s < 0 else "Right Leg"]
        arm.data.materials[0] = skin
        leg.data.materials[0] = white
        box(arm, cloth, 0, 0, 0.217, 1.021, 1.022, 1.59, bev=0.06)
        for z, h, m in (
            (-0.42, 0.27, navy if who != "d" else accent),
            (-0.25, 0.045, gold),
            (-0.566, 0.054, gold),
            (-0.625, 0.09, white),
        ):
            box(arm, m, 0, 0, z, 1.035, 1.064, h)
        if who == "v":
            box(arm, navy, 0, 0, 0.556, 1.035, 1.046, 0.89, bev=0.04)
            for z, h in [(0.20, 0.053), (0.87, 0.032)]:
                box(arm, gold, 0, 0, z, 1.047, 1.062, h)
            heart(arm, 0, 0.532, 0.543, 0.229, gold)
            heart(arm, 0, 0.57, 0.543, 0.155, cloth)
        elif who == "c":
            flower(arm, 0, 0.542, 0.50, 0.12, accent, gold)
        else:
            star(arm, 0, 0.545, 0.52, 0.23, gold if who != "a" else navy)
        box(leg, navy if who in "gdl" else cloth, 0, 0.008, -0.764, 1.014, 1.067, 0.469, bev=0.055)
        box(leg, gold, 0, 0.008, -0.902, 1.018, 1.085, 0.055)
        box(leg, accent, 0, 0.552, -0.594, 0.205, 0.042, 0.205, pi / 4)
        box(leg, white, 0, 0, -0.4, 1.012, 1.06, 0.097)
        if who in "gd":
            for z in [-0.21, -0.33]:
                box(leg, accent, 0, 0, z, 1.012, 1.058, 0.052)
        cord(
            tor,
            navy if who == "g" else gold,
            0.032,
            [(s * 0.82, 0.54, 0.957), (s * 0.39, 0.55, 0.775), (0, 0.567, 0.612)],
        )
    box(tor, navy, 0, 0, -0.42, 2.024, 1.068, 0.62, bev=0.025)
    for z in [-0.69, -0.14]:
        box(tor, gold, 0, 0, z, 2.033, 1.106, 0.034)
    for z in [-0.33, -0.52]:
        for side in [-1, 1]:
            gem(tor, gold, side * 0.235, 0.557, z, 0.049, 8)
    if who != "o":
        bow(tor, 0, 0.575, 0.65, 0.28 if who != "d" else 0.374, navy)
    if who == "l":
        skirt(-1.77, 1.39, navy)
        for s in [-1, 1]:
            for i in range(3):
                cord(
                    hem,
                    light,
                    0.02,
                    [
                        (s * (0.25 + i * 0.28), 0.74 - i * 0.095, -0.73),
                        (s * (0.29 + i * 0.32), 0.881 - i * 0.1, -1.76),
                    ],
                )
    elif who == "g":
        skirt(-1.32, 1.39, white)
        for s in [-1, 1]:
            cord(hem, gold, 0.026, [(0, 0.718, -0.53), (s * 0.45, 0.744, -0.83), (s * 1.08, 0.43, -0.52)])
            star(hem, s * 0.535, 0.779, -0.93, 0.16, gold)
            sheet(
                hem,
                cloth,
                [
                    (s * 0.66, -0.59, -0.65),
                    (s * 1.12, -0.53, -0.67),
                    (s * 1.79, -0.71, -2.45),
                    (s * 0.99, -0.84, -1.81),
                ],
            )
            star(hem, s * 1.79, -0.70, -2.42, 0.145, gold)
        star(tor, 0, 0.58, 0.14, 0.18, accent)
    else:
        skirt(-2.31, 1.64, navy if who == "o" else cloth)
        for s in [-1, 1]:
            sheet(
                hem,
                accent,
                [
                    (s * 0.61, 0.715, -0.62),
                    (s * 1.08, 0.584, -0.66),
                    (s * 1.49, 0.565, -2.24),
                    (s * 0.97, 0.942, -1.99),
                    (s * 0.7, 0.883, -1.47),
                ],
            )
            cord(
                hem,
                gold,
                0.026,
                [
                    (s * 0.61, 0.73, -0.65),
                    (s * 0.7, 0.905, -1.47),
                    (s * 0.97, 0.965, -1.99),
                    (s * 1.49, 0.588, -2.23),
                ],
            )
            if who == "c":
                flower(hem, s * 0.752, 0.916, -1.58, 0.135, hair, navy)
                bow(hem, s * 0.805, 0.933, -1.683, 0.17, navy)
            elif who == "a":
                cord(
                    hem,
                    accent,
                    0.022,
                    [(0, 0.655, -0.64), (s * 0.55, 0.776, -1.13), (s * 1.04, 0.61, -0.72)],
                )
                gem(hem, navy, 0.54 * s, 0.806, -1.25, 0.082, 6, 1.7)
        if who == "v":
            heart(tor, 0, 0.689, 0.617, 0.172, gold)
            heart(tor, 0, 0.727, 0.617, 0.122, jewel)
            bow(hem, 0, 0.80, -0.728, 0.332, navy)
            for s in (-1, 1):
                flower(hem, s * 1.076, 0.939, -1.913, 0.137, white, gold)
                cord(
                    hem,
                    gold,
                    0.019,
                    [(0, 0.837, -0.836), (s * 0.499, 0.886, -1.266), (s * 0.842, 0.889, -1.095)],
                )
                for j in range(4):
                    x = 0.103 + j * 0.192
                    gem(hem, gold, x * s, 0.91, -1.182 + 0.177 * cos(j * 1.2), 0.043, 8)
                star(hem, s * 0.387, 1.011, -1.706, 0.168, accent)
                star(hem, s * 0.674, 1.054, -2.03, 0.087, gold)
                sheet(
                    tor,
                    white,
                    [
                        (s * 0.23, -0.941, 2.028),
                        (s * 0.75, -0.927, 1.94),
                        (s * 1.756, -0.893, -1.377),
                        (s * 1.012, -0.894, -1.941),
                        (s * 0.331, -0.94, -1.071),
                    ],
                )
                cord(
                    tor,
                    gold,
                    0.024,
                    [(s * 0.70, -0.88, 1.969), (s * 1.76, -0.862, -1.377), (s * 1.012, -0.862, -1.95)],
                )
        if who == "d":
            sheet(
                hem,
                white,
                [
                    (-0.71, 1.064, -0.94),
                    (0.71, 1.064, -0.94),
                    (0.8, 1.067, -1.81),
                    (0.51, 1.067, -2.14),
                    (0, 1.067, -2.23),
                    (-0.51, 1.067, -2.14),
                    (-0.8, 1.067, -1.81),
                ],
            )
            bow(hem, 0, 0.81, -0.775, 0.27, accent)
            for s in [-1, 1]:
                cord(
                    hem,
                    gold,
                    0.017,
                    [
                        (0, 1.069, -2.23),
                        (s * 0.51, 1.069, -2.14),
                        (s * 0.8, 1.069, -1.81),
                        (s * 0.71, 1.069, -0.94),
                    ],
                )
    lathe(
        head,
        mid,
        (0, -0.018, 0),
        [
            (0.25, 0.645),
            (0.397, 0.649),
            (0.534, 0.602),
            (0.641, 0.483),
            (0.709, 0.312),
            (0.751, 0.102),
            (0.757, 0.002),
        ],
        40,
    )
    for i in range(-5, 6):
        if who == "o":
            break
        x = i * 0.143
        y = -0.622 + 0.46 * (x / 0.765) ** 2
        m = [dark, mid, hair, mid][i % 4]
        rig["locks"].append(
            cord(
                tor,
                m,
                0.179,
                [
                    (x * 0.7, y * 0.863, 1.891, 0.72),
                    (x, y, 1.272),
                    (x * 1.03 + 0.104, y - 0.082, 0.614),
                    (x * 1.22 - 0.085, y - 0.218, 0.041),
                    (x * 1.19 + 0.086, y - 0.258, -0.576),
                    (x * 1.11 - 0.041, y - 0.298, -1.18 + abs(x) * 0.4, 0.08),
                ],
            )
        )
    for s in (-1, 1):
        for j in range(4):
            a = 0.878 + j * 0.694
            x = 0.617 * sin(a) * s
            y = 0.631 * cos(a)
            cord(
                head,
                (hair, mid, hair, dark)[j],
                0.156 if j == 0 else 0.183,
                [
                    (s * 0.142, -0.071, 0.625, 0.5),
                    (x * 0.8, y * 0.754, 0.469),
                    (x, y, 0.14),
                    (x * 1.025, y * 0.985, -0.28),
                    (x * 1.042, y - 0.03, -0.666, 0.42),
                ],
            )
        cord(
            head,
            hair,
            0.118,
            [
                (s * 0.16, 0.17, 0.627),
                (s * 0.559, 0.326, 0.344),
                (s * 0.592, 0.293, -0.115),
                (s * 0.533, 0.371, -0.396),
                (s * 0.574, 0.392, -0.637, 0.019),
            ],
        )
        cord(
            head,
            light,
            0.017,
            [(s * 0.28, 0.382, 0.604, 0.2), (s * 0.541, 0.459, 0.32), (s * 0.626, 0.399, 0.017, 0.15)],
        )
        cord(
            head,
            light,
            0.017,
            [
                (s * 0.386, 0.428, 0.542, 0.02),
                (s * 0.506, 0.549, 0.177),
                (s * 0.528, 0.528, -0.106, 0.92),
                (s * 0.545, 0.476, -0.335, 0.025),
            ],
        )
        cord(head, gold, 0.011, [(s * 0.577, 0.555, -0.145), (s * 0.613, 0.561, -0.435)])
        gem(head, gold, s * 0.577, 0.556, -0.15, 0.042)
        gem(head, gold, s * 0.613, 0.561, -0.379, 0.027)
        gem(head, jewel, s * 0.613, 0.561, -0.445, 0.042, 6, 1.75)
    for i, (x, y, z) in enumerate(
        [
            (-0.459, 0.407, 0.066),
            (-0.332, 0.526, 0.178),
            (-0.167, 0.598, 0.152),
            (0.045, 0.624, 0.072),
            (0.252, 0.569, 0.217),
            (0.418, 0.483, 0.114),
        ]
    ):
        m = white if who == "v" and i == 4 else (mid, hair, hair, hair, mid, hair)[i]
        cord(
            head,
            m,
            0.148,
            [
                (0.128, 0.061, 0.622, 0.67),
                (x * 0.426, 0.348, 0.577),
                (x * 0.878, y * 0.93, 0.382, 0.92),
                (x, y, z + 0.083, 0.46),
                (x - 0.067, y - 0.006, z, 0.018),
            ],
        )
        cord(
            head,
            light,
            0.012,
            [
                (x * 0.552, 0.497, 0.589, 0.002),
                (x * 0.822, y + 0.111, 0.443, 0.93),
                (x - 0.029, y + 0.061, z + 0.119, 0.025),
            ],
        )

    for s in [-1, 1]:
        for j in range(2):
            if who == "o":
                break
            x = (0.58 + 0.22 * j) * s
            y = 0.29 - 0.42 * j
            lock = cord(
                tor,
                (hair, mid)[j],
                0.128,
                [
                    (x, 0.12, 1.47, 0.54),
                    (x * 1.14, y + 0.155, 1.13),
                    (x * 0.973, y + 0.37, 0.77),
                    (x * 1.16, y + 0.267, 0.36),
                    (x * 1.25, y + 0.393, -0.07),
                    (x * 1.157, y + 0.42, -0.52, 0.02),
                ],
            )
            rig["locks"].append(lock)
    if who == "l":
        from studio.glm import fox

        def animated(parent, kind, index, loc):
            pivot = bpy.data.objects.new("GLM." + kind + str(index), None)
            col.objects.link(pivot)
            pivot.parent = parent
            pivot.location = loc
            if kind == "ear":
                rig["flutter"].append((index, pivot))
            else:
                rig["wave"].append(pivot)
            return pivot

        fox(head, tor, animated, mesh, cord, (hair, dark, light, mat("tuft", "c7c1d2"), white))
        bow(head, -0.677, 0.436, 0.288, 0.241, navy)
        for x, z in [(-0.74, -0.16), (-0.83, -0.08)]:
            cord(
                head, white, 0.036, [(-0.675, 0.487, 0.245), (x, 0.46, z + 0.10), (x - 0.025, 0.44, z, 0.32)]
            )
        for s in [-1, 1]:
            box(tor, navy, s * 0.779, 0.517, 0.348, 0.091, 0.064, 1.009, s * 0.113)
            cord(
                tor,
                accent,
                0.014,
                [(0, 0.545, -0.11), (s * 0.439, 0.549, -0.337), (s * 0.973, 0.548, -0.051)],
            )
    if who == "r":
        cord(
            head,
            light,
            0.043,
            [
                (0.11, -0.22, 0.63),
                (0.174, -0.154, 1.074),
                (-0.139, -0.065, 1.24),
                (-0.329, -0.056, 1.125, 0.02),
            ],
        )
        for s in [-1, 1]:
            sheet(
                head,
                skin,
                [(s * 0.597, 0.155, 0.081), (s * 1.102, 0.158, 0.221), (s * 0.657, 0.162, -0.161)],
            )
            for j in range(3):
                x = s * (0.801 + 0.171 * j)
                side = cord(
                    tor,
                    [hair, dark, hair][j],
                    0.185,
                    [
                        (s * 0.635, 0.063, 1.821, 0.422),
                        (x, 0.145, 2.139),
                        (x * 1.101, -0.028, 1.736),
                        (x * 1.192, -0.431, 1.19),
                        (x * 1.356, -0.727, 0.693),
                        (x * 1.724, -0.764, 0.259),
                        (x * 1.603, -0.675, -0.617, 0.036),
                    ],
                )
                rig["locks"].append(side)
            bow(head, 0.768 * s, 0.391, 0.427, 0.349, navy)
            sheet(
                head,
                navy,
                [
                    (s * 0.744, 0.245, 0.366),
                    (s * 1.007, 0.221, 0.679),
                    (s * 1.281, 0.187, 0.408),
                    (s * 1.113, 0.248, 0.013),
                    (s * 0.994, 0.203, 0.164),
                ],
            )
            gem(head, jewel, s * 0.771, 0.536, 0.429, 0.096)
            sheet(tor, accent, [(0, 0.527, 0.614), (s * 0.838, 0.537, 0.987), (s * 0.682, 0.54, 0.493)])
            for j in range(2):
                cord(
                    tor,
                    gold,
                    0.021,
                    [
                        (0, 0.722, -0.727),
                        (s * 0.477, 0.829, -1.151 + j * 0.174),
                        (s * 0.994, 0.712, -1.37 + j * 0.162),
                    ],
                )
            star(tor, 0.492 * s, 0.84, -1.215, 0.123, gold)
    if who == "o":
        for i in range(-4, 5):
            x = 0.157 * i
            y = -0.662 + 0.46 * (x / 0.76) ** 2
            cord(
                head,
                hair,
                0.193,
                [
                    (x * 0.61, y * 0.81, 0.433, 0.75),
                    (x, y, 0.067),
                    (x * 0.989, y + 0.032, -0.382),
                    (x * 0.815, y + 0.064, -0.71, 0.22),
                ],
            )
        box(tor, accent, 0, 0.018, 0.872, 2.067, 1.171, 0.436, bev=0.096)
        box(tor, accent, 0.376, 0.69, -0.035, 0.477, 0.19, 1.636, -0.039)
        box(tor, gold, 0.404, 0.793, -0.701, 0.468, 0.023, 0.058, -0.039)
        for j in range(6):
            cord(
                tor,
                accent,
                0.027,
                [(0.21 + 0.08 * j, 0.794, -0.731), (0.197 + 0.08 * j, 0.881, -1.062, 0.68)],
            )
        for j in range(3):
            gem(tor, gold, -0.573, 0.563, 0.458 - 0.318 * j, 0.069)
        for x in [-0.958, 0.958]:
            box(tor, navy, x, 0.532, 0.21, 0.083, 0.031, 1.313)
        box(tor, navy, -0.558, 0.598, 0.397, 0.461, 0.086, 0.378, bev=0.06)
    if who == "v":
        cord(
            head,
            accent,
            0.093,
            [
                (-0.797, 0.044, 0.077),
                (-0.629, 0.083, 0.645),
                (0, 0.157, 0.829),
                (0.629, 0.083, 0.645),
                (0.797, 0.044, 0.077),
            ],
        )
        cord(
            head,
            gold,
            0.024,
            [
                (-0.768, 0.118, 0.14),
                (-0.617, 0.146, 0.674),
                (0, 0.24, 0.866),
                (0.617, 0.146, 0.674),
                (0.768, 0.118, 0.14),
            ],
        )
        cord(
            head,
            white,
            0.064,
            [
                (0.07, 0.41, 0.589, 0.13),
                (0.306, 0.5, 0.42),
                (0.422, 0.505, 0.213, 0.67),
                (0.419, 0.472, -0.078, 0.025),
            ],
        )
        for s in [-1, 1]:
            ear = sheet(
                head,
                navy,
                [(s * 0.159, 0.13, 0.7), (s * 0.673, 0.16, 1.154), (s * 0.704, 0.151, 0.378)],
                thickness=0.21,
            )
            sheet(
                ear, accent, [(s * 0.178, 0.176, 0.7), (s * 0.646, 0.186, 1.088), (s * 0.677, 0.183, 0.44)]
            )
            sheet(
                ear, jewel, [(s * 0.279, 0.212, 0.72), (s * 0.586, 0.216, 0.995), (s * 0.611, 0.207, 0.547)]
            )
            cord(
                ear,
                gold,
                0.02,
                [(s * 0.303, 0.243, 0.72), (s * 0.546, 0.248, 0.928), (s * 0.58, 0.242, 0.626)],
            )
            for u, r, h, m in [
                (0.74, 0.347, 0.261, hair),
                (0.867, 0.349, 0.231, accent),
                (0.961, 0.28, 0.092, gold),
                (1.005, 0.245, 0.065, navy),
            ]:
                lathe(
                    head,
                    m,
                    (s * u, -0.046, 0.003),
                    [(-h / 2, r * 0.94), (0, r), (h / 2, r * 0.95)],
                    24,
                    pi / 2,
                )
            heart(head, 0.849 * s, 0.337, 0.068, 0.109, gold)
            gem(head, jewel, 0.805 * s, 0.319, -0.186, 0.074, 5)
        heart(head, -0.719, 0.708, 0.241, 0.108, gold)
        heart(head, -0.719, 0.731, 0.241, 0.074, jewel)
        star(head, 0.646, 0.555, 0.337, 0.112, gold)
        for j in range(3):
            star(head, 0.601 + 0.034 * j, 0.508, 0.162 - j * 0.073, 0.03, white)
    if who == "c":
        bow(head, -0.696, 0.491, -0.014, 0.236, navy)
        for j in [-1, 1]:
            cord(
                head,
                navy,
                0.068,
                [
                    (-0.726, 0.48, 0),
                    (-0.841 + 0.128 * j, 0.508, -0.376),
                    (-0.82 + 0.168 * j, 0.506, -0.846, 0.33),
                ],
            )
            cord(
                head,
                white,
                0.048,
                [
                    (-0.701, 0.495, -0.08),
                    (-0.781 + 0.077 * j, 0.536, -0.431),
                    (-0.78 + 0.112 * j, 0.514, -0.702, 0.32),
                ],
            )
        for x, y, z, r in [
            (-0.7, 0.524, 0.318, 0.161),
            (-0.557, 0.55, 0.448, 0.123),
            (-0.544, 0.552, 0.222, 0.102),
            (-0.856, 0.495, 0.16, 0.112),
        ]:
            flower(head, x, y, z, r, hair, gold)
    if who == "g":
        cord(
            head,
            hair,
            0.061,
            [(0, 0.011, 0.608), (0.106, 0.016, 0.983), (0.397, 0.021, 1.019), (0.448, 0.034, 0.898, 0.06)],
        )
        for s in [-1, 1]:
            ear = sheet(
                head,
                hair,
                [(s * 0.177, 0.057, 0.56), (s * 0.865, 0.133, 1.048), (s * 0.694, 0.135, 0.267)],
                thickness=0.29,
            )
            sheet(
                ear, pink, [(s * 0.323, 0.146, 0.604), (s * 0.786, 0.183, 0.94), (s * 0.639, 0.18, 0.411)]
            )
            cord(
                ear,
                light,
                0.032,
                [(s * 0.381, 0.182, 0.6), (s * 0.753, 0.186, 0.9), (s * 0.635, 0.203, 0.444)],
            )
            rig["flutter"].append((s, ear))
            lathe(
                head,
                mid,
                (s * 0.74, -0.233, 0.193),
                [(-0.36, 0.01), (-0.24, 0.25), (0, 0.342), (0.24, 0.24), (0.34, 0.02)],
            )
            cord(
                head,
                light,
                0.042,
                [(s * 0.743, 0.06, -0.038), (s * 1.022, -0.02, 0.18), (s * 0.719, 0.104, 0.429)],
            )
        tail = cord(
            tor,
            mid,
            0.173,
            [
                (0, 0, 0),
                (0.93, -0.18, -0.71),
                (1.98, -0.05, -0.67),
                (2.43, 0.19, -0.13),
                (2.42, 0.25, 0.29),
                (2.205, 0.328, 0.566, 0.78),
                (2.092, 0.416, 0.508, 0.034),
            ],
        )
        tail.location = (0, -0.593, -0.52)
        rig["wave"].append(tail)
    if who == "a":
        for s in [-1, 1]:
            cord(
                head,
                white,
                0.17,
                [
                    (s * 0.414, -0.13, 0.411),
                    (s * 0.608, -0.093, 0.693, 0.84),
                    (s * 0.672, -0.074, 0.881, 0.61),
                    (s * 0.601, -0.051, 1.174, 0.01),
                ],
            )
            for j in range(3):
                tip = j * 0.08
                cord(
                    head,
                    accent,
                    0.023,
                    [
                        (s * (0.43 + tip), 0.013, 0.547 + tip),
                        (s * (0.58 + tip * 0.68), 0.062, 0.59 + tip),
                        (s * (0.728 + tip * 0.286), -0.021, 0.667 + tip),
                    ],
                )
            sheet(
                head, skin, [(s * 0.557, 0.04, 0.079), (s * 1.125, 0.076, 0.23), (s * 0.677, 0.08, -0.216)]
            )
            wing = sheet(
                tor,
                accent,
                [
                    (0, 0, 0),
                    (s * 0.57, 0, 1.06),
                    (s * 1.65, 0, 1.51),
                    (s * 1.47, 0, 1.08),
                    (s * 2.05, 0, 0.47),
                    (s * 2.31, 0, -0.33),
                    (s * 1.91, 0, 0.017),
                    (s * 1.43, 0, 0.078),
                    (s * 1.248, 0, -0.28),
                    (s * 0.924, 0, -0.063),
                    (s * 0.55, 0, -0.27),
                ],
                (s * 0.65, -0.93, 0.19),
            )
            cord(
                wing, white, 0.052, [(0, 0.011, 0), (s * 0.57, 0.01, 1.06), (s * 1.65, 0.023, 1.51, 0.073)]
            )
            for xx, zz in [(1.248, -0.28), (2.31, -0.33)]:
                cord(
                    wing,
                    white,
                    0.046,
                    [
                        (s * 0.57, 0.016, 1.06),
                        (s * (xx * 0.618 + 0.235), 0.031, 0.758),
                        (s * xx, 0.03, zz, 0.216),
                    ],
                )
            rig["flutter"].append((s, wing))
        tail = cord(
            tor,
            white,
            0.315,
            [
                (0, 0, 0),
                (-0.97, -0.26, -0.814),
                (-1.96, -0.19, -1.11, 0.84),
                (-2.42, 0.22, -0.625, 0.63),
                (-2.29, 0.34, 0.23, 0.01),
            ],
        )
        tail.location = (0, -0.617, -0.54)
        for x, y, z in [
            (-1.59, -0.22, -0.818),
            (-1.802, -0.215, -0.877),
            (-2.003, -0.167, -0.885),
            (-2.181, -0.041, -0.843),
            (-2.322, 0.096, -0.71),
        ]:
            gem(tail, accent, x, y, z, 0.097, 5, 1.63)
        rig["wave"].append(tail)
    if who == "d":
        for s in [-1, 1]:
            sheet(
                head,
                hair,
                [
                    (s * 0.614, 0.06, 0.257),
                    (s * 1.186, 0.084, -0.122),
                    (s * 0.87, 0.081, -0.171),
                    (s * 0.608, 0.058, -0.05),
                ],
            )
            cord(
                head,
                light,
                0.031,
                [(s * 0.611, 0.104, 0.162), (s * 0.798, 0.107, 0.023), (s * 1.132, 0.109, -0.123, 0.07)],
            )
            bow(head, s * 0.72, 0.225, 0.321, 0.166, accent)
            # 头纱沿肩后落，保留蓝发与鳍耳正面轮廓。
            sheet(
                tor,
                white,
                [
                    (s * 0.26, -0.883, 2.1),
                    (s * 0.685, -0.93, 2.039),
                    (s * 1.52, -0.845, -0.55),
                    (s * 1.086, -0.891, -1.09),
                    (s * 0.36, -0.911, -0.195),
                ],
            )
            cord(
                tor,
                accent,
                0.026,
                [(s * 0.634, -0.847, 2.06), (s * 1.51, -0.836, -0.567), (s * 1.092, -0.88, -1.092)],
            )
        for j in range(-5, 6):
            a = j * 0.191
            lathe(
                head,
                white,
                (0.779 * sin(a), 0.163, 0.746 * cos(a)),
                [(-0.172, 0.02), (0, 0.132), (0.103, 0.11), (0.15, 0.052)],
                10,
                a,
            )
        for j in range(-1, 2):
            flower(head, -0.53 + 0.126 * j, 0.355, 0.59 - 0.108 * (-j), 0.095, white, gold)
        cord(
            head,
            hair,
            0.043,
            [(0.09, -0.14, 0.664), (0.30, -0.07, 1.039), (0.86, -0.044, 1.04), (1.12, -0.046, 0.697, 0.03)],
        )
        tail = cord(
            tor,
            hair,
            0.225,
            [
                (0, 0, 0),
                (-0.84, -0.36, -0.764),
                (-1.72, -0.283, -1.05, 0.94),
                (-2.27, 0.093, -0.747, 0.57),
                (-2.446, 0.151, -0.087, 0.37),
            ],
        )
        tail.location = (0, -0.598, -0.528)
        for s in [-1, 1]:
            sheet(
                tail,
                hair,
                [
                    (-2.446, 0.159, -0.166),
                    (-2.446 + s * 0.446, 0.159, 0.043),
                    (-2.446 + s * 0.525, 0.159, 0.597),
                    (-2.446 + s * 0.105, 0.159, 0.376),
                ],
            )
            cord(
                tail,
                light,
                0.021,
                [
                    (-2.446, 0.197, -0.098),
                    (-2.446 + s * 0.273, 0.197, 0.063),
                    (-2.446 + s * 0.492, 0.197, 0.571, 0.017),
                ],
            )
        rig["wave"].append(tail)


def update(rig, cast_id, state, t):
    """Continuous animation in seconds, face aliases and normalized 0–1 talk."""
    st = state
    who = CAST[cast_id]["variant"]
    t = t + "qcgadvlorm".index(who) * 0.516
    if "skirt" in rig:
        legs = st["joints"]
        stride = legs["Left Leg"][0] - legs["Right Leg"][0]
        rig["skirt"].rotation_euler.y = 0.015 * sin(t * 2.5) + 0.05 * sin(stride)
    for j, obj in enumerate(rig["locks"]):
        obj.rotation_euler.y = 0.044 * sin(t * 3.1 + j * 0.73)
    for sign, obj in rig["flutter"]:
        if who == "a":
            obj.rotation_euler.z = sign * (0.172 + 0.137 * sin(t * 4.75))
        else:
            obj.rotation_euler.y = sign * (
                0.174 if st.get("face") in ("angry", "sad", "sus") else 0.046 * sin(t * 6.5)
            )
    for obj in rig["wave"]:
        obj.rotation_euler.x = 0.098 * sin(t * 3.08)
        obj.rotation_euler.y = 0.104 * sin(t * 4.07)
    f = (st.get("face") or "").lower()
    blink = (t + 0.297) % 3.214 < 0.106 or (t + 0.833) % 5.8 < 0.106
    if blink or f in ("joy", "sleep", "grin"):
        style = "blink"
    elif f in ("shock", "scream", "terror"):
        style = "shock"
    elif f in ("angry", "furious", "worried", "sad", "sus"):
        style = "pout"
    elif f in ("blushing", "love", "teary"):
        style = "shy"
    else:
        style = "smile"
    w = st.get("talk", 0.45 + 0.4 * sin(29 * t) if f == "talk" else 0)
    rig["qface"].image = rig["qimages"][style, int(w > 0.13) + int(w > 0.5)]
