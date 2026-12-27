#!/usr/bin/env python3
"""Draw the Europe: Zero Day logo, load screen, menu panels and sidebar radar emblem.

The logo is original art drawn here. The panels are the engine's own dialog and sidebar
sheets re-tinted or with the faction emblem replaced by ours.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "mods" / "ezd" / "uibits"
RA = ROOT / "engine" / "mods" / "ra" / "uibits"
FONT = str(ROOT / "engine" / "mods" / "common" / "FreeSansBold.ttf")

NAVY, STEEL, CYAN, AMBER, WHITE = (13, 24, 44), (92, 116, 148), (64, 200, 235), (255, 184, 44), (240, 245, 252)


def emblem(size, words=True):
    """A shield holding a radar ring and a quadcopter, with the title under it."""
    k = size * 4 / 256
    img = Image.new("RGBA", (size * 4, size * 4))
    d = ImageDraw.Draw(img)

    def p(*xy):
        return [(x * k, y * k) for x, y in xy]

    shield = p((128, 4), (232, 38), (222, 148), (128, 250), (34, 148), (24, 38))
    d.polygon(shield, fill=NAVY + (255,))
    d.line(shield + shield[:2], fill=STEEL + (255,), width=round(9 * k), joint="curve")
    inner = p((128, 17), (219, 47), (210, 143), (128, 232), (46, 143), (37, 47))
    d.line(inner + inner[:2], fill=CYAN + (255,), width=round(2 * k), joint="curve")

    cx, cy = (128, 92) if words else (128, 118)
    r = 58 if words else 76
    s = r / 58

    def circle(x, y, radius, **kw):
        d.ellipse(((x - radius) * k, (y - radius) * k, (x + radius) * k, (y + radius) * k), **kw)

    for radius in (r, r * .66):
        circle(cx, cy, radius, outline=(40, 110, 140, 255), width=round(2 * k))
    d.pieslice(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), -80, -35, fill=(30, 92, 122, 255))
    # Twelve ticks round the ring: the countries meet here.
    for i in range(12):
        a = math.radians(i * 30)
        d.line(p((cx + math.cos(a) * r * 1.04, cy + math.sin(a) * r * 1.04),
                 (cx + math.cos(a) * r * 1.16, cy + math.sin(a) * r * 1.16)), fill=AMBER + (255,), width=round(3 * k))
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tip = (cx + dx * 32 * s, cy + dy * 30 * s)
        d.line(p((cx, cy), tip), fill=WHITE + (255,), width=round(7 * s * k))
        circle(*tip, 17 * s, outline=CYAN + (255,), width=round(3 * s * k))
        d.line(p((tip[0] - 14 * s, tip[1] + 4 * s * dx * dy), (tip[0] + 14 * s, tip[1] - 4 * s * dx * dy)),
               fill=WHITE + (255,), width=round(3 * s * k))
        circle(*tip, 4 * s, fill=AMBER + (255,))
    circle(cx, cy, 15 * s, fill=WHITE + (255,))
    circle(cx, cy, 8 * s, fill=NAVY + (255,))
    circle(cx, cy, 4 * s, fill=AMBER + (255,))

    if words:
        def text(string, y, points, colour):
            font = ImageFont.truetype(FONT, round(points * k))
            d.text((128 * k, y * k), string, font=font, fill=colour + (255,), anchor="mm",
                   stroke_width=round(3 * k), stroke_fill=NAVY + (255,))

        text("EUROPE", 171, 34, WHITE)
        text("ZERO DAY", 201, 24, AMBER)
    return img.resize((size, size), Image.LANCZOS)


def loadscreen():
    for scale, suffix in ((1, ""), (2, "-2x"), (3, "-3x")):
        sheet = Image.new("RGBA", (512 * scale, 256 * scale))
        sheet.paste(emblem(256 * scale), (0, 0))
        d = ImageDraw.Draw(sheet)
        d.rectangle((258 * scale, 64 * scale, 511 * scale - 1, 192 * scale - 1), fill=NAVY + (255,))
        for y in (64, 189):
            d.rectangle((258 * scale, y * scale, 511 * scale - 1, (y + 3) * scale - 1), fill=STEEL + (255,))
        sheet.save(OUT / f"ezloadscreen{suffix}.png")


def panels():
    """Turn the red dialog sheet into a steel blue one, keeping its shading."""
    src = Image.open(RA / "dialog.png").convert("RGBA")
    out = src.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if r > g + 6 and r > b + 6:
                light = .35 * r + .65 * (g + b) / 2
                px[x, y] = (round(light * .66), round(light * .92), min(255, round(light * 1.38)), a)
    out.save(OUT / "ezdialog.png")


def sidebar():
    """Put our emblem where the two radar screens carry faction symbols."""
    sheet = Image.open(RA / "sidebar.png").convert("RGBA")
    radar = Image.new("RGBA", (222, 222), (0, 0, 0, 255))
    d = ImageDraw.Draw(radar)
    for i in range(0, 222, 37):
        d.line((i, 0, i, 221), fill=(22, 40, 66, 255))
        d.line((0, i, 221, i), fill=(22, 40, 66, 255))
    mark = emblem(176, words=False)
    radar.alpha_composite(mark, (23, 23))
    for top in (67, 290):
        sheet.paste(radar, (290, top))
    sheet.save(OUT / "ezsidebar.png")


def generate():
    OUT.mkdir(exist_ok=True)
    loadscreen()
    panels()
    sidebar()


if __name__ == "__main__":
    generate()
