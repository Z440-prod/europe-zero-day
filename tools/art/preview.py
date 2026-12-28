#!/usr/bin/env python3
"""Frame strips and looping GIFs of sprite sheets in game colours, in tools/art/out/preview. Usage: preview.py NAME..."""
import sys

from PIL import Image

from build import BITS, COLOURS, HERE

OUT = HERE / "out" / "preview"
GROUND = (92, 104, 60)
TEAM = [(int(230 - i * 13), int(60 - i * 3), int(40 - i * 2)) for i in range(16)]


def frames(name):
    sheet = Image.open(BITS / f"{name}.png")
    w, h = map(int, sheet.info["FrameSize"].split(","))
    columns = sheet.width // w
    result = []
    for i in range(int(sheet.info["FrameAmount"])):
        data = sheet.crop((i % columns * w, i // columns * h, i % columns * w + w, i // columns * h + h)).tobytes()
        out = Image.new("RGB", (w, h))
        out.putdata([GROUND if k == 0 else (40, 46, 28) if k == 4 else TEAM[k - 80] if 80 <= k < 96 else COLOURS[k]
                     for k in data])
        result.append(out)
    return result


def strip(name, per_row=8, scale=3):
    cells = frames(name)
    w, h = cells[0].size
    rows = (len(cells) + per_row - 1) // per_row
    image = Image.new("RGB", (per_row * (w + 1), rows * (h + 1)), (200, 200, 200))
    for i, cell in enumerate(cells):
        image.paste(cell, (i % per_row * (w + 1), i // per_row * (h + 1)))
    image.resize((image.width * scale, image.height * scale), Image.NEAREST).save(OUT / f"{name}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:]:
        strip(name)
        cells = [f.resize((f.width * 4, f.height * 4), Image.NEAREST) for f in frames(name)[:8]]
        cells[0].save(OUT / f"{name}.gif", save_all=True, append_images=cells[1:], duration=120, loop=0)
