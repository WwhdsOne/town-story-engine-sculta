"""Draw the small periwinkle enamel brooch for the hat. Coordinates match its R6 UVs."""

from math import cos, sin, pi
from pathlib import Path
from PIL import Image, ImageDraw


def generate():
    image = Image.new("RGBA", (1152, 2048))
    d = ImageDraw.Draw(image)

    def disk(x, y, r, color):
        d.ellipse((4 * (x - r), 4 * (y - r), 4 * (x + r), 4 * (y + r)), color)

    def facet(points, color):
        d.polygon([(4 * x, 4 * y) for x, y in points], color)

    x, y = 144, 255
    for r, color in [
        (112, "#554367"),
        (110, "#c7bada"),
        (107, "#fff1f6"),
        (103, "#9989ae"),
        (98, "#463570"),
        (93, "#7963ca"),
    ]:
        disk(x, y, r, color)
    for i in range(89):
        rgb = tuple(int(a + (b - a) * i / 88) for a, b in zip((96, 80, 174), (50, 43, 111)))
        disk(x, y, 91 - i, rgb)
    for i in range(8):
        a = i * pi / 4
        ux, uy = cos(a), sin(a)
        cx, cy = x + ux * 109, y + uy * 109
        length = 48 if i == 5 else 24 if i % 2 else 10
        width = 13 if i % 2 else 7
        points = [
            (cx + ux * u - uy * v, cy + uy * u + ux * v)
            for u, v in [(length, 0), (0, width), (-12, 0), (0, -width)]
        ]
        colors = ["#fff4fa", "#b4a0ce", "#726292", "#e9ddef"]
        for j in range(4):
            facet([(cx, cy), points[j], points[(j + 1) % 4]], colors[j])
    blade = [(-18, -64), (7, -64), (17, -47), (54, -47), (63, -32), (54, -17), (-21, -17), (-30, -32)]
    for i in range(3):
        a = 2 * pi * i / 3
        facet([(x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a)) for u, v in blade], "#fdfaff")
    disk(84, 188, 4, "#d4b2ff")
    disk(95, 180, 2.2, "#ffffff")
    image.resize((576, 1024), Image.Resampling.LANCZOS).save(Path(__file__).with_name("qianwen_badge.png"))


if __name__ == "__main__":
    generate()
