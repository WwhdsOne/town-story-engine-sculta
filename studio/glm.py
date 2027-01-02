"""GLM 学姐的双狐耳、蕾丝发箍与白尖单尾。沿用 R6 头部和腰部坐标。"""

from math import sin, cos, pi, hypot


def fox(head, torso, joint, mesh, cord, colors):
    hair, dark, light, fur, white = colors
    for side in (-1, 1):
        ear = joint(head, "ear", side, (side * 0.48, -0.035, 0.52))
        # 耳根随头部，尖端向外。内环向后凹，后盖封口，侧面能看出耳廓的厚度。
        outline = [
            (-0.29, 0.12),
            (-0.09, 0.29),
            (0.26, 0.41),
            (0.78, 0.57),
            (0.62, 0.14),
            (0.44, -0.11),
            (0.17, -0.24),
            (-0.08, -0.18),
        ]
        n = len(outline)
        points = [(side * x, 0.14, z) for x, z in outline]
        points += [(side * (0.20 + (x - 0.20) * 0.77), 0.18, 0.10 + (z - 0.10) * 0.74) for x, z in outline]
        points += [(side * 0.17, -0.24, 0.10), (side * 0.18, 0.06, 0.11)]
        faces, bowl = [], []
        for i in range(n):
            j = (i + 1) % n
            faces.extend([(i, j, j + n, i + n), (j, i, 2 * n)])
            bowl.append((i + n, j + n, 2 * n + 1))
        if side < 0:
            faces = [f[::-1] for f in faces]
            bowl = [f[::-1] for f in bowl]
        mesh(ear, hair, points, faces)
        mesh(ear, light, points, bowl)
        cord(
            ear,
            dark,
            0.027,
            [
                (side * x, 0.17, z, w)
                for x, z, w in [(-0.22, 0.18, 0.6), (0.19, 0.38, 1), (0.61, 0.52, 0.7), (0.77, 0.57, 0.04)]
            ],
        )
        for j, (x, z) in enumerate(((0.55, 0.41), (0.54, 0.26), (0.44, 0.11), (0.34, 0.01))):
            cord(
                ear,
                white if j in (1, 2) else fur,
                0.083,
                [
                    (0, 0.115, -0.07, 0.6),
                    (side * 0.17, 0.155, 0.135 - 0.045 * j, 1.18),
                    (side * (x - 0.10), 0.165, z - 0.055, 0.60),
                    (side * x, 0.162, z, 0.015),
                ],
            )
    for edge in (-1, 1):
        cord(
            head,
            white,
            0.019,
            [
                (0.764 * sin(i * 0.082), 0.385, 0.705 * cos(i * 0.082) + edge * (0.026 + 0.025 * (i % 2)))
                for i in range(-14, 15)
            ],
        )
    cord(
        head, dark, 0.022, [(0.765 * sin(i * 0.115), 0.392, 0.705 * cos(i * 0.115)) for i in range(-10, 11)]
    )

    # 整条尾巴围绕下背部摇摆。两段共用交错的毛色分界线。
    tail = joint(torso, "wave", 0, (0, -0.64, -0.51))
    rings = [
        (0, 0, 0.14),
        (0.36, -0.37, 0.20),
        (0.78, -0.72, 0.29),
        (1.22, -0.94, 0.44),
        (1.66, -0.98, 0.54),
        (2.04, -0.87, 0.59),
        (2.35, -0.63, 0.58),
        (2.57, -0.26, 0.52),
        (2.67, 0.10, 0.41),
        (2.71, 0.45, 0.28),
        (2.81, 0.72, 0.14),
        (3.03, 0.94, 0.006),
    ]
    count = 20
    points = []
    for i, (x, z, r) in enumerate(rings):
        a, b, _ = rings[max(i - 1, 0)]
        c, d, _ = rings[min(i + 1, len(rings) - 1)]
        length = hypot(c - a, b - d)
        tx, tz = (c - a) / length, (b - d) / length
        for k in range(count):
            angle = 2 * pi * k / count
            offset = 0.068 * (-1) ** k if i == 7 else 0
            across = cos(angle) * r
            points.append(
                (
                    x + tz * across + tx * offset,
                    -min(0.7, x * 0.83) - max(0, i - 6) ** 1.5 * 0.061 + sin(angle) * r,
                    z + tx * across - tz * offset,
                )
            )
    for lo, hi, color in [(0, 7, hair), (7, len(rings) - 1, white)]:
        faces = []
        for i in range(hi - lo):
            for k in range(count):
                a = i * count + k
                b = i * count + (k + 1) % count
                faces.append((a, a + count, b + count, b))
        if lo == 0:
            faces.append(tuple(range(count)))
        else:
            faces.append(tuple(reversed(range((hi - lo) * count, (hi - lo + 1) * count))))
        mesh(tail, color, points[lo * count : (hi + 1) * count], faces)
