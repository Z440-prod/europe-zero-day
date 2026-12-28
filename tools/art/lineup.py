#!/usr/bin/env python3
"""Contact sheet of units as they look in the game, turret on hull, in eight headings. Usage: lineup.py OUT NAME...

NAME is a sequence image whose files are bits/NAME.png and, if there is one, bits/NAME-turret.png or NAMEturret.png.
Rotor sheets of the world map's transport are drawn on top. The last columns show the animation states of one heading.
"""
import sys

from PIL import Image, ImageDraw

import preview
from build import BITS

SCALE, CELL = 2, 88
ROTORS = {"ezchinook": ("ezrotorl", (16, 12.4), (-20, 18)), "eztran": ("ezrotor3", (11.5, 9.8), (-15, 15))}
MOUNT = {"ezaegis": 29.4}


def layers(name):
    """(frames, frame size, per facing) of a sheet with its transparent pixels kept."""
    sheet = Image.open(BITS / f"{name}.png")
    w, h = map(int, sheet.info["FrameSize"].split(","))
    columns = sheet.width // w
    colours = preview.frames(name)
    masks = []
    for i in range(len(colours)):
        data = sheet.crop((i % columns * w, i // columns * h, i % columns * w + w, i // columns * h + h)).tobytes()
        masks.append(Image.frombytes("L", (w, h), bytes(255 if v else 0 for v in data)))
    return list(zip(colours, masks))


def cell(parts, size):
    from math import cos, pi, sin
    out = Image.new("RGB", (size, size), preview.GROUND)
    for (colour, mask), facing, (forward, up) in parts:
        a = facing * pi / 16
        x, y = -sin(a) * forward, cos(a) * forward * .848 + up * .53
        out.paste(colour, (round(size / 2 + x - colour.width / 2), round(size / 2 - y - colour.height / 2)), mask)
    return out


def row(name):
    body = layers(name)
    states = len(body) // 32
    turret = next((layers(n) for n in (f"{name}-turret", f"{name}turret") if (BITS / f"{n}.png").exists()), None)
    rotor = ROTORS.get(name)
    cells = []
    for facing, state in [(f, 0) for f in range(0, 32, 4)] + [(10, s) for s in range(states)]:
        parts = [(body[facing * states + state], facing, (0, 0))]
        if turret:
            parts.append((turret[facing], facing, (MOUNT.get(name, 0), 0)))
        if rotor:
            blades = layers(rotor[0])
            parts += [(blades[state], facing, at) for at in rotor[1:]]
        cells.append(cell(parts, CELL if body[0][0].width <= CELL else 96))
    return cells


def main():
    out, *names = sys.argv[1:]
    rows = [row(n) for n in names]
    width = max(sum(c.width for c in r) for r in rows)
    sheet = Image.new("RGB", (width, sum(r[0].height for r in rows)), preview.GROUND)
    draw, y = ImageDraw.Draw(sheet), 0
    for name, cells in zip(names, rows):
        x = 0
        for c in cells:
            sheet.paste(c, (x, y))
            x += c.width
        draw.text((2, y + 1), name, fill=(255, 255, 255))
        y += cells[0].height
    sheet.resize((sheet.width * SCALE, sheet.height * SCALE), Image.NEAREST).save(out)


if __name__ == "__main__":
    main()
