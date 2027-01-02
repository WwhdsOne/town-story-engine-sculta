"""Generate the red-capped narrator's expressions without any external artwork."""

from pathlib import Path
from PIL import Image, ImageDraw


def generate():
    out = Path(__file__).resolve().parent / "eyes"
    out.mkdir(exist_ok=True)
    ink = "#231932"
    for face in ("smile", "shock", "blink", "shy", "pout"):
        base = Image.new("RGBA", (1024, 1024))
        pen = ImageDraw.Draw(base)
        for s in (-1, 1):
            x = 512 + 169 * s
            if face == "blink":
                pen.arc((x - 117, 445, x + 117, 596), 180, 360, ink, 23)
            else:
                h = 145 if face == "shock" else 128
                pen.ellipse((x - 148, 481 - h, x + 148, 481 + h), "white", ink, 23)
                pupil = 24 if face == "shock" else 35
                pen.ellipse((x - pupil, 481 - pupil, x + pupil, 481 + pupil), ink)
            if face == "pout":
                pen.line((x - 108 * s, 376, x + 107 * s, 301), ink, 23)
            if face == "shy":
                for i in (-1, 0, 1):
                    a = x + 66 * s + i * 32
                    pen.line((a, 622, a - 16, 658), "#e46473", 14)
        for mouth in range(3):
            image = base.copy()
            d = ImageDraw.Draw(image)
            if mouth:
                h = (0, 54, 114)[mouth]
                d.ellipse((444, 749 - h * 0.52, 580, 749 + h * 0.52), "#5b1931", ink, 15)
                d.ellipse((472, 751, 552, 744 + h * 0.48), "#ff9d9d")
            elif face == "shock":
                d.ellipse((442, 600, 582, 795), ink)
            elif face == "pout":
                d.arc((367, 645, 657, 838), 200, 340, ink, 31)
            else:
                d.arc((375, 563, 649, 782), 25, 155, ink, 25)
            image.resize((512, 512), Image.Resampling.LANCZOS).save(out / f"m_{face}{mouth}.png")


if __name__ == "__main__":
    generate()
