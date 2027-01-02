"""GLB 建筑与陈设按场景清单拼装，Batches 补足花木、街景和照明。"""

import bpy
from math import sin, cos, pi, degrees, radians, hypot, atan2
from sets_school import area_light, checker_mat
from studio import catalog


def build(bsets, set_id, load):
    S = bsets
    spec = catalog("sets")[set_id]
    kind = spec.get("layout", set_id)
    if kind not in ("lane", "vows", "cafe", "council", "lab"):
        raise ValueError(f"未知布景布局 {kind}")
    indoor = spec["look"] == "school_hall"
    look = S.look_for(spec["look"])
    if not indoor:
        look["haze"].update(start=18, scale=34, max=0.56)
    S.sky(bpy.context.scene, "day", look)
    B, F = S.Batch("Village"), S.Batch("Ornament")
    floor = S.Batch("GardenPath")
    box, cyl = B.box, B.cone
    (
        ivory,
        sand,
        wood,
        plum,
        red,
        berry,
        pink,
        blush,
        gold,
        sun,
        teal,
        aqua,
        mint,
        sky,
        glass,
        leaf,
        tree,
        fern,
        ink,
        iris,
        lav,
        navy,
        ice,
    ) = (
        S.mat("wedding_" + c, "#" + c, 0.55)
        for c in (
            "fff1d9",
            "edbd80",
            "935336",
            "63324b",
            "e12b46",
            "9c2549",
            "ff7990",
            "ffb5b7",
            "e89b32",
            "ffd058",
            "1e9894",
            "68c8ca",
            "b1ebc6",
            "94ceeb",
            "509ac1",
            "77b747",
            "267560",
            "4c9a4e",
            "1c3354",
            "7d66c3",
            "af99f3",
            "303864",
            "bfcde9",
        )
    )
    bulb = S.emit_mat("garden_light", "#ffedb0", 2.7)
    cyan = S.emit_mat("neon", "#58fff4", 1.52)
    violet = S.emit_mat("amethyst", "#d3adff", 1.69)

    def beam(x, z, u, v, y, w, m, d=0.10):
        F.box(
            ((x + u) / 2, -(z + v) / 2, y),
            (hypot(u - x, v - z) + 0.012, w, d),
            m,
            -degrees(atan2(v - z, u - x)),
        )

    def button(x, y, z, r, m, depth=0.055):
        F.cone((x, -z, y), r, r, depth, m, 20)

    def ai(x, y, z, m):
        beam(x + 0.46, z - 0.32, x + 0.19, z + 0.32, y, 0.17, m)
        beam(x - 0.09, z - 0.32, x + 0.19, z + 0.32, y, 0.17, m)
        box((x + 0.19, y - 0.017, z - 0.1), (0.37, 0.089, 0.134), m)
        box((x - 0.34, y, z), (0.17, 0.10, 0.76), m)

    def ball(x, y, z, r, m, sz=1):
        for f1, f2 in zip([-0.99, -0.74, -0.31, 0.31, 0.74], [-0.74, -0.31, 0.31, 0.74, 0.99]):
            r1, r2 = r * (1 - f1 * f1) ** 0.5, r * (1 - f2 * f2) ** 0.5
            cyl((x, y, z + sz * r * f1), r1, r2, sz * r * (f2 - f1), m, 8, 0.3927)

    def heart(x, y, z, s, m):
        # 两瓣和菱形主体共用一个平面，避免边缘闪烁。
        F.box((x, -z, y), (0.88 * s, 0.88 * s, 0.10 * s), m, 45)
        for sign in (-1, 1):
            button(x + sign * 0.31 * s, y - 0.053 * s, z + 0.313 * s, 0.44 * s, m, 0.106 * s)

    def flower(x, y, z, s, c):
        for j in range(5):
            a = pi * 2 * j / 5 + x
            button(x + s * 0.62 * cos(a), y + 0.015 * j, z + s * 0.62 * sin(a), s * 0.48, c, s * 0.32)
        button(x, y + 0.098 + s * 0.29, z, s * 0.37, sun, s * 0.28)

    def shrub(x, y, z, s):
        for j in range(6):
            ball(
                x + s * (j - 2.5) * 0.55,
                y + 0.18 * sin(j),
                z + s * (0.34 + 0.19 * cos(3 * j)),
                s * (0.53 + 0.12 * sin(j)),
                (leaf, fern, tree)[j % 3],
            )
        for j in range(5):
            flower(
                x + s * (j - 2) * 0.64,
                y + 0.55 * s,
                z + s * (0.68 + 0.264 * sin(j * 4 + x)),
                s * (0.23 + 0.06 * cos(15 * j)),
                [red, blush, ivory, pink, ivory][j],
            )

    # 模块记录依次是模型、x、y，可选 z、绕 Z 旋转角度、等比缩放、外墙配色。
    placements = []
    colors = {
        "mint": (mint, teal, teal),
        "rose": (blush, berry, red),
        "honey": (sand, plum, pink),
        "sky": (sky, navy, glass),
    }

    def place(model, x, y, z=0, yaw=0, scale=1, palette=None):
        if scale <= 0 or (palette and (model != "shop" or palette not in colors)):
            raise ValueError(f"检查布景 {set_id} 里的模型 {model} 的缩放和配色")
        ob = load("sets/" + model)
        ob.location = (x, y, z)
        ob.rotation_euler.z = radians(yaw)
        ob.scale = (scale,) * 3
        if palette:
            swap = dict(zip(("shop_plaster", "shop_tile", "shop_stripe"), colors[palette]))
            # 同一 GLB 的实例共享网格，只在物体层面覆盖材质。
            for child in ob.children_recursive:
                for slot in child.material_slots:
                    m = swap.get(slot.material.name.split(".")[0])
                    if m:
                        slot.link = "OBJECT"
                        slot.material = m
        if indoor:
            placements.extend(o for o in ob.children_recursive if o.type == "MESH")

    for part in spec["modules"]:
        place(*part)

    if not indoor:
        S.sun(2.68, 46, -32, "#fff0db", 3.2)
        area_light((-4, 5, 9), (8, 7), 535, "#ffe5e2", False, (-0.51, -0.28, 0))
        area_light((0, -4, 11), (12, 6), 620, "#ffe7c4", False, (0.43, 0, 0))
        S.plane("Lawn", -135, -120, 135, 110, -0.06, fern)
        for j in range(-11, 12):
            x = 4.8 * j
            y = -36 - 8 * sin(2 * j)
            h = 7.5 + 3.4 * cos(j * 1.5)
            box((x, y, h / 2), (4.79, 4.8, h), [blush, sky, sand, aqua, ice][j % 5])
            box((x, y, h + 0.37), (4.89, 5.3, 0.79), [berry, teal, wood, navy][j % 4])
            for r in range(int(h / 2.3)):
                for side in (-1, 1):
                    box((x + side * 1.1, y + 2.45, 1.32 + 2.3 * r), (0.94, 0.09, 1.66), glass)
            if j % 3 == 1:
                ball(x + 1.4, y + 7, 3.7, 3.63, leaf, sz=1.22)
            if j % 3 == 0:
                ball(x, y - 17, h + 8, 4.2, ivory, sz=0.36)
                ball(x + 3.2, y - 17.1, h + 7.8, 2.72, ivory, sz=0.36)
        for sign in [-1, 1]:
            for j in range(5):
                x = sign * (6.8 + 5 * j)
                y = -20 + 2 * sin(j * 5)
                cyl((x, y, 0), 0.58, 0.21, 5.6, wood)
                for k in range(4):
                    ball(
                        x + 1.8 * cos(k * 1.91),
                        y + 1.51 * sin(k * 1.91),
                        5.6 + 1.67 * cos(k * 2.47),
                        2.33,
                        [leaf, fern, tree, fern][k],
                    )
        for i in range(-25, 26):
            x = 1.15 * i
            if abs(x) < 2.7:
                continue
            box((x, -13, 1.16), (0.71, 0.27, 2.27), ivory)
            cyl((x, -13, 2.28), 0.56, 0, 0.47, ivory, 4, 0.78)
            if i % 4 == 0:
                shrub(x, -12, 0.18, 1.28)
        for sign in [-1, 1]:
            for z in [0.48, 1.63]:
                box((sign * 15, -13.24, z), (24, 0.21, 0.22), ivory)

    if kind == "lane":
        area_light((0, -0.6, 4), (10, 6), 419, "#ffedc8", False, (-1.32, 0, 0))
        S.plane("Paving", -75, -23, 75, 50, 0, checker_mat("Limestone", "#edceb0", "#e7c3a6", 2.1, 0.69))
        for part in spec["modules"]:
            if part[0] == "shop":
                _, x, y = part[:3]
                palette = part[6] if len(part) > 6 else "rose"
                sign = 1 if x > 0 else -1
                trim = colors[palette][1]
                # 门楣上挂 AI 标牌及邮政图案。
                signx = x - sign * 2.22
                box((signx, y + 1.51, 6.52), (2.9, 0.25, 1.4), trim)
                box((signx, y + 1.65, 6.52), (2.73, 0.12, 1.23), ivory)
                ai(signx + 0.46, y + 1.78, 6.54, ink)
                heart(signx - 0.67, y + 1.74, 6.47, 0.66, red)
                shrub(x - sign * 0.61, y + 2.28, 0.20, 0.87)
                shrub(x + sign * 3.47, y + 2.18, 0.16, 0.8)
        for j in range(-16, 17):
            x = 0.92 * j
            z = 7.55 + 0.018 * x * x
            beam(x - 0.46, z - 0.016 * x, x + 0.46, z + 0.016 * x, -5.12, 0.044, wood)
            # 连续三角彩旗。
            F.cone(
                (x, -z + 0.081, -5.07), 0.436, 0.436, 0.069, [teal, pink, red, sun, ivory][j % 5], 3, pi / 2
            )
    elif kind == "vows":
        S.plane("Garden", -89, -37, 89, 54, 0, checker_mat("Grove", "#84bc57", "#85c365", 3.7, 0.96))
        floor.box((0, 7, 0.009), (6.01, 34, 0.018), gold)
        floor.box((0, 7, 0.021), (5.84, 34, 0.012), berry)
        floor.box((0, 7, 0.032), (5.62, 34, 0.012), red)
        for sign in (-1, 1):
            floor.box((sign * 2.68, 7, 0.044), (0.073, 34, 0.012), sun)
            for j in range(34):
                x = sign * (2.31 + 1.44 * cos(j * 2.7))
                y = -4 + 0.51 * j
                floor.cone((x, y, 0.054), 0.094, 0.094, 0.008, [ivory, pink, blush][j % 3], 6, j * 0.72)
        for sign in (-1, 1):
            x = sign * 4.37
            for j in range(14):
                xx = x + 0.34 * cos(1.06 * j)
                z = 0.47 + j * 0.396
                ball(xx, -5.39, z, 0.36 + 0.12 * cos(j * 2.5), [leaf, tree, fern][j % 3])
                flower(xx, -5.02, z, 0.31 + 0.11 * sin(j * 1.5), [red, ivory, pink, blush][j % 4])
            for j in range(5):
                shrub(sign * (4.68 + 2.95 * j), -5.25, 0.5, 1.18)
                shrub(sign * (6.63 + 2.95 * j), -7.5, 1.1, 1.31)
            for k in range(4):
                x = sign * (8.33 + 3.64 * k)
                for y in [-5.75, -11.34]:
                    cyl((x, y, 0), 0.09, 0.09, 8.75, wood)
                    ball(x, y, 8.95, 0.25, bulb)

        def ring(a):
            return 4.38 * cos(a), 5.26 + 3.8 * sin(a)

        for i in range(32):
            u, v = ring(pi * (i + 0.5) / 32)
            u *= 1 + 0.068 * cos(1.93 * i)
            v += 0.32 * cos(1.93 * i)
            ball(u, -5.26, v, 0.45 + 0.12 * sin(3 * i), fern if i % 2 else leaf)
            flower(u, -4.88, v, 0.37 + 0.12 * sin(2 * i), [berry, blush, ivory, pink, red][i % 5])
        for i in range(37):
            x = i * 0.98 - 17.64
            for y, off in [(-9.6, 0), (-11.41, 1.63)]:
                z = 6.68 + off + 0.012 * (x + off * 3) ** 2
                beam(
                    x - 0.50, z - 0.012 * (x + off * 3), x + 0.50, z + 0.012 * (x + off * 3), y, 0.047, wood
                )
                box((x, y, z - 0.17), (0.081, 0.082, 0.33), wood)
                ball(x, y, z - 0.38, 0.175, bulb, sz=1.22)
    elif kind == "lab":
        S.plane("Studio", -50, -40, 50, 65, 0, checker_mat("Lattice", "#888cc8", "#959acf", 2.45, 0.37))
        box((0, -7.32, 7.87), (43, 0.6, 15.74), navy)
        for z, h, c in [
            (0.21, 0.41, navy),
            (0.51, 0.14, violet),
            (2.60, 0.23, navy),
            (2.77, 0.12, cyan),
            (9.16, 0.21, navy),
            (9.52, 0.09, violet),
        ]:
            box((0, -6.51, z), (41, 0.19, h), c)
        for sign in [-1, 1]:
            for j in range(3):
                a = sign * (0.58 + 0.55 * j)
                beam(a, 3.19, a, 7.39 - 0.54 * j, -6.29, 0.071, cyan)
                beam(a, 7.39 - 0.54 * j, a + sign * 1.36, 8.75 - 0.54 * j, -6.29, 0.071, cyan)
                button(a + sign * 1.36, -6.27, 8.75 - 0.54 * j, 0.154, cyan)
        for part in spec["modules"]:
            if part[0] == "server":
                ai(part[1], part[2] + 0.06, 8.33, cyan)
        for r, h, c in [
            (3.69, 0.006, iris),
            (3.48, 0.012, cyan),
            (3.38, 0.018, navy),
            (3.24, 0.024, ice),
            (3.21, 0.03, iris),
        ]:
            floor.cone((0, 0, h), r, r, 0.005, c, 64)
        area_light((-4, 5, 10), (7, 6), 980, "#fff2ec", True, (-0.47, -0.28, 0))
        area_light((7, 2, 9), (6, 5), 760, "#b3e7ff", False, (-0.24, 0.55, 0))
        area_light((-1, -4, 10), (9, 4), 770, "#ebaaff", True, (0.52, 0, 0))
    else:
        cafe = kind == "cafe"
        cocoa, walnut, copper, linen, chalk, slate, vermilion = (
            S.mat("academy_" + c, "#" + c, 0.61)
            for c in ("472532", "6f3928", "ce7935", "f7d7a9", "fff0cb", "135854", "de5325")
        )
        S.plane(
            "Parquet",
            -52,
            -50,
            52,
            65,
            0,
            checker_mat(
                "Oak", "#bf8457" if cafe else "#854b38", "#cb905d" if cafe else "#925639", 2.6, 0.47
            ),
        )
        box((0, -7.29, 8), (42, 0.58, 16), linen if cafe else walnut)
        if not cafe:
            for i in range(-8, 9):
                x = 2.45 * i
                box((x, -6.94, 7), (0.19, 0.26, 8.65), wood)
                box((x, -6.78, 7), (0.049, 0.09, 8.42), copper)
        for z, h, c in [(10.16, 0.17, copper), (10.41, 0.34, cocoa), (10.67, 0.18, wood)]:
            box((0, -6.57, z), (42, 0.53, h), c)

        def pendant(x, height):
            y = -5.06
            cyl((x, y, height + 0.61), 0.054, 0.054, 14 - height, cocoa, 10)
            cyl((x, y, height + 0.63), 0.21, 0.21, 0.28, gold, 10)
            cyl((x, y, height), 0.78, 0.32, 0.68, copper if cafe else tree, 12)
            cyl((x, y, height - 0.07), 0.81, 0.81, 0.12, sun, 12)
            ball(x, y, height - 0.1, 0.38, bulb, sz=1.13)

        if cafe:
            # 窗外露出邮局街屋顶和远处云团。
            blue = S.emit_mat("Morning", "#81d7f6", 1.02)
            x = -3.72
            box((x, -6.78, 6.23), (4.28, 0.22, 6.71), blue)
            for z, xx in [(8.39, x - 0.36), (7.46, x + 1.21)]:
                box((xx, -6.62, z), (1.68, 0.044, 0.24), chalk)
                box((xx + 0.04, -6.62, z + 0.2), (0.88, 0.044, 0.24), chalk)
            for j in range(3):
                xx = x + (j - 1) * 1.47
                z = 4.33 + 0.62 * sin(3.68 * j)
                box((xx, -6.59, (z + 2.91) / 2), (1.49, 0.08, z - 2.91), (blush, sky, sand)[j])
                box((xx, -6.52, z), (1.54, 0.12, 0.22), (berry, teal, wood)[j])
                box((xx, -6.49, z - 0.61), (0.46, 0.13, 0.64), glass)
            for dx in [-2.165, 0, 2.165]:
                box((x + dx, -6.29, 6.18), (0.18, 0.31, 6.98), ivory)
            for z in [2.8, 5.67, 8.09, 9.63]:
                box((x, -6.22, z), (4.48, 0.31, 0.15), ivory)
            box((x, -5.97, 2.71), (4.91, 0.79, 0.22), wood)
            for sign in [-1, 1]:
                for i in range(3):
                    box(
                        (x + sign * (1.87 + 0.18 * i), -5.96 - 0.095 * i, 6.18),
                        (0.23, 0.33, 7.08),
                        [berry, vermilion, red][i],
                    )
                box((x + sign * 2.03, -5.84, 5.19), (0.72, 0.4, 0.28), gold)
            box((x, -5.75, 9.7), (5.44, 0.27, 0.17), gold)
            # 石砌壁炉、壁钟和一杯红茶。
            x = 0.22
            button(x, -6.64, 7.48, 1.64, cocoa, 0.22)
            button(x, -6.39, 7.48, 1.52, gold, 0.15)
            button(x, -6.21, 7.48, 1.36, ivory)
            for j in range(12):
                a = j * pi / 6
                button(x + 1.17 * cos(a), -6.08, 7.48 + 1.17 * sin(a), 0.067, wood)
            beam(x - 0.62, 8.07, x, 7.48, -6.04, 0.105, cocoa)
            beam(x, 7.48, x + 0.86, 8.13, -6.04, 0.09, cocoa)
            button(x, -5.98, 7.48, 0.119, red)
            cyl((1.03, -5.33, 4.41), 0.63, 0.64, 0.081, ivory, 24)
            cyl((1.03, -5.33, 4.49), 0.28, 0.46, 0.63, ivory, 24)
            cyl((1.03, -5.33, 5.12), 0.47, 0.46, 0.054, gold, 24)
            cyl((1.03, -5.33, 5.176), 0.417, 0.417, 0.013, walnut, 24)
            button(1.48, -5.34, 4.84, 0.238, ivory, 0.1)
            button(1.48, -5.22, 4.84, 0.143, wood, 0.06)
            for j, c in enumerate([berry, tree, wood]):
                box((-0.87, -5.63, 4.53 + 0.25 * j), (1.39, 0.83, 0.24), c, -5 + 8 * j)
            pendant(3.91, 8.31)
            pendant(-6.18, 8.86)
        else:
            # 黑板两角的散点、折线与手绘爱心，中央给角色及投影留白。
            for sign in [-1, 1]:
                x = sign * 3.28
                for j in range(3):
                    beam(
                        x - 1.04,
                        7.99 - j * 0.35,
                        x + 1.04 - j * 0.34,
                        7.99 - j * 0.35,
                        -5.96,
                        0.055,
                        ice,
                        0.043,
                    )
                if sign == 1:
                    points = [
                        (x + 1.16, 4.64),
                        (x + 0.51, 5.17),
                        (x - 0.09, 4.78),
                        (x - 0.42, 5.65),
                        (x - 1.15, 6.2),
                    ]
                    for (x1, z1), (x2, z2) in zip(points, points[1:]):
                        beam(x1, z1, x2, z2, -5.95, 0.065, ivory, 0.044)
                        button(x1, -5.91, z1, 0.105, aqua)
                    heart(x - 1.15, -5.91, 6.18, 0.41, pink)
                else:
                    for i, h in enumerate([1.56, 1.21, 0.78, 0.52]):
                        box(
                            (x + 0.85 - 0.56 * i, -5.95, 4.44 + h * 0.5),
                            (0.37, 0.05, h),
                            aqua if i else blush,
                        )
                    heart(x + 0.85, -5.91, 6.46, 0.38, pink)
                # 胡桃木立柱之间的盾形院旗。
                x = sign * 6.18
                for w, y, m in [(1.76, -5.65, gold), (1.58, -5.5, berry if sign == 1 else navy)]:
                    box((x, y, 6.71), (w, 0.14, 4.37), m)
                    F.box((x, -4.56, y), (0.707 * w, 0.707 * w, 0.14), m, 45)
                box((x, -5.62, 8.92), (2.23, 0.29, 0.18), gold)
                ai(x, -5.29, 6.78, sun)
                for k in range(3):
                    button(x + (k - 1) * 0.34, -5.34, 5.74, 0.089, ivory)
                pendant(sign * 4.16, 9.03)
                pendant(sign * 9.52, 8.24)
            floor.box((0, 1, 0.008), (6.14, 22, 0.016), gold)
            floor.box((0, 1, 0.025), (5.98, 22, 0.016), berry)
        area_light((-4, 5, 10), (7, 6), 1110, "#fff2de", True, (-0.47, -0.28, 0))
        area_light((7, 2, 9), (6, 5), 790, "#f4f6ff", False, (-0.24, 0.55, 0))
        area_light((-1, -4, 10), (9, 4), 810, "#ffeac1", True, (0.52, 0, 0))
    faces = F.build()
    for ob in faces:
        ob.rotation_euler.x = -pi / 2
    back = B.build() + faces + placements
    if indoor:
        S.cutaway(back, (0, -4.96, 0), (0, 1, 0))
    floor.build(shadows=False)
    return dict(night=False, look=look)
