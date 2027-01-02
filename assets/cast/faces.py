from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from math import sqrt

PALETTE = {
    "c": ((255, 168, 46),) * 2,
    "g": ((254, 67, 139), (255, 209, 37)),
    "a": ((172, 134, 252),) * 2,
    "d": ((64, 187, 255),) * 2,
}
for k, color in [
    ("v", (255, 75, 129)),
    ("r", (105, 165, 255)),
    ("l", (220, 65, 108)),
    ("o", (231, 151, 83)),
]:
    PALETTE[k] = (color, color)
PALETTE["qlook"] = ((151, 133, 253),) * 2


def generate():
    out = Path(__file__).with_name("eyes")
    out.mkdir(exist_ok=True)
    for who, pair in PALETTE.items():
        for style in ("smile", "blink", "shy", "shock", "pout"):
            base = Image.new("RGBA", (1024, 1024))
            d = ImageDraw.Draw(base)
            for x in (213, 811):
                d.ellipse((x - 133, 582, x + 133, 691), fill=(255, 88, 119, 213 if style == "shy" else 132))
            base = base.filter(ImageFilter.GaussianBlur(38))
            d = ImageDraw.Draw(base)

            def dot(x, y, w, h, c):
                d.ellipse((x - w, y - h, x + w, y + h), fill=c)

            def arc(x, y, w, h, u, v, c, k):
                d.arc((x - w, y - h, x + w, y + h), u, v, fill=c, width=k)

            ink = "#392342"
            for side in (-1, 1):
                x = 512 + side * 185
                rgb = pair[int(side > 0)]
                for i in (-1, 0, 1):
                    xx = x + side * 79 + i * 21
                    d.line((xx, 615, xx - 10, 643), "#ec8995", 6)
                if style == "pout":
                    d.line((x - side * 62, 393, x + side * 57, 338), ink, 17)
                else:
                    arc(x, 376, 76, 39, 195, 344, "#855e86", 12)
                if style == "blink":
                    arc(x, 553, 91, 65, 186, 354, ink, 26)
                    continue
                y = 503 if style != "shock" else 486
                dot(x, y, 104, 95, "#fffaff")
                dot(x, y, 80, 98, ink)
                for n in range(-87, 90):
                    r = 69 * sqrt(1 - (n / 90) ** 2)
                    v = (n + 87) / 177
                    color = (
                        (int(49 + 102 * v**1.5), int(35 + 98 * v**1.9), int(95 + 158 * v**1.2), 255)
                        if who == "qlook"
                        else tuple(int((0.17 + 0.83 * v**1.35) * val) for val in rgb) + (255,)
                    )
                    d.line((x - r, y + n, x + r, y + n), fill=color, width=2)
                dot(x, y - 13, 39, 64, "#2c225b" if who == "qlook" else "#2b1938")
                arc(x, y + 26, 51, 49, 19, 157, "#d5cbff", 10)
                dot(x - 25, y - 35, 22, 25, "white")
                dot(x + 35, y + 25, 11, 11, "white")
                dot(x - 33, y + 41, 5, 5, "white")
                if who == "v":
                    dot(x, y - 2, 34, 50, "#922654")
                    dot(x, y - 14, 24, 33, "#421239")
                    dot(x - 29, y - 38, 22, 22, "white")
                    dot(x + 15, y - 56, 8, 8, "#fff3ba")
                    d.polygon(
                        [
                            (x - 17, y + 11),
                            (x - 11, y + 1),
                            (x, y + 6),
                            (x + 11, y + 1),
                            (x + 17, y + 11),
                            (x, y + 26),
                        ],
                        "#ffcede",
                    )
                    d.polygon(
                        [
                            (x + 32, y + 24),
                            (x + 37, y + 37),
                            (x + 51, y + 42),
                            (x + 37, y + 47),
                            (x + 32, y + 60),
                            (x + 27, y + 47),
                            (x + 14, y + 42),
                            (x + 27, y + 37),
                        ],
                        "white",
                    )
                    arc(x, y + 25, 43, 51, 57, 140, "#ffb6d4", 7)
                arc(x, y, 113, 108, 176, 365, ink, 21)
                d.polygon(
                    [(x + side * 81, y - 70), (x + side * 143, y - 84), (x + side * 100, y - 13)], fill=ink
                )
                d.line((x + side * 68, y - 76, x + side * 104, y - 107), ink, 12)
            for mouth in range(3):
                im = base.copy()
                d = ImageDraw.Draw(im)
                if mouth:
                    h = (0, 30, 61)[mouth]
                    dot(512, 671, 61, h, "#782845")
                    dot(512, 671 + h * 0.52, 41, h * 0.38, "#ff9eae")
                elif style == "shock":
                    dot(512, 662, 29, 35, "#782845")
                elif style == "pout":
                    arc(512, 692, 48, 46, 210, 330, "#8a465e", 13)
                elif who == "g":
                    for x in (478, 546):
                        arc(x, 630, 38, 38, 10, 170, "#782845", 14)
                else:
                    arc(512, 621, 64, 54, 21, 159, "#7b3654", 14)
                im.resize((512, 512), Image.Resampling.LANCZOS).save(out / f"{who}_{style}{mouth}.png")


if __name__ == "__main__":
    generate()
