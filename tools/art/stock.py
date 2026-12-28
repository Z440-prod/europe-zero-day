#!/usr/bin/env python3
"""Finish the redrawn stock units: burning husks, the medic and mods/ezd/sequences/stock.yaml. Usage: stock.py

Run it after build.py has rendered harv, harvhalf, harvempty, mcv, ca, caturret, dd, ddturret, ss and lst
(stockunits.py). It reads their sheets, so it needs no Blender.
"""
import random

from PIL import Image

import infantry
from build import BITS, COLOURS, ROOT, nearest, save_sheet

# Husk image: (sheet of the living unit, frames per heading of its driving loop).
HUSKS = {"hhusk": ("ezharv", 3), "hhusk2": ("ezharvempty", 3), "mcvhusk": ("ezmcv", 3)}
FLICKER = 4


def cells(name):
    sheet = Image.open(BITS / f"{name}.png")
    w, h = map(int, sheet.info["FrameSize"].split(","))
    columns = sheet.width // w
    return [sheet.crop((i % columns * w, i // columns * h, i % columns * w + w, i // columns * h + h))
            for i in range(int(sheet.info["FrameAmount"]))]


def husk(name, source, states):
    """The wreck of a unit: its own outline charred, with flames and smoke that loop."""
    living = cells(source)
    soot = [nearest(c) for c in ((26, 22, 20), (44, 36, 30), (66, 52, 40), (92, 62, 40))]
    flames = [nearest(c) for c in ((180, 52, 16), (236, 118, 24), (255, 190, 50), (255, 236, 140))]
    charred = {}
    for i in range(1, 256):
        # Darken by a ramp of soot, keeping the shading of the model; team colours burn off too.
        level = 0.5 if 80 <= i < 96 else sum(COLOURS[i]) / 765
        charred[i] = 4 if i == 4 else soot[min(3, int(level * 5))]
    frames = []
    for facing in range(32):
        base = living[facing * states]
        width, height = base.size
        data = list(base.getdata())
        rng = random.Random(f"{name}{facing // 2}")
        body = [(i % width, i // width) for i, v in enumerate(data) if v > 4]
        data = [charred.get(v, 0) if rng.random() > 0.08 or v <= 4 else soot[0] for v in data]
        # Two fires on the upper half of the wreck.
        upper = sorted(body, key=lambda p: p[1])[: len(body) // 2]
        spots = rng.sample(upper, 2)
        for phase in range(FLICKER):
            image = Image.new("P", base.size)
            image.putdata(data)
            pixels = image.load()
            for k, (x, y) in enumerate(spots):
                tall = (6, 8, 5, 7)[(phase + k * 2) % 4]
                for h in range(tall):
                    half = max(0, round((1 - h / tall) * 2))
                    lean = (0, 1, 0, -1)[(phase + h // 2 + k) % 4]
                    for dx in range(-half, half + 1):
                        level = 3 if h < 2 and not dx else 2 if not dx else 1 if h < tall * 0.6 else 0
                        if 0 <= x + dx + lean < width and y - h >= 0:
                            pixels[x + dx + lean, y - h] = flames[level]
            # A thread of translucent smoke drifting up.
            x, y = spots[0]
            for puff in range(3):
                rise = 7 + (puff * 4 + phase) % 12
                cx, cy, r = x + rise // 3, y - rise, 1 + rise // 6
                for py in range(max(0, cy - r), min(height, cy + r + 1)):
                    for px in range(max(0, cx - r), min(width, cx + r + 1)):
                        if (px - cx) ** 2 + (py - cy) ** 2 <= r * r and pixels[px, py] == 0 and (px + py) % 2:
                            pixels[px, py] = 4
            frames.append(image)
    save_sheet(BITS / f"ez{name}.png", living[0].width, frames)
    print(f"built ez{name}: {len(frames)} frames")


def entry(name, filename, **fields):
    lines = [f"\t{name}:", f"\t\tFilename: {filename}"]
    return lines + [f"\t\t{key.replace('_', '-')}: {value}" for key, value in fields.items()]


def heading(name, filename, start=0, length=1, stride=None, facings=32, **fields):
    return entry(name, filename, Start=start, Length=length, Stride=stride or length, Facings=facings,
                 UseClassicFacings=False, **fields)


def sequences():
    images = {}
    for image, sheet in (("harv", "ezharv.png"), ("harvhalf", "ezharvhalf.png"), ("harvempty", "ezharvempty.png")):
        images[image] = (heading("idle", sheet, stride=3)
                         + heading("move", sheet, length=3, Tick=70)
                         + heading("harvest", sheet, start=96, length=4, facings=8, Tick=70)
                         # The refinery takes the truck facing west; only that heading is drawn.
                         + entry("dock", sheet, Start=128, Length=4, Tick=110)
                         + entry("dock-loop", sheet, Start=132, Length=4, Tick=90))
    images["mcv"] = heading("idle", "ezmcv.png", stride=3) + heading("move", "ezmcv.png", length=3, Tick=70)
    for image in HUSKS:
        images[image] = heading("idle", f"ez{image}.png", length=FLICKER, Tick=110, ZOffset=-1023)
    for image, turret in (("ca", "ezcaturret.png"), ("dd", "ezddturret.png")):
        images[image] = heading("idle", f"ez{image}.png", length=4, Tick=220) + heading("turret", turret)
    images["ss"] = heading("idle", "ezss.png", length=4, Tick=220)
    images["ss"].insert(1, "\t\t-InterpolatedFacings:")
    closing = ", ".join(str(facing * 8 + k) for facing in range(32) for k in (7, 6, 5, 4))
    images["lst"] = (heading("idle", "ezlst.png", length=4, stride=8, Tick=220)
                     + heading("open", "ezlst.png", start=4, length=4, stride=8, Tick=150)
                     + heading("close", "ezlst.png", length=4, Tick=150, Frames=closing)
                     + heading("unload", "ezlst.png", start=7, length=1, stride=8, ZOffset=-511))

    medic = []
    table = infantry.layout("medi")
    aliases = [(a, a) for a in table if a != "idle1"] + [("idle", "idle1")]
    for key, anim in aliases:
        start, count, facings = table[anim]
        fields = {"Start": start, "Length": count, "Stride": count, "Facings": facings}
        if infantry.ANIMS[anim][2]:
            fields["Tick"] = infantry.ANIMS[anim][2]
        medic += entry(key, "ezmedi.png", **fields)
    images["medi"] = medic

    # Jets and the mod's boats: the loop of lights, exhaust and swell (see aircraft.py).
    for image, sheet, tick in (("ezrafale", "ezrafale", 110), ("ezgripen", "ezgripen", 110),
                               ("ezhvfighter", "ezhv_fighter", 110), ("ezhvbomber", "ezhv_bomber", 110),
                               ("ezhvcruise", "ezhv_cruise", 80), ("ezsea", "ezsea", 160),
                               ("ezmagura", "ezmagura", 180), ("ezs80", "ezs80", 240)):
        images[image] = heading("idle", f"{sheet}.png", length=4, Tick=tick)

    # Turning radar and charging coils. The turret frames follow the body frames on the rail tank's sheet.
    images["ezskyranger"] = heading("turret", "ezskyranger-turret.png", length=4, Tick=140)
    images["ezhvrail"] = heading("turret", "ezhv_rail.png", start=96, length=4, Tick=90)

    images["ezfx"] = entry("ddos", "ezfx_ddos.png", Length=8, Tick=90, ZOffset=1023)

    text = "# Written by tools/art/stock.py.\n\n" + "\n\n".join(
        "\n".join([f"{image}:", *lines]) for image, lines in images.items()) + "\n"
    (ROOT / "mods" / "ezd" / "sequences" / "stock.yaml").write_text(text)


if __name__ == "__main__":
    for name, (source, states) in HUSKS.items():
        husk(name, source, states)
    infantry.build("medi")
    sequences()
    print("wrote sequences/stock.yaml")
