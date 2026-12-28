"""Draws the picture used by test 5: fraction bars showing why 1/2 + 1/3 is five sixths."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1024, 768), "white")
d = ImageDraw.Draw(im)
font = ImageFont.load_default(44)


def bar(y, parts, filled, label, colours):
    w = 600 // parts
    for i in range(parts):
        d.rectangle([60 + i * w, y, 60 + (i + 1) * w, y + 80], outline="black", width=5,
                    fill=colours[i] if i < filled else "white")
    d.text((700, y + 15), label, fill="black", font=font)


B, O = "#8fb4ff", "#ffc078"
bar(40, 2, 1, "1/2", [B])
bar(170, 6, 3, "= 3/6", [B] * 3)
bar(330, 3, 1, "1/3", [O])
bar(460, 6, 2, "= 2/6", [O] * 2)
bar(640, 6, 5, "3/6 + 2/6 = 5/6", [B] * 3 + [O] * 2)
im.save(Path(__file__).with_name("drawing.png"))
