#!/usr/bin/env python3
"""Sprites of the famous places on the maps. Usage: landmarks.py [NAME...] [--assemble] [--contact]

Writes mods/ezd/bits/ezlm_NAME.png and the sequences in mods/ezd/sequences/landmarks.yaml, or world.yaml for the
places of the world map; entries of places that are not rendered stay as they are. The same file runs inside Blender to
render the passes; --assemble reuses the renders already there.

Models are laid out in map pixels (24 to a cell) around the centre of the place's whole composition in
tools/mapgen/landmarks.py, x east and y north, so walls and gates land on the cells that block units. Heights are
roughly screen pixels. Each sheet holds 8 idle frames and 8 damaged ones.
"""
import math
import os
import random
import subprocess
import sys
from math import cos, pi, sin, tau
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = HERE / "out" / "landmarks"
sys.path.insert(0, str(HERE))

FRAMES = 8
SUPER = 3

# Cells of the stock actors the compositions are made of.
SIZES = dict(v01=2, v10=1, v15=1, v18=1, miss=3, bio=2, oilb=2, windmill=1, brik=1)
# Highest point above the centre in screen pixels, and ZOffset where the picture has to cover its own walls.
TOPS = dict(bigben=90, eiffel=150, brandenburg=78, colosseum=96, royalpalace=88, culturepalace=136, lavra=120,
            stbasil=120, anitkabir=110, cityhall=100, acropolis=100, hagia=104, pisa=100, atomium=112,
            kinderdijk=64, schonbrunn=104, praguecastle=120, neuschwanstein=124, stonehenge=84, edinburgh=110,
            liberty=150, forbiddencity=100, berlaymont=100, tajmahal=140, tokyotower=164, redeemer=150)
ZOFFSETS = dict(brandenburg=600, colosseum=2300, lavra=600, pisa=1100, stonehenge=4300,
                forbiddencity=600, berlaymont=600, tajmahal=1100)

# The capitals' landmarks of the world map: the composition each picture is drawn for, as in tools/mapgen/landmarks.py
# (which wins if it names the same place). (actor, dx, dy), the named part first.
WORLD = {
    "liberty": [("v01", 1, 1), *((("brik", x, y) for x in range(4) for y in range(4)
                                  if (x in (0, 3) or y == 0) or (y == 3 and x not in (1, 2))))],
    "forbiddencity": [("miss", 2, 0), ("v10", 0, 1), ("v10", 6, 1), *(("brik", x, 4) for x in (0, 1, 2, 4, 5, 6))],
    "berlaymont": [("miss", 1, 0), ("v10", 0, 1), ("v10", 4, 1), *(("v18", x, 3) for x in range(5))],
    "tajmahal": [("miss", 1, 1), ("v10", 0, 0), ("v10", 4, 0), ("v10", 0, 3), ("v10", 4, 3), ("v18", 2, 4), ("v18", 2, 5)],
    "tokyotower": [("oilb", 1, 1), ("v18", 0, 0), ("v18", 3, 0), ("v18", 0, 3), ("v18", 3, 3)],
    "redeemer": [("v01", 2, 2), *(("brik", x, y) for x in range(6) for y in range(6)
                                  if (x in (0, 5) or y in (0, 5)) and not (y == 5 and x in (2, 3)))],
}


def places():
    """{name: composition cells, the named part's cells, render frame and ZOffset}."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("ezd_places", ROOT / "tools" / "mapgen" / "landmarks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = {}
    parts_of = {**WORLD, **{name: entry[2] for name, entry in module.LANDMARKS.items()}}
    for name, parts in parts_of.items():
        cells = tuple(max(part[1 + i] + SIZES[part[0]] for part in parts) for i in (0, 1))
        kind, dx, dy = parts[0]
        anchor = (dx, dy, SIZES[kind], SIZES[kind])
        if name == "kinderdijk":
            # A row of separate mills: only the named one gets a new picture, on its own cell.
            cells, anchor = (1, 1), (0, 0, 1, 1)
        frame = 2 * max(cells[0] * 12 + 64, TOPS[name] + 32)
        result[name] = dict(cells=cells, anchor=anchor, frame=frame, z=ZOFFSETS.get(name, 0))
    return result


PLACES = places()


# ---------------------------------------------------------------- models

class Art:
    """Pixel-unit parts: self.v is always there, self.f breaks off when damaged, self.r is the debris left."""

    def __init__(self, builder, px, material, t, seed):
        self.v, self.f, self.r = (px(builder, group) for group in ("body", "fragile", "rubble"))
        self.material, self.t = material, t
        self.rng = random.Random(seed)

    def m(self, rgb, rough=.75, vary=.14, glow=0.0, metal=0.0):
        return self.material(f"lm{rgb}{rough}{glow}{metal}", rgb, rough, metal, vary, glow, scale=9)

    def c(self, place, x, y):
        """Centre of a composition cell in model pixels."""
        w, h = PLACES[place]["cells"]
        return (x + .5 - w / 2) * 24, (h / 2 - y - .5) * 24

    def pyramid(self, mat, x, y, z, w, l, h, tip=.04, v=None):
        (v or self.v).box(mat, x, y, z, w, l, h, taper=(tip, tip), bevel=.2)

    def gable(self, mat, x, y, z, w, l, h, v=None):
        """A pitched roof with its ridge east to west."""
        a, b = w / 2, l / 2
        (v or self.v).hull(mat, [(x - a, y - b, z), (x + a, y - b, z), (x - a, y + b, z), (x + a, y + b, z),
                                 (x - a + 1, y, z + h), (x + a - 1, y, z + h)], .2)

    def pediment(self, mat, x, y, z, w, h, v=None):
        """A triangle facing south."""
        (v or self.v).hull(mat, [(x + dx, y + dy, z + dz) for dy in (0, 4)
                                 for dx, dz in ((-w / 2, 0), (w / 2, 0), (0, h))], .2)

    def windows(self, x, y, z, w, n, h=4, ww=2.2, rows=1, gap=7, lit=0, v=None, dark=(40, 46, 66)):
        """Rows of windows on a south face at y; every lit-th one glows and they take turns."""
        v = v or self.v
        for row in range(rows):
            for i in range(n):
                on = lit and (i * 3 + row * 5 + int(self.t * 8) // 2) % lit == 0
                mat = self.m((255, 204, 96), glow=1.6) if on else self.m(dark, .2, 0)
                v.box(mat, x - w / 2 + (i + .5) * w / n, y - .5, z + row * gap, ww, 1.2, h, bevel=0)

    def crenels(self, mat, x, y, z, w, n, v=None):
        for i in range(n):
            (v or self.v).box(mat, x - w / 2 + (i + .5) * w / n, y, z, w / n * .55, 4, 3.5, bevel=.2)

    def lamp(self, x, y, z, r=1.6, rgb=(255, 70, 50), offset=0, v=None):
        lit = (int(self.t * 8) + offset) % 4 < 2
        (v or self.v).ball(self.m(rgb if lit else (60, 40, 34), glow=2.5 if lit else 0), x, y, z, r if lit else r * .8)

    def flag(self, x, y, z, stripes, upright=False, w=16, h=10, pole=10, v=None, cross=None,
             pattern=None):
        """A waving flag flying east from the top of a pole; stripes run down, or along with upright.

        pattern(i, j) may give the colour of a patch in column i of 8, row j of 6, or None."""
        v = v or self.v
        v.rod(self.m((200, 200, 196)), (x, y, z - pole), (x, y, z + h * .9), .9, segments=6)
        v.ball(self.m((230, 190, 60), .3, metal=.6), x, y, z + h * .9 + 1, 1.5)
        cols, rows = 8, 6
        for i in range(cols):
            lift = sin(i * .85 - self.t * tau) * min(i, 4) * .45
            for j in range(rows):
                rgb = stripes[(i * len(stripes) // cols) if upright else (j * len(stripes) // rows)]
                if cross and (i == 2 or j in (2, 3)):
                    rgb = cross
                rgb = (pattern and pattern(i, j)) or rgb
                v.box(self.m(rgb, .6, 0), x + (i + .5) * w / cols + .6, y, z + h * .9 - (j + 1) * h / rows + lift,
                      w / cols + .15, 1.4, h / rows + .15, bevel=0)

    def birds(self, x, y, z, rx, ry, n=3, rgb=(238, 238, 232)):
        """A flock circling: each bird moves one place along in a loop."""
        mat = self.m(rgb, .9, 0)
        for i in range(n):
            a = tau * (i + self.t) / n
            bx, by, bz = x + cos(a) * rx, y + sin(a) * ry, z + sin(a * 2 + i) * 3
            flap = sin(tau * (self.t * 2 + i * .37)) * 2.6 + .8
            for side in (-1, 1):
                self.v.rod(mat, (bx, by, bz), (bx + side * 4.2, by, bz + flap), .95, segments=5)

    def onion(self, mat, x, y, z, r, stripe=None, v=None):
        v = v or self.v
        profile = [(0, .7), (.35, 1.0), (.75, 1.05), (1.15, .85), (1.5, .5), (1.85, .18), (2.2, .08)]
        for k, ((z0, r0), (z1, r1)) in enumerate(zip(profile, profile[1:])):
            v.cyl(stripe if stripe and k % 2 else mat, x, y, z + z0 * r, r0 * r, (z1 - z0) * r, r2=r1 * r, segments=14)
        gold = self.m((240, 196, 60), .3, 0, .25, .5)
        v.rod(gold, (x, y, z + 2.1 * r), (x, y, z + 2.1 * r + 6), .7, segments=5)
        v.rod(gold, (x - 2, y, z + 2.1 * r + 4), (x + 2, y, z + 2.1 * r + 4), .7, segments=5)

    def dome(self, mat, x, y, z, r, squash=.8, v=None):
        v = v or self.v
        v.ball(mat, x, y, z, r, scale=(1, 1, squash))

    def tree(self, x, y, r=6, rgb=(56, 92, 36)):
        self.v.cyl(self.m((80, 56, 34)), x, y, 0, 1.4, r)
        self.v.ball(self.m(rgb, .9, .4), x, y, r + r * .6, r, scale=(1, 1, .9))

    def fire(self, x, y, z, smoke=False):
        """Flames that flicker in the debris; the bigger ones send up smoke."""
        for k, (dx, r) in enumerate(((-3.5, 3.6), (3.5, 3.0), (0, 4.2))):
            u = (self.t * 2 + k / 3) % 1
            self.r.cyl(self.m((244, 112, 24) if k < 2 else (255, 204, 60), glow=2.0), x + dx, y - k, z,
                       r * (1 - u * .35), 6 + u * 9, r2=.3)
        for k in range(3) if smoke else ():
            u = (k + self.t) / 3
            self.r.ball(self.m((70, 66, 64) if u < .6 else (112, 108, 104), .95, .3), x + u * 11, y, z + 12 + u * 30,
                        2.6 + u * 3.2)

    def rubble(self, x, y, spread, mat, n=14, z=0, size=4.5):
        rng = self.rng
        if n >= 16:
            self.fire(x, y - 2, z + 2)
        for _ in range(n):
            s = rng.uniform(1.6, size)
            self.r.box(mat, x + rng.uniform(-spread, spread), y + rng.uniform(-spread, spread) * .6,
                       z, s * 1.4, s, s * .7, rot=(rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 180)))

    def stump(self, mat, x, y, z, w, l, h):
        """A broken-off shaft: jagged remains in the damaged state, still burning."""
        self.fire(x, y - l * .3, z + h * .45, smoke=True)
        for i, (dx, dy) in enumerate(((-.3, -.2), (.25, .2), (.2, -.3), (-.2, .3), (0, 0))):
            self.r.box(mat, x + dx * w, y + dy * l, z, w * .45, l * .45, h * (.35 + .16 * i), taper=(.3, .5),
                       bevel=.2)


def bigben(a):
    v, f, m = a.v, a.f, a.m
    stone, dark = m((196, 164, 100), vary=.2), m((150, 120, 76))
    roof, gold = m((70, 88, 96), .5), m((232, 188, 64), .35, metal=.5)
    v.box(m((132, 128, 118)), -4, 0, 0, 100, 40, 2)
    # The long Palace of Westminster with its pinnacles.
    v.box(stone, -12, 6, 2, 68, 20, 20)
    a.gable(roof, -12, 6, 22, 68, 20, 9)
    a.windows(-12, -4, 5, 66, 14, h=5, rows=2, gap=8, lit=5)
    for i in range(10):
        x = -45 + i * 7.4
        v.box(dark, x, -5, 2, 2.4, 3, 24)
        a.pyramid(dark, x, -5, 26, 2.8, 3, 7, v=f if i % 2 else v)
    # Victoria Tower.
    v.box(stone, -38, 6, 2, 17, 17, 40)
    a.windows(-38, -2.5, 24, 14, 3, h=10)
    for dx in (-8, 8):
        for dy in (-8, 8):
            v.box(dark, -38 + dx, 6 + dy, 2, 3, 3, 46)
            a.pyramid(gold, -38 + dx, 6 + dy, 48, 3.4, 3.4, 7)
    a.flag(-38, 6, 56, [(30, 50, 140)], w=18, h=11, pole=14, cross=(200, 40, 36))
    # The clock tower.
    x, y = 34, -4
    v.box(stone, x, y, 2, 17, 17, 52)
    a.windows(x, y - 8.5, 8, 12, 3, h=7, ww=1.8, rows=4, gap=10)
    v.box(dark, x, y, 54, 20, 20, 3)
    f.box(stone, x, y, 57, 19, 19, 18)
    f.rod(gold, (x, y - 9.6, 66), (x, y - 10.4, 66), 8, segments=20)
    f.rod(m((250, 246, 220), .4, 0, .7), (x, y - 10, 66), (x, y - 11, 66), 6.6, segments=20)
    hand = tau * a.t
    black = m((24, 24, 30))
    f.rod(black, (x, y - 11.6, 66), (x + sin(hand) * 5.6, y - 11.6, 66 + cos(hand) * 5.6), .75)
    f.rod(black, (x, y - 11.6, 66), (x + 3.4, y - 11.6, 68), .9)
    f.box(dark, x, y, 75, 21, 21, 3)
    a.pyramid(roof, x, y, 78, 17, 17, 16, .42, v=f)
    f.box(gold, x, y, 92, 7, 7, 7)
    a.pyramid(roof, x, y, 99, 8, 8, 14, v=f)
    a.lamp(x, y - 4, 96, 2, (255, 224, 110), v=f)
    a.stump(stone, x, y, 57, 17, 17, 18)
    a.rubble(x + 8, y - 14, 14, stone, 22)
    a.birds(2, 0, 82, 30, 14)


def eiffel(a):
    v, f, m = a.v, a.f, a.m
    iron = m((124, 92, 62), .5, .1, metal=.3)
    light = m((166, 130, 88), .5, .1, metal=.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            v.box(m((150, 146, 134)), sx * 34, sy * 26, 0, 15, 15, 4)
    levels = [(3, 34, 26), (24, 23, 16), (45, 16.5, 10), (80, 10, 6), (122, 5, 3.5), (162, 2.6, 2.2)]
    for (z0, x0, y0), (z1, x1, y1) in zip(levels, levels[1:]):
        g = f if z0 >= 80 else v
        width = 3.4 if z0 < 45 else 1.9
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.rod(iron, (sx * x0, sy * y0, z0), (sx * x1, sy * y1, z1), width, r2=width * .75, segments=6)
        for sy in (-1, 1):
            # Lattice on the front and back faces.
            g.rod(light, (-x0, sy * y0, z0), (x1, sy * y1, z1), .85, segments=5)
            g.rod(light, (x0, sy * y0, z0), (-x1, sy * y1, z1), .85, segments=5)
            g.rod(iron, (-x1, sy * y1, z1), (x1, sy * y1, z1), 1.3, segments=5)
        for sx in (-1, 1):
            g.rod(iron, (sx * x1, -y1, z1), (sx * x1, y1, z1), 1.3, segments=5)
    # The great arches and the two viewing platforms.
    for sy in (-1, 1):
        points = [(26 * cos(pi * i / 10), sy * 21, 4 + 24 * sin(pi * i / 10)) for i in range(11)]
        for p, q in zip(points, points[1:]):
            v.rod(light, p, q, 1.7, segments=6)
    for z, w, l in ((26, 52, 28), (46, 39, 18)):
        v.box(iron, 0, 0, z, w, l, 4)
        v.box(light, 0, 0, z + 4, w + 2, l + 2, 1.2)
        for i in range(int(w // 6)):
            a.lamp(-w / 2 + 3 + i * 6, -l / 2 - 1.5, z + 2, 1.1, (255, 208, 90), offset=i % 2 * 2)
    f.box(iron, 0, 0, 122, 16, 14, 4)
    f.box(light, 0, 0, 162, 8, 8, 6)
    f.rod(iron, (0, 0, 168), (0, 0, 184), 1.0, segments=6)
    a.lamp(0, -2, 185, 2.4, v=f)
    for i, z in enumerate((64, 96, 108, 140)):
        a.lamp((-1) ** i * (6 if z < 90 else 3), -6 if z < 90 else -4, z, 1.2, (255, 240, 170), offset=i, v=f)
    for i, x in enumerate((-4.5, 4.5)):
        a.r.rod(iron, (x * 2, x, 80), (x * 3, x, 94 + i * 7), 1.6, segments=5)
    a.r.rod(iron, (14, -32, 3), (44, -40, 7), 2.6, segments=5)
    a.rubble(24, -36, 18, iron, 20, size=4)
    a.flag(0, -24, 62, [(30, 60, 160), (240, 240, 240), (210, 40, 40)], upright=True, w=13, h=8, pole=12)
    a.birds(0, 0, 128, 40, 20)


def brandenburg(a):
    v, f, m = a.v, a.f, a.m
    stone, pale = m((174, 154, 116)), m((196, 178, 140))
    copper = m((76, 150, 118), .5, .2, metal=.3)
    for x in (-48, 0, 48):
        v.box(stone, x, 0, 0, 22, 30, 2.5)
        for y in (-8, 8):
            for dx in (-6, 6):
                v.cyl(pale, x + dx, y, 2, 4.2, 40, r2=3.4, segments=12)
                v.box(stone, x + dx, y, 42, 10, 10, 3)
    v.box(pale, 0, 0, 45, 126, 24, 9)
    for i in range(20):
        v.box(m((110, 92, 66)), -57 + i * 6, -12.4, 47, 2, 1, 5, bevel=0)
    v.box(stone, 0, 0, 54, 130, 26, 3)
    v.box(pale, 0, 2, 57, 52, 16, 10)
    for i in range(7):
        v.box(m((128, 108, 76)), -21 + i * 7, -6.4, 59, 4, 1, 6, bevel=0)
    # The Quadriga.
    f.box(stone, 0, -2, 67, 36, 14, 3)
    for i, x in enumerate((-13, -5, 5, 13)):
        rear = sin(tau * a.t + i * 1.6) * .6
        f.box(copper, x, -3, 73, 5.5, 9, 6 + rear)
        for dy in (-3, 3):
            f.box(copper, x, -3 + dy, 70, 2.2, 2.2, 4, bevel=0)
        f.rod(copper, (x, -6, 77), (x, -9, 85 + rear), 2.1)
        f.ball(copper, x, -10, 85 + rear, 2.6)
    f.box(copper, 0, 5, 70, 14, 7, 9)
    f.rod(copper, (0, 5, 79), (0, 5, 90), 2.8, r2=1.6)
    f.ball(copper, 0, 5, 92, 2.8)
    f.rod(copper, (4, 4, 80), (4, 4, 100), .9)
    f.ball(m((240, 196, 60), .3, 0, .3, .5), 4, 4, 101, 3)
    for side in (-1, 1):
        a.flag(side * 46, 0, 68, [(34, 32, 34), (200, 40, 36), (232, 188, 40)], w=15, h=10, pole=12,
               v=v if side < 0 else f)
    for x in (-24, 24):
        a.lamp(x, -13, 45, 1.6, (255, 214, 100))
    a.r.box(copper, -6, -2, 67, 9, 9, 6, rot=(20, 30, 40))
    a.r.box(copper, 9, 0, 67, 5, 12, 5, rot=(60, 10, 100))
    a.rubble(52, -24, 14, pale, 20)
    a.rubble(2, 0, 30, stone, 12, z=57, size=4)
    a.birds(0, 0, 100, 66, 14)


def square_ring(t, a, b, power=3.6):
    """A point on a rounded square, so that it lies on the ring of wall cells."""
    c, s = cos(t), sin(t)
    return (a * abs(c) ** (2 / power) * (1 if c >= 0 else -1),
            b * abs(s) ** (2 / power) * (1 if s >= 0 else -1))


def colosseum(a):
    v, m = a.v, a.m
    stone, pale, dark = m((206, 172, 116), vary=.2), m((226, 196, 140), vary=.2), m((66, 46, 30))
    paving = m((146, 132, 106), vary=.25)
    # Paving over the whole ring of wall cells, open in the middle for whoever gets inside.
    for x, y, w, l in ((0, 47, 120, 26), (-47, 0, 26, 68), (47, 0, 26, 68), (-36, -47, 48, 26), (36, -47, 48, 26)):
        v.box(paving, x, y, 0, w, l, 2)
    n = 40
    for i in range(n):
        t = tau * (i + .5) / n
        x, y = square_ring(t, 50, 47)
        x2, y2 = square_ring(t + .02, 50, 47)
        turn = math.degrees(math.atan2(y2 - y, x2 - x))
        front = -sin(t)
        if front > .93:
            continue  # the gate
        # The outer wall still stands to full height only round the north and east.
        tiers = 3 if (t < 2.5 or t > 5.9) else 2 if front < .3 else 1
        broken = .7 < t < 1.9 or 3.6 < t < 4.6
        for tier in range(tiers):
            top = tier == 2 or (tier == 1 and broken)
            g = a.f if (top and broken) else v
            z = 2 + tier * 11
            g.box(pale if tier % 2 else stone, x, y, z, 9.2, 7, 11, rot=(0, 0, turn), bevel=.25)
            nx, ny = x * 3.1 / math.hypot(x, y), y * 3.1 / math.hypot(x, y)
            for sign in (1, -1):
                g.box(dark, x + nx * sign, y + ny * sign, z + 1.5, 4.2, 1.6, 7, rot=(0, 0, turn), bevel=1.2)
            g.box(pale, x, y, z + 10, 9.6, 8.4, 1.6, rot=(0, 0, turn), bevel=0)
        xi, yi = square_ring(t, 39, 36)
        v.box(dark if i % 2 else stone, xi, yi, 2, 7.6, 6, 7 if front < .5 else 4, rot=(0, 0, turn))
    for x in (-13, 13):
        v.box(stone, x, -46, 2, 7, 10, 20)
        a.flag(x, -46, 32, [(30, 140, 70), (240, 240, 236), (206, 40, 40)], upright=True, w=13, h=8, pole=11)
    for i, (x, y) in enumerate(((-30, -38), (30, -38), (-44, 20), (44, 20))):
        a.lamp(x, y, 16, 1.8, (255, 170, 60), offset=i)
    a.rubble(-20, 42, 16, stone, 18, z=2)
    a.rubble(-42, -30, 14, pale, 18, z=2)
    a.birds(0, 4, 58, 34, 24, rgb=(70, 66, 74))


def stonehenge(a):
    v, m = a.v, a.m
    grass, earth = m((96, 108, 62), .95, .3), m((152, 134, 96), .95, .25)
    stone, dark = m((150, 148, 136), .9, .3), m((118, 116, 108), .9, .3)
    for x, y, w, l in ((0, 48, 120, 26), (-48, 0, 26, 70), (48, 0, 26, 70), (-36, -48, 48, 26), (36, -48, 48, 26)):
        v.box(grass, x, y, 0, w, l, 3, bevel=2)
    v.cyl(earth, 0, 0, 0, 30, 1.2)
    for i in range(30):
        t = tau * i / 30
        x, y = square_ring(t, 52, 52, 2.8)
        if not (-sin(t) > .9):
            v.ball(earth, x, y, 3, 4, scale=(1, 1, .3))
    # The sarsen circle: standing stones with lintels, one on every wall cell.
    for i in range(16):
        t = tau * i / 16
        x, y = square_ring(t, 48, 48, 3.0)
        if -sin(t) > .97:
            continue
        x2, y2 = square_ring(t + .03, 48, 48, 3.0)
        turn = math.degrees(math.atan2(y2 - y, x2 - x))
        fallen = i in (3, 7, 14)
        g = a.f if fallen else v
        g.box(stone if i % 2 else dark, x, y, 2, 11, 8, 22 + i % 3 * 2, taper=(.8, .8), rot=(0, 0, turn), bevel=1.6)
        if i % 4 in (0, 1) and not fallen:
            tn = tau * (i + .5) / 16
            mx, my = square_ring(tn, 48, 48, 3.0)
            turn2 = math.degrees(math.atan2(*reversed([q - p for p, q in zip(
                square_ring(t, 48, 48, 3.0), square_ring(tau * (i + 1) / 16, 48, 48, 3.0))])))
            (a.f if i % 8 == 1 else v).box(dark, mx, my, 25, 23, 7.5, 6, rot=(0, 0, turn2), bevel=1.4)
        if fallen:
            a.r.box(stone, x * 1.02, y * .98, 3, 22, 9, 6, rot=(8, 6, turn + 35), bevel=1.6)
            a.r.box(dark, x, y, 2, 9, 7, 9, taper=(.6, .5), rot=(0, 0, turn))
    # Trilithons in a horseshoe.
    for i, (x, y) in enumerate(((-20, 6), (0, 20), (20, 6))):
        g = a.f if i == 2 else v
        for dx in (-6, 6):
            v.box(dark, x + dx, y, 0, 8, 8, 30 if g is v else 16, taper=(.82, .82), bevel=1.6)
            if g is a.f:
                a.f.box(dark, x + dx, y, 16, 7.4, 7.4, 14, taper=(.9, .9), bevel=1.6)
        g.box(stone, x, y, 30, 23, 9, 7, bevel=1.6)
    a.r.box(stone, 22, -8, 1, 22, 9, 6, rot=(0, 8, 70), bevel=1.6)
    # A midsummer fire.
    for k in range(4):
        v.rod(m((70, 48, 30)), (-6, -10 + k * 2 - 3, 2), (6, -4 - k * 2, 3), 1.2)
    for k, (dx, r) in enumerate(((-2.5, 3.4), (2.5, 2.8), (0, 3))):
        u = (a.t * 2 + k / 3) % 1
        v.cyl(m((250, 140, 30) if k < 2 else (255, 214, 80), glow=2.2), dx, -7, 3, r * (1 - u * .4), 6 + u * 9, r2=.3)
    a.birds(0, 6, 56, 36, 24, rgb=(40, 40, 48))


def royalpalace(a):
    v, f, m = a.v, a.f, a.m
    wall, trim = m((226, 214, 186)), m((246, 240, 220))
    roof, stone = m((96, 100, 116), .5), m((170, 164, 148))
    v.box(stone, 0, 24, 0, 116, 50, 2.5)
    for side in (-1, 1):
        v.box(wall, side * 34, 28, 2, 42, 24, 24)
        a.gable(roof, side * 34, 28, 26, 42, 24, 7)
        v.box(trim, side * 34, 15.6, 24, 43, 2, 3)
        a.windows(side * 34, 16, 6, 40, 6, h=6, rows=2, gap=10, lit=5)
        v.box(wall, side * 52, 20, 2, 16, 32, 30)
        a.gable(roof, side * 52, 20, 32, 16, 32, 7)
        a.windows(side * 52, 4, 6, 14, 2, h=6, rows=2, gap=11)
    v.box(wall, 0, 22, 2, 30, 32, 34)
    a.windows(0, 6, 6, 28, 4, h=7, rows=2, gap=12, lit=4)
    for i in range(6):
        v.cyl(trim, -15 + i * 6, 4, 2, 1.7, 30)
    v.box(trim, 0, 5, 32, 34, 5, 4)
    a.pediment(trim, 0, 3, 36, 34, 12, v=f)
    f.cyl(trim, 0, 24, 36, 10, 10)
    a.dome(roof, 0, 24, 46, 11, v=f)
    a.flag(0, 24, 68, [(200, 36, 36), (244, 196, 40), (244, 196, 40), (200, 36, 36)], w=20, h=12, pole=16, v=f)
    for i in range(9):
        v.ball(m((150, 144, 130)), -52 + i * 13, 15, 29, 1.8)
    # A fountain in the court, between the gardens.
    v.cyl(stone, 0, -38, 0, 17, 5)
    v.cyl(m((70, 130, 190), .15), 0, -38, 4, 14, 1.6)
    v.cyl(trim, 0, -38, 4, 3, 12)
    water = m((196, 228, 250), .2, 0, .5)
    for i in range(8):
        ang = tau * i / 8
        for k in range(3):
            u = (k + a.t) / 3
            v.ball(water, cos(ang) * 12 * u, -38 + sin(ang) * 12 * u, 16 + 8 * u - 18 * u * u, 1.5)
    for x in (-30, -18, 18, 30):
        a.tree(x, -34, 5)
    a.stump(wall, 0, 22, 36, 20, 20, 10)
    a.rubble(10, -4, 20, trim, 24)
    a.birds(-26, 4, 62, 24, 16)


def culturepalace(a):
    v, f, m = a.v, a.f, a.m
    wall, dark = m((214, 188, 140)), m((160, 132, 94))
    gold = m((238, 192, 62), .35, 0, .2, .5)
    v.box(m((140, 136, 124)), 0, 0, 0, 94, 50, 2.5)
    v.box(wall, 0, 2, 2, 88, 36, 22)
    a.windows(0, -16, 5, 84, 17, h=6, rows=2, gap=9, lit=4)
    for side in (-1, 1):
        v.box(wall, side * 36, -4, 2, 16, 30, 34)
        a.windows(side * 36, -19, 6, 13, 3, h=5, rows=3, gap=9, lit=3)
        v.box(dark, side * 36, -4, 36, 18, 32, 3)
        a.pyramid(wall, side * 36, -4, 39, 10, 12, 12, .3)
        a.pyramid(gold, side * 36, -4, 51, 3, 3, 8)
        a.flag(side * 24, -18, 34, [(244, 244, 240), (210, 36, 50)], w=13, h=9, pole=12)
    tiers = ((24, 42, 28, 34), (58, 30, 22, 30), (88, 20, 16, 22), (110, 12, 12, 16))
    for k, (z, w, l, h) in enumerate(tiers):
        g = f if k >= 2 else v
        g.box(wall, 0, 4, z, w, l, h)
        a.windows(0, 4 - l / 2, z + 4, w - 4, max(2, int(w // 5.5)), h=5, rows=h // 9, gap=9, lit=3, v=g)
        g.box(dark, 0, 4, z + h, w + 3, l + 3, 2.5)
        for sx in (-1, 1):
            a.pyramid(gold, sx * (w / 2), 4 - l / 2, z + h + 2, 3.6, 3.6, 8, v=g)
    f.rod(gold, (0, 4 - 6.4, 100), (0, 4 - 8, 100), 6, segments=18)
    f.rod(m((250, 248, 228), .4, 0, .6), (0, 4 - 8, 100), (0, 4 - 8.8, 100), 4.8, segments=18)
    f.rod(m((30, 30, 34)), (0, -5.4, 100), (sin(tau * a.t) * 4, -5.4, 100 + cos(tau * a.t) * 4), .7)
    a.pyramid(dark, 0, 4, 128, 9, 9, 14, .2, v=f)
    f.rod(gold, (0, 4, 138), (0, 4, 164), 1.4, r2=.4)
    a.lamp(0, 2, 166, 2.4, v=f)
    a.stump(wall, 0, 4, 58, 30, 22, 26)
    a.rubble(14, -22, 18, wall, 26)
    a.birds(0, 0, 118, 36, 18)


def lavra(a):
    v, f, m = a.v, a.f, a.m
    white, trim = m((238, 236, 226)), m((196, 188, 170))
    gold = m((244, 190, 48), .3, .1, .15, .55)
    green = m((58, 128, 96), .5)
    v.box(m((148, 140, 122)), 0, 0, 0, 160, 66, 2)
    # Dormition Cathedral: white walls, five golden domes.
    v.box(white, 8, 2, 2, 62, 34, 28)
    a.gable(green, 8, 2, 30, 62, 34, 9)
    a.windows(8, -15, 6, 56, 7, h=7, rows=2, gap=11)
    for i in range(4):
        a.pediment(trim if i % 2 else gold, -15 + i * 15.4, -17, 29, 14, 8)
    for x, y, z, r in ((-14, -8, 34, 7.5), (30, -8, 34, 7.5), (-12, 14, 36, 6.5), (28, 14, 36, 6.5), (8, 2, 44, 11)):
        g = f if r > 7 else v
        g.cyl(white, x, y, z - 6, r * .8, 14)
        for dx in (-.4, .4):
            g.box(m((40, 46, 66)), x + dx * r, y - r * .8, z - 1, 2, 1, 5, bevel=0)
        a.onion(gold, x, y, z + 8, r, v=g)
    # The Great Bell Tower.
    x = -56
    for k, (z, r, h) in enumerate(((2, 15, 24), (26, 12, 22), (48, 9.5, 20), (68, 7.5, 16))):
        g = f if k >= 2 else v
        g.cyl(white if k else trim, x, -2, z, r, h, segments=8)
        g.cyl(gold if k == 3 else green, x, -2, z + h - 2, r + 1.5, 3, segments=8)
        for dx in (-.5, 0, .5):
            g.box(m((44, 40, 50)), x + dx * r * 1.4, -2 - r - .2, z + 6, 2.4, 1.4, h - 12, bevel=0)
    a.dome(gold, x, -2, 86, 9, 1.0, v=f)
    a.onion(gold, x, -2, 94, 4, v=f)
    # Refectory with a green roof and its own cupola.
    v.box(m((232, 214, 170)), 60, 2, 2, 34, 28, 18)
    a.gable(green, 60, 2, 20, 34, 28, 10)
    a.windows(60, -12, 6, 30, 5, h=7, lit=4)
    v.cyl(white, 66, 2, 26, 5, 10)
    a.onion(green, 66, 2, 36, 6)
    a.flag(58, -20, 30, [(40, 100, 200), (248, 208, 40)], w=18, h=12, pole=28)
    for i in range(5):
        a.lamp(-30 + i * 17, -19, 5, 1.3, (255, 190, 80), offset=i)
    a.stump(white, x, -2, 48, 18, 18, 16)
    a.rubble(x + 4, -24, 14, white, 18)
    a.rubble(14, -26, 20, gold, 12, size=3.5)
    a.birds(2, 0, 90, 54, 20)


def stbasil(a):
    v, f, m = a.v, a.f, a.m
    brick, white = m((170, 62, 46), vary=.25), m((236, 228, 212))
    colours = [((200, 44, 40), (240, 236, 220)), ((40, 132, 84), (240, 208, 60)), ((46, 92, 180), (238, 234, 222)),
               ((232, 150, 40), (46, 120, 70)), ((180, 50, 110), (60, 150, 100)), ((40, 130, 150), (228, 80, 50))]
    v.box(m((150, 140, 122)), 0, -12, 0, 80, 62, 3)
    v.box(brick, 0, -12, 3, 70, 50, 16)
    for i in range(9):
        v.box(white, -30 + i * 7.5, -37.4, 5, 4.4, 1.4, 9, bevel=1.5)
        v.box(m((60, 34, 30)), -30 + i * 7.5, -37.8, 5, 2.6, 1.4, 7, bevel=1)
    v.box(white, 0, -12, 19, 72, 52, 2)
    chapels = ((-26, 6, 40, 8), (26, 6, 40, 8), (0, 12, 50, 8.5), (-28, -16, 30, 9), (28, -16, 30, 9),
               (-14, -28, 26, 8), (14, -28, 26, 8))
    for k, (x, y, top, r) in enumerate(chapels):
        g = f if k in (1, 4) else v
        g.cyl(brick, x, y, 21, r * .9, top - 21, segments=8)
        g.cyl(white, x, y, top - 2, r * 1.15, 3, segments=8)
        g.box(white, x, y - r * .9, 25, 3, 1.4, max(3, top - 33), bevel=1)
        g.cyl(white, x, y, top, r * .7, 5, segments=8)
        a.onion(m(colours[k % 6][0], .45, .08), x, y, top + 8, r, stripe=m(colours[k % 6][1], .45, .08), v=g)
        if g is f:
            a.stump(brick, x, y, 21, r * 1.8, r * 1.8, top - 14)
    # The central tent spire.
    v.cyl(brick, 0, -8, 21, 13, 36, segments=8)
    for i in range(3):
        v.box(white, -7 + i * 7, -21, 40, 3.4, 1.4, 11, bevel=1.2)
    v.cyl(white, 0, -8, 56, 15, 4, segments=8)
    f.cyl(m((188, 86, 58), vary=.3), 0, -8, 60, 12, 34, r2=2.6, segments=8)
    for i in range(3):
        f.cyl(white, 0, -8, 66 + i * 9, 10.6 - i * 2.8, 1.8, segments=8)
    f.cyl(white, 0, -8, 93, 3, 6)
    a.onion(m((240, 192, 56), .3, 0, .2, .5), 0, -8, 101, 4.5, v=f)
    a.stump(brick, 0, -8, 60, 22, 22, 18)
    for i in range(4):
        a.lamp(-24 + i * 16, -40, 16, 1.5, (255, 204, 90), offset=i)
    a.flag(34, -34, 36, [(240, 240, 240), (40, 74, 170), (206, 40, 40)], w=14, h=10, pole=34)
    a.rubble(14, -42, 20, brick, 22)
    a.rubble(-10, -40, 14, m(colours[1][0]), 8)
    a.birds(0, -6, 108, 30, 18)


def anitkabir(a):
    v, f, m = a.v, a.f, a.m
    stone, pale, shade = m((172, 146, 108)), m((196, 172, 130)), m((96, 76, 54))
    cx, cy = -12, 40
    v.box(m((176, 156, 118)), cx, 30, 0, 90, 66, 2.5)
    for k in range(3):
        v.box(pale if k % 2 else stone, cx, cy, 2 + k * 3.4, 84 - k * 5, 50 - k * 4, 3.4)
    v.box(shade, cx, cy + 4, 12, 58, 26, 30)
    for i in range(9):
        x = cx - 32 + i * 8
        for y in (cy - 16, cy + 18):
            g = f if (y < cy and i in (1, 2, 7)) else v
            g.box(pale, x, y, 12, 4.2, 4.2, 30)
            if g is f:
                a.r.box(pale, x, y, 12, 4.2, 4.2, 8 + i, taper=(.7, .7))
    for side in (-1, 1):
        v.box(pale, cx + side * 32, cy + 1, 12, 4.2, 4.2, 30)
    v.box(stone, cx, cy + 1, 42, 72, 40, 7)
    for i in range(11):
        v.box(shade, cx - 30 + i * 6, cy - 19.4, 43.5, 2.4, 1, 3.5, bevel=0)
    v.box(pale, cx, cy + 1, 49, 76, 44, 3)
    f.box(stone, cx, cy + 2, 52, 54, 28, 6)
    # Ceremonial road with lions down to the wall.
    for k in range(5):
        v.box(m((160, 100, 80)) if k % 2 else m((196, 176, 140)), cx, 9 - k * 7, 2.4, 22, 7, .8, bevel=0)
    for side in (-1, 1):
        for y in (8, -6, -20):
            v.box(stone, cx + side * 17, y, 2, 7, 9, 4)
            v.ball(pale, cx + side * 17, y - 2, 9, 3.2)
    red = [(206, 36, 40)]
    a.flag(34, 6, 74, red, w=24, h=15, pole=74)
    white = m((250, 250, 244), .6, 0)
    for k in range(10):
        ang = pi * (.45 + k * .11)
        lift = sin(3 * .85 - a.t * tau) * 1.35
        v.ball(white, 43 + cos(ang) * 3.6, 4.8, 80 + sin(ang) * 3.6 + lift, 1.2)
    v.ball(white, 49, 4.8, 80 + sin(5 * .85 - a.t * tau) * 1.8, 1.7)
    for side in (-1, 1):
        a.lamp(cx + side * 40, cy - 24, 14, 2.2, (255, 160, 50), offset=side + 1)
    a.rubble(cx - 18, 14, 16, pale, 22)
    a.rubble(cx, cy, 28, stone, 14, z=52)
    a.birds(cx, cy, 82, 30, 16)


def cityhall(a):
    v, f, m = a.v, a.f, a.m
    brick, trim = m((164, 76, 48), vary=.28), m((214, 198, 160))
    roof, copper = m((66, 76, 74), .5), m((84, 158, 126), .5, .15, metal=.3)
    gold = m((244, 194, 56), .3, 0, .25, .5)
    v.box(m((150, 144, 128)), -18, -4, 0, 84, 42, 2)
    v.box(brick, -30, 2, 2, 52, 30, 26)
    a.gable(roof, -30, 2, 28, 52, 30, 14)
    a.windows(-30, -13, 12, 48, 9, h=9, rows=1, lit=4)
    for i in range(8):
        v.box(trim, -52 + i * 6.3, -13.4, 2, 3.6, 1.2, 7, bevel=1.4)
        v.box(m((50, 30, 24)), -52 + i * 6.3, -13.8, 2, 2.2, 1.2, 6, bevel=1)
    for i, x in enumerate((-54, -30, -10)):
        v.box(brick, x, -10, 28, 8, 8, 9)
        a.pyramid(copper, x, -10, 37, 9, 9, 10)
    x = 12
    v.box(brick, x, -4, 2, 19, 19, 58)
    a.windows(x, -13.5, 10, 14, 2, h=7, rows=4, gap=12)
    v.box(trim, x, -4, 60, 22, 22, 3)
    f.box(brick, x, -4, 63, 17, 17, 14)
    a.windows(x, -12.5, 65, 14, 4, h=9, ww=2, v=f)
    f.box(copper, x, -4, 77, 20, 20, 3)
    f.cyl(copper, x, -4, 80, 7, 10, segments=8)
    a.dome(copper, x, -4, 90, 8, 1.0, v=f)
    f.rod(gold, (x, -4, 96), (x, -4, 108), 1.0)
    for dx, z in ((-6, 108), (0, 113), (6, 108)):
        f.cyl(gold, x + dx, -4, z, 2.6, 3, r2=3.4, segments=6)
    a.stump(brick, x, -4, 63, 19, 19, 16)
    a.flag(-30, 2, 56, [(36, 90, 170)], w=20, h=13, pole=16, cross=(248, 204, 40))
    for i in range(3):
        a.lamp(x - 6 + i * 6, -16, 6, 1.4, (255, 204, 90), offset=i)
    a.rubble(x + 4, -20, 14, brick, 22)
    a.birds(-14, -4, 84, 34, 16)


def temple(a, x, y, z, w, l, h, mat, columns, broken=()):
    """A peristyle: steps, columns, entablature and a south pediment."""
    a.v.box(mat, x, y, z, w + 8, l + 8, 2.5)
    a.v.box(mat, x, y, z + 2.5, w + 4, l + 4, 2.5)
    for i in range(columns):
        cx = x - w / 2 + 2 + i * (w - 4) / (columns - 1)
        for yy in (y - l / 2 + 2, y + l / 2 - 2):
            front = yy < y
            g = a.f if front and i in broken else a.v
            g.cyl(mat, cx, yy, z + 5, 2.6, h, r2=2.1, segments=10)
            if g is a.f:
                a.r.cyl(mat, cx, yy, z + 5, 2.6, h * .25 + i % 3 * 3, segments=10)
    for i in (1, 2, 3):
        for side in (-1, 1):
            a.v.cyl(mat, x + side * (w / 2 - 2), y - l / 2 + 2 + i * (l - 4) / 4, z + 5, 2.4, h, segments=8)


def acropolis(a):
    v, f, m = a.v, a.f, a.m
    rock, rock2 = m((148, 120, 86), .95, .4), m((170, 146, 108), .95, .35)
    marble, shade = m((232, 218, 180), .6), m((150, 130, 100))
    rng = a.rng
    top = 18
    v.hull(rock, [(x * s, y * s, z) for z, s in ((0, 1), (top, .86))
                  for x, y in ((-48, -30), (-26, -42), (30, -40), (48, -18), (46, 30), (20, 42), (-30, 40), (-49, 14))], 2)
    for i in range(22):
        ang = tau * i / 22
        v.ball(rock if i % 2 else rock2, cos(ang) * 43, sin(ang) * 36, rng.uniform(2, 10), rng.uniform(5, 9),
               scale=(1, .8, 1.2))
    v.box(rock2, 0, 2, top, 78, 58, 2)
    temple(a, 0, 8, top + 2, 60, 32, 26, marble, 8, broken=(5, 6))
    v.box(shade, 0, 10, top + 7, 40, 18, 22)
    z = top + 33
    v.box(marble, -10, 8, z, 40, 34, 5)
    f.box(marble, 20, 8, z, 22, 34, 5)
    for i in range(10):
        v.box(shade, -28 + i * 4.6, -9.4, z + 1, 1.8, 1, 3, bevel=0)
    a.pediment(marble, -2, -9, z + 5, 58, 13, v=f)
    a.r.hull(marble, [(x, y, zz) for y in (-9, -5) for x, zz in
                      ((-31, z + 5), (-8, z + 5), (-16, z + 12), (-11, z + 8))], .2)
    a.gable(m((196, 120, 80)), -8, 10, z + 5, 34, 30, 10, v=f)
    a.flag(38, -20, top + 26, [(40, 100, 190), (244, 244, 240)] * 3, w=17, h=11, pole=26)
    for x, y in ((-38, -18), (-30, -30), (36, 22)):
        a.tree(x, y, 6, (86, 108, 62))
    for i, x in enumerate((-24, 0, 24)):
        a.lamp(x, -30, top + 2, 1.8, (255, 196, 90), offset=i)
    a.rubble(20, -22, 18, marble, 26, z=top + 2)
    a.birds(0, 0, 88, 40, 22)


def hagia(a):
    v, f, m = a.v, a.f, a.m
    wall, pink = m((206, 134, 100), vary=.2), m((222, 164, 128))
    lead, white = m((128, 142, 156), .45, .12, metal=.3), m((236, 230, 212))
    gold = m((244, 196, 60), .3, 0, .3, .5)
    v.box(m((156, 144, 124)), 0, 0, 0, 110, 60, 2)
    v.box(wall, 0, 2, 2, 72, 44, 26)
    a.windows(0, -20, 6, 66, 9, h=6, rows=2, gap=10)
    for side in (-1, 1):
        v.box(pink, side * 24, -18, 2, 9, 10, 34)
        a.gable(lead, side * 24, -18, 36, 10, 11, 5)
        a.dome(lead, side * 26, 2, 28, 15, .75)
        v.cyl(pink, side * 34, -12, 28, 6, 6)
        a.dome(lead, side * 34, -12, 34, 6.4)
    v.box(wall, 0, 2, 28, 44, 34, 10)
    a.windows(0, -15, 30, 40, 8, h=5)
    v.cyl(pink, 0, 4, 38, 24, 12)
    for i in range(9):
        ang = pi * (1.08 + i * .105)
        v.box(m((52, 44, 58)), cos(ang) * 23.8, 4 + sin(ang) * 23.8, 41, 2.6, 2.6, 6, bevel=0)
    a.dome(lead, 0, 4, 50, 24, .72, v=f)
    f.rod(gold, (0, 4, 65), (0, 4, 76), 1.0)
    f.ball(gold, 0, 4, 71, 2.4)
    a.r.cyl(lead, 0, 4, 50, 22, 6, r2=17)
    a.r.cyl(m((40, 30, 28)), 0, 4, 56, 14, 1)
    for x, y, h, broken in ((-50, -20, 82, False), (50, -20, 82, True), (-46, 24, 74, False), (46, 24, 74, False)):
        g = f if broken else v
        v.box(wall, x, y, 2, 9, 9, 14)
        v.cyl(white, x, y, 16, 3.6, 28)
        g.cyl(white, x, y, 44, 3.4, h - 44)
        for z in (h * .62, h - 8):
            (g if z > 44 else v).cyl(pink, x, y, z, 5.4, 3)
        g.cyl(lead, x, y, h, 4.4, 18, r2=.3)
        g.rod(gold, (x, y, h + 17), (x, y, h + 23), .7)
        if broken:
            a.stump(white, x, y, 44, 7, 7, 14)
    for i in range(4):
        a.lamp(-30 + i * 20, -23, 20, 1.4, (255, 208, 100), offset=i)
    a.flag(-24, -22, 48, [(206, 36, 40)], w=13, h=9, pole=12)
    a.rubble(34, -28, 16, white, 18)
    a.rubble(0, -22, 18, lead, 10)
    a.birds(0, 0, 90, 34, 24)


def pisa(a):
    v, f, m = a.v, a.f, a.m
    marble, shade = m((238, 232, 214), .6), m((132, 122, 112))
    roof = m((178, 92, 62))
    x0, y = a.c("pisa", 0, 0)
    y -= 4
    v.cyl(m((110, 130, 70)), x0, y, 0, 15, 1.5)
    z = 1
    for k in range(8):
        h = 14 if k == 0 else 10.5
        lean = x0 - 5 + (z / 90) ** 1 * 13
        r = 10 if k < 7 else 7.5
        g = f if k >= 5 else v
        g.cyl(shade, lean, y, z, r - 2, h)
        for i in range(12):
            ang = tau * (i + .5) / 12
            g.cyl(marble, lean + cos(ang) * (r - 1), y + sin(ang) * (r - 1), z, 1.3, h - 2, segments=6)
        g.cyl(marble, lean, y, z + h - 2.6, r + 1.2, 2.6)
        z += h
    top = x0 - 5 + 13 * 1.02
    a.flag(top, y, z + 10, [(30, 140, 70), (240, 240, 236), (206, 40, 40)], upright=True, w=13, h=8, pole=12, v=f)
    a.stump(marble, x0 + 3, y, 57, 17, 17, 16)
    a.rubble(x0 + 14, y - 10, 10, marble, 20)
    # The cathedral beside it.
    cx = 24
    v.box(m((150, 146, 126)), cx, 0, 0, 48, 40, 1.5)
    v.box(marble, cx, 2, 1.5, 44, 24, 20)
    a.gable(roof, cx, 2, 21, 44, 24, 9)
    for i in range(8):
        v.box(shade, cx - 19 + i * 5.4, -10.4, 3, 3, 1.2, 9, bevel=1.4)
    v.box(shade, cx, -10.6, 15, 42, 1, 1.6, bevel=0)
    v.box(marble, cx, -12, 1.5, 18, 6, 24)
    a.pediment(marble, cx, -15, 25.5, 20, 10)
    for i in range(3):
        v.box(shade, cx - 5 + i * 5, -15.4, 3, 3, 1, 10, bevel=1.4)
        v.box(shade, cx - 5 + i * 5, -15.4, 17, 2.4, 1, 6, bevel=1)
    v.cyl(marble, cx + 6, 4, 24, 9, 9)
    a.dome(m((150, 160, 170), .5), cx + 6, 4, 33, 9.4, 1.0)
    a.lamp(cx, -16, 30, 1.5, (255, 208, 90))
    a.birds(2, 0, 74, 30, 14)


def atomium(a):
    v, f, m = a.v, a.f, a.m
    steel = m((198, 210, 222), .22, .06, metal=.85)
    tube = m((160, 170, 182), .3, .06, metal=.7)
    v.cyl(m((150, 146, 136)), 0, 0, 0, 34, 2.5)
    v.cyl(m((100, 110, 130)), 0, 0, 2, 11, 5)
    base, step, spread = 16, 29, 31
    bottom, top = (0, 0, base), (0, 0, base + 3 * step)
    low = [(spread * cos(t), spread * .8 * sin(t), base + step) for t in (-pi / 2, pi / 6, 5 * pi / 6)]
    high = [(spread * cos(t), spread * .8 * sin(t), base + 2 * step) for t in (pi / 2, -5 * pi / 6, -pi / 6)]
    centre = (0, 0, base + 1.5 * step)
    edges = [(bottom, p, v) for p in low] + [(p, top, v if i else f) for i, p in enumerate(high)]
    edges += [(p, q, v if q != high[2] else f) for p in low for q in high
              if math.dist(p[:2], q[:2]) < spread * 1.2]
    for p, q, g in edges:
        g.rod(tube, p, q, 2.1, segments=8)
    for p in [bottom, top, *low, *high]:
        v.rod(tube, centre, p, 1.5, segments=8)
    for p in low[1:]:
        v.rod(tube, (p[0], p[1], 2), p, 1.7, segments=8)
    for i, p in enumerate([bottom, top, centre, *low, *high]):
        g = f if p in (top, high[2]) else v
        g.ball(steel, *p, 9.5, scale=(1, 1, .82))
        for k in range(3):
            a.lamp(p[0] - 5 + k * 5, p[1] - 9, p[2] + 1, 1.2, (255, 214, 100), offset=i + k, v=g)
        if g is f:
            a.r.ball(steel, p[0] * 1.3 + 8, -30, 7, 8.5, scale=(1, 1, .7))
    for x, stripe in ((-42, 0), (42, 1)):
        a.flag(x, -22, 34, [(34, 32, 34), (248, 208, 40), (206, 40, 40)], upright=True, w=13, h=9, pole=32)
    a.rubble(10, -28, 18, tube, 16, size=4)
    a.birds(0, 0, 122, 34, 18)


def kinderdijk(a):
    v, f, m = a.v, a.f, a.m
    brick, thatch = m((150, 80, 56), vary=.25), m((104, 78, 48), .95, .35)
    white, wood = m((240, 236, 220)), m((88, 60, 38))
    v.cyl(m((102, 118, 62), .95, .3), 0, 0, 0, 17, 3, r2=14)
    v.cyl(brick, 0, 2, 3, 13, 14, r2=11, segments=8)
    v.cyl(thatch, 0, 2, 17, 11, 20, r2=7, segments=8)
    for x, z in ((-4, 6), (4, 6), (0, 24)):
        v.box(white, x, -9.5 if z < 17 else -7.6, z, 4, 1.4, 5.5, bevel=0)
        v.box(wood, x, -10 if z < 17 else -8.1, z + .8, 2.4, 1.4, 4, bevel=0)
    a.gable(thatch, 0, 2, 37, 15, 17, 9, v=f)
    a.stump(thatch, 0, 2, 37, 13, 13, 7)
    hub = (0, -12, 40)
    v.rod(wood, (0, -2, 40), hub, 2.2)
    v.ball(white, 0, -13, 40, 2.4)
    for i in range(4):
        ang = tau * (i / 4 + a.t / 4) + .35
        g = f if i == 1 else v
        dx, dz = cos(ang), sin(ang)
        side = (-dz, dx)
        tip = 27 if g is v else 25
        g.rod(wood, hub, (hub[0] + dx * tip, hub[1], hub[2] + dz * tip), .9)
        for edge in (3.4, 6.6):
            g.rod(white, (dx * 7 + side[0] * edge, hub[1] - .4, hub[2] + dz * 7 + side[1] * edge),
                  (dx * tip + side[0] * edge, hub[1] - .4, hub[2] + dz * tip + side[1] * edge), .75)
        for k in range(6):
            u = 7 + k * (tip - 7) / 5
            g.rod(white, (dx * u, hub[1] - .4, hub[2] + dz * u),
                  (dx * u + side[0] * 7, hub[1] - .4, hub[2] + dz * u + side[1] * 7), .65)
        if g is f:
            a.r.rod(wood, hub, (dx * 9, hub[1], hub[2] + dz * 9), 1.0)
            a.r.box(white, 13, -13, 2, 22, 5, 1.4, rot=(0, 6, 25))
    a.rubble(6, -10, 9, brick, 10, size=3)


def schonbrunn(a):
    v, f, m = a.v, a.f, a.m
    ochre, white = m((236, 188, 84)), m((246, 240, 220))
    roof, stone = m((108, 124, 112), .55), m((168, 160, 142))
    v.box(stone, 0, 36, 0, 122, 46, 2.5)
    v.box(ochre, 0, 42, 2, 112, 22, 26)
    a.gable(roof, 0, 42, 28, 112, 22, 8)
    v.box(white, 0, 30.6, 26, 113, 2, 3)
    a.windows(0, 31, 6, 110, 19, h=6, rows=2, gap=10, lit=6)
    for side in (-1, 1):
        v.box(ochre, side * 48, 32, 2, 22, 26, 30)
        a.gable(roof, side * 48, 32, 32, 22, 26, 8)
        v.box(white, side * 48, 18.6, 30, 23, 2, 3)
        a.windows(side * 48, 19, 6, 20, 3, h=7, rows=2, gap=11)
        for k in range(5):
            v.box(white, side * (7 + k * 4), 17 + k * .5, 2, 4, 8, 14 - k * 2.4, bevel=.2)
    v.box(ochre, 0, 36, 2, 34, 30, 34)
    v.box(white, 0, 20.6, 34, 36, 2, 3.5)
    a.windows(0, 21, 17, 30, 5, h=13, ww=2.6, lit=3)
    for i in range(6):
        v.box(white, -15 + i * 6, 20, 2, 2, 1.6, 32, bevel=0)
    f.box(ochre, 0, 36, 37, 30, 20, 9)
    a.windows(0, 26, 39, 26, 6, h=4, v=f)
    a.pediment(white, 0, 25, 46, 32, 8, v=f)
    for i in range(7):
        f.ball(white, -15 + i * 5, 25, 48, 1.5)
    a.flag(0, 38, 66, [(206, 40, 48), (246, 246, 242), (206, 40, 48)], w=19, h=12, pole=18, v=f)
    # The fountain before the parterre.
    v.cyl(stone, 0, -6, 0, 13, 4.5)
    v.cyl(m((70, 130, 190), .15), 0, -6, 3.5, 10.5, 1.5)
    water = m((200, 232, 252), .2, 0, .5)
    for k in range(5):
        u = (k + a.t) / 5
        v.ball(water, 0, -6, 4 + u * 17, 2.2 - u)
        for side in (-1, 1):
            v.ball(water, side * u * 9, -6, 6 + 40 * u * (1 - u), 1.3)
    for x in (-52, -40, -28, 28, 40, 52):
        a.tree(x, 0, 4.5)
    a.stump(ochre, 0, 36, 37, 28, 18, 12)
    a.rubble(14, 6, 22, white, 24)
    a.birds(-30, 20, 70, 24, 14)


def spire(a, mat, roof, x, y, z, r, h, tip, v=None, segments=10):
    """A round tower with a conical roof and finial."""
    v = v or a.v
    v.cyl(mat, x, y, z, r, h, segments=segments)
    v.cyl(mat, x, y, z + h - 2, r + 1.2, 3, segments=segments)
    v.cyl(roof, x, y, z + h + 1, r + 1.6, tip, r2=.3, segments=segments)
    v.rod(a.m((240, 196, 60), .3, 0, .2, .5), (x, y, z + h + tip), (x, y, z + h + tip + 6), .7, segments=5)
    for k in range(int(h // 14)):
        v.box(a.m((44, 40, 56)), x, y - r - .2, z + 7 + k * 13, 2.2, 1, 5, bevel=.5)


def praguecastle(a):
    v, f, m = a.v, a.f, a.m
    cream, red = m((232, 218, 182)), m((184, 76, 48), vary=.25)
    dark, slate = m((104, 92, 90), vary=.25), m((58, 80, 84), .5)
    v.cyl(m((136, 122, 96), .95, .3), 0, -2, 0, 50, 4, r2=47)
    # Palace wings round the cathedral.
    for x, y, w, l, h in ((0, -28, 90, 16, 18), (-38, 6, 16, 52, 18), (38, 6, 16, 52, 18)):
        v.box(cream, x, y, 3, w, l, h)
        if w > l:
            a.gable(red, x, y, 3 + h, w, l, 10)
            a.windows(x, y - l / 2, 6, w - 6, 15, h=4, rows=2, gap=7, lit=6)
        else:
            v.hull(red, [(x + dx, y + dy, 3 + h + dz) for dy in (-l / 2, l / 2)
                         for dx, dz in ((-w / 2, 0), (w / 2, 0), (0, 10))], .2)
            a.windows(x, y - l / 2, 6, w - 3, 3, h=4, rows=2, gap=7)
    # Saint Vitus.
    v.box(dark, 0, 10, 3, 48, 22, 34)
    a.gable(slate, 0, 10, 37, 48, 22, 16)
    a.windows(0, -1, 16, 44, 7, h=14, ww=2.4, lit=5, dark=(52, 56, 92))
    for i in range(8):
        v.box(dark, -24 + i * 6.9, -3, 3, 2.4, 4, 30)
        a.pyramid(dark, -24 + i * 6.9, -3, 33, 2.8, 4, 8)
    for x in (-24, -12):
        v.box(dark, x, -2, 3, 10, 11, 48)
        a.pyramid(slate, x, -2, 51, 11, 12, 38, v=f)
        a.stump(dark, x, -2, 51, 10, 11, 12)
    v.box(dark, 16, 4, 3, 16, 16, 66)
    a.windows(16, -4, 46, 10, 2, h=14, ww=2.6)
    f.box(m((70, 140, 112), .5), 16, 4, 69, 18, 18, 4)
    a.dome(m((70, 140, 112), .5), 16, 4, 74, 9, .9, v=f)
    a.pyramid(m((70, 140, 112), .5), 16, 4, 80, 9, 9, 24, v=f)
    a.stump(dark, 16, 4, 69, 16, 16, 12)
    for x in (-44, 44):
        spire(a, cream, red, x, -28, 3, 6, 26, 16)
    a.flag(38, 8, 62, [(246, 246, 242), (206, 40, 48)], w=17, h=11, pole=28)
    v.hull(m((36, 74, 160)), [(38, 7, z) for z in (58.5, 69)] + [(45, 7, 64), (38, 8, 64)], .1)
    for i in range(3):
        a.lamp(-24 + i * 22, -38, 8, 1.4, (255, 204, 90), offset=i)
    a.rubble(-20, -38, 18, red, 20)
    a.rubble(18, -12, 14, dark, 12, z=20)
    a.birds(0, 4, 100, 36, 20)


def neuschwanstein(a):
    v, f, m = a.v, a.f, a.m
    white, shade = m((240, 236, 224)), m((206, 200, 188))
    blue, brick = m((54, 82, 150), .45, .1), m((176, 92, 60), vary=.25)
    rock = m((124, 112, 94), .95, .4)
    rng = a.rng
    v.hull(rock, [(x * s, y * s, z) for z, s in ((0, 1), (16, .82))
                  for x, y in ((-46, -28), (-20, -40), (28, -38), (47, -14), (42, 28), (10, 40), (-34, 36), (-48, 8))], 2)
    for i in range(20):
        ang = tau * i / 20
        v.ball(rock, cos(ang) * 40, sin(ang) * 33, rng.uniform(2, 9), rng.uniform(5, 8), scale=(1, .8, 1.3))
        if i % 2:
            v.cyl(m((40, 76, 44), .9, .4), cos(ang) * 46, sin(ang) * 40, 0, 5.5, rng.uniform(12, 20), r2=.2, segments=8)
    base = 15
    # The palace: a tall gabled hall, the gatehouse of red brick and towers of every height.
    v.box(white, -6, 8, base, 48, 22, 36)
    a.gable(blue, -6, 8, base + 36, 48, 22, 17)
    a.windows(-6, -3, base + 7, 44, 9, h=6, rows=3, gap=10, lit=6)
    v.box(shade, 24, -6, base, 22, 22, 24)
    a.gable(blue, 24, -6, base + 24, 22, 22, 9)
    a.windows(24, -17, base + 5, 18, 3, h=6, rows=2, gap=9)
    v.box(brick, 28, -26, base - 6, 20, 14, 24)
    a.gable(blue, 28, -26, base + 18, 20, 14, 8)
    v.box(m((60, 36, 30)), 28, -33.4, base - 6, 7, 1.4, 12, bevel=3)
    for x in (17, 39):
        spire(a, brick, blue, x, -30, base - 8, 4.2, 30, 13)
    v.box(white, -30, -10, base, 14, 16, 22)
    a.gable(blue, -30, -10, base + 22, 14, 16, 8)
    a.windows(-30, -18, base + 5, 12, 3, h=6, lit=4)
    spire(a, white, blue, -38, -20, base - 4, 6, 40, 20)
    spire(a, white, blue, -30, 14, base, 5, 52, 24)
    spire(a, white, blue, 14, 14, base, 6.5, 62, 28, v=f)
    spire(a, white, blue, 4, -8, base, 4, 36, 18)
    spire(a, white, blue, -16, -6, base + 20, 2.8, 24, 14, v=f)
    a.stump(white, 14, 14, base, 13, 13, 52)
    a.flag(-30, 14, base + 92, [(246, 246, 242), (70, 130, 214)] * 3, w=15, h=10, pole=10)
    a.rubble(4, -28, 18, white, 20, z=8)
    a.rubble(12, -20, 14, blue, 10, z=12, size=3.5)
    a.birds(0, 2, 108, 42, 20)


def edinburgh(a):
    v, f, m = a.v, a.f, a.m
    stone, dark = m((158, 132, 104), vary=.3), m((118, 100, 84), vary=.3)
    rock, grass = m((82, 74, 68), .95, .45), m((86, 108, 54), .95, .35)
    slate = m((66, 74, 92), .5)
    rng = a.rng
    v.cyl(grass, 0, 0, 0, 50, 3, r2=46)
    v.hull(rock, [(x * s, y * s, z) for z, s in ((2, 1), (24, .84))
                  for x, y in ((-46, -18), (-28, -36), (20, -38), (45, -20), (44, 24), (16, 40), (-30, 36), (-47, 12))], 2)
    for i in range(26):
        ang = tau * i / 26
        v.ball(rock, cos(ang) * 38, sin(ang) * 30, rng.uniform(4, 16), rng.uniform(5, 9), scale=(.9, .8, 1.5))
    base = 24
    # Curtain wall and the Half Moon Battery.
    v.box(stone, -6, -24, base - 4, 62, 8, 14)
    a.crenels(stone, -6, -24, base + 10, 62, 9)
    v.cyl(stone, 26, -22, 8, 17, 30, segments=18)
    v.cyl(dark, 26, -22, 36, 18.5, 3, segments=18)
    for i in range(7):
        ang = pi * (1.1 + i * .133)
        v.box(stone, 26 + cos(ang) * 16, -22 + sin(ang) * 16, 39, 4, 4, 4)
        v.box(m((40, 34, 32)), 26 + cos(ang) * 17, -22 + sin(ang) * 17, 27, 2.6, 2, 4, bevel=.6)
    v.box(stone, -26, 6, base, 30, 26, 22)
    a.gable(slate, -26, 6, base + 22, 30, 26, 12)
    a.windows(-26, -7, base + 5, 26, 5, h=5, rows=2, gap=8, lit=4)
    v.box(stone, 12, 14, base, 40, 24, 26)
    a.gable(slate, 12, 14, base + 26, 40, 24, 11, v=f)
    v.box(dark, 12, 14, base + 26, 34, 18, 1)
    a.windows(12, 2, base + 8, 36, 6, h=7, rows=1, lit=4)
    for x in (-8, 32):
        v.box(stone, x, 3, base, 7, 7, 34)
        a.pyramid(slate, x, 3, base + 34, 8, 8, 9)
    f.box(stone, -4, -6, base, 17, 17, 40)
    a.crenels(stone, -4, -14, base + 40, 19, 3, v=f)
    a.crenels(stone, -4, 1, base + 40, 19, 3, v=f)
    a.windows(-4, -14.5, base + 24, 12, 2, h=7, v=f)
    a.stump(stone, -4, -6, base, 17, 17, 34)
    a.flag(-4, -6, base + 58, [(40, 90, 180)], w=19, h=12, pole=18, v=f)
    white = m((246, 246, 242), .6, 0)
    for k in range(7):
        u = k / 6
        lift = sin(u * 7 * .85 - a.t * tau) * min(u * 8, 4) * .45
        for z in (u, 1 - u):
            f.ball(white, -4 + 2 + u * 16, -7.4, base + 58 - 1.2 + z * 12 + lift - .5, 1.0)
    for x in (-40, 40):
        u = a.t * 2 % 1 if x < 0 else (a.t * 2 + .5) % 1
        v.cyl(m((60, 54, 50)), x, -30, 14, 3, 4)
        v.cyl(m((252, 150, 36), glow=2.4), x, -30, 18, 3, 5 + u * 6, r2=.3)
    a.rubble(8, -36, 22, stone, 26, z=3)
    a.birds(0, 0, 98, 40, 20, rgb=(214, 214, 210))


# ---------------------------------------------------------------- the world map

def hip(a, mat, rib, x, y, z, w, l, h, ridge, v=None):
    """A sweeping Chinese hipped roof: deep eaves, tile ribs, a ridge with ornaments and upturned corners."""
    v = v or a.v
    v.hull(mat, [(x + sx * w / 2, y + sy * l / 2, z + dz) for sx in (-1, 1) for sy in (-1, 1) for dz in (0, 1.6)]
           + [(x + sx * w * .34, y + sy * l * .24, z + h * .42) for sx in (-1, 1) for sy in (-1, 1)]
           + [(x + sx * ridge / 2, y, z + h) for sx in (-1, 1)], .2)
    n = int(w // 5)
    for i in range(n + 1):
        u = i / n * 2 - 1
        v.rod(rib, (x + u * w / 2, y - l / 2, z + 2), (x + u * ridge / 2, y - .6, z + h * .97), .55, segments=5)
    v.rod(rib, (x - ridge / 2 - 1, y, z + h + .6), (x + ridge / 2 + 1, y, z + h + .6), 1.3, segments=6)
    for sx in (-1, 1):
        v.box(rib, x + sx * (ridge / 2 + .6), y, z + h, 2, 2.4, 4.4, bevel=.4)
        for sy in (-1, 1):
            v.rod(rib, (x + sx * w * .47, y + sy * l * .46, z + 1.6), (x + sx * (w / 2 + 2), y + sy * (l / 2 + 1), z + 5), 1.0,
                  r2=.5, segments=6)


def liberty(a):
    v, f, m = a.v, a.f, a.m
    granite, pale, lawn = m((168, 154, 130), vary=.22), m((204, 188, 156)), m((92, 122, 60), .95, .3)
    copper, deep, light = m((104, 178, 148), .6, .12), m((66, 132, 112), .6, .12), m((142, 208, 176), .6, .1)
    gold = m((255, 206, 72), .3, 0, .9)
    v.box(m((132, 126, 112), vary=.2), 0, 0, 0, 94, 94, 1.6)
    # The eleven-pointed star fort.
    for mat, scale, z, h in ((granite, 1, 1.4, 9), (lawn, .88, 10.4, 1)):
        star = [(sin(tau * k / 22) * r * scale, cos(tau * k / 22) * r * scale - 1)
                for k in range(22) for r in (46 if k % 2 else 34,)]
        v.plate(mat, star, z, h)
    v.box(m((52, 40, 30)), 0, -36.4, 1.6, 9, 2, 7, bevel=1)
    # Pedestal.
    v.box(granite, 0, 0, 11, 36, 36, 6)
    v.box(pale, 0, 0, 17, 28, 28, 36, taper=(.84, .84))
    a.windows(0, -13.6, 22, 18, 3, h=9, ww=2.8)
    v.box(granite, 0, 0, 40, 27, 27, 3)
    a.windows(0, -13, 44, 16, 4, h=6, ww=1.8, lit=3)
    v.box(pale, 0, 0, 53, 28, 28, 4)
    a.crenels(granite, 0, -13, 57, 28, 6)
    # The statue: robe with falling folds, tablet, crown of rays and the raised torch.
    v.cyl(copper, 0, 0, 57, 10.4, 34, r2=8, segments=16)
    for k in range(9):
        ang = pi * (1.02 + k * .12)
        v.rod(deep if k % 2 else light, (cos(ang) * 10.4, sin(ang) * 10.4, 57), (cos(ang) * 7.6, sin(ang) * 7.6, 90), 1.1,
              r2=.8, segments=6)
    v.rod(light, (-8.6, -7, 80), (7, -9, 92), 1.7, segments=6)
    f.cyl(copper, 0, 0, 90, 8.2, 18, r2=6, segments=16)
    f.rod(light, (-6.4, -5, 107), (6.6, -7.6, 92), 2.0, segments=6)
    f.rod(deep, (-4, -7, 95), (3, -7.6, 104), 1.0, segments=6)
    f.cyl(copper, 0, 0, 107, 2.8, 5)
    f.ball(copper, 0, -.6, 115, 4.8, scale=(.92, 1, 1.18))
    f.ball(deep, 0, 1.8, 115, 5.2, scale=(1, 1, 1.1))
    for x in (-1.7, 1.7):
        f.box(deep, x, -5.2, 115.4, 1.4, .8, 1.2, bevel=0)
    f.cyl(light, 0, -.4, 119, 5.4, 2.4, segments=16)
    for k in range(7):
        ang = pi * (k + .5) / 7
        f.rod(light, (cos(ang) * 4.6, -2, 119.6 + sin(ang) * 2), (cos(ang) * 12.4, -3, 119.6 + sin(ang) * 11), 1.05, r2=.25,
              segments=5)
    # Tablet arm and torch arm (the statue's own left and right).
    f.rod(copper, (6.4, -1, 105), (10.4, -4, 94), 2.8, r2=2.4)
    f.box(light, 11, -5.4, 91, 5.6, 2.2, 13, rot=(8, 14, 0))
    f.rod(copper, (-6, -1, 105), (-12, -1, 120), 3.2, r2=2.4)
    f.rod(copper, (-12, -1, 120), (-13, -1, 138), 2.4, r2=1.8)
    f.cyl(light, -13, -1, 138, 1.6, 4, r2=4)
    f.cyl(deep, -13, -1, 142, 4.4, 1.6)
    glow = (0, 1.2, .4, 1.6, .2, 1.0, .6, 1.4)[int(a.t * 8)]
    f.cyl(gold, -13, -1, 143.4, 2.6, 7 + glow, r2=.4)
    f.ball(m((255, 240, 170), glow=2.2), -13, -1, 145.4, 1.7 + glow * .3)
    a.lamp(0, -14.8, 40, 1.5, (255, 220, 120))
    for k, x in enumerate((-30, 30)):
        a.lamp(x, -22, 13, 1.5, (255, 220, 120), offset=k * 2)
    red, white, blue = (190, 40, 44), (244, 242, 236), (36, 52, 116)
    a.flag(30, 8, 38, [red, white] * 3, w=19, h=12, pole=26, pattern=lambda i, j: blue if i < 3 and j < 3 else None)
    a.stump(copper, 0, 0, 88, 14, 14, 16)
    a.r.ball(copper, 24, -26, 14, 5, scale=(1, 1, .9))
    for k in range(5):
        a.r.rod(light, (24, -26, 15), (18 + k * 3, -29 - k % 2 * 2, 25 - abs(k - 2) * 2), .9, r2=.3, segments=5)
    a.r.rod(copper, (-34, -22, 12), (-16, -30, 13), 2.4, r2=1.8)
    a.rubble(4, -26, 20, deep, 22, z=11)
    a.birds(0, 0, 96, 40, 18)


def forbiddencity(a):
    v, f, m = a.v, a.f, a.m
    red, dark = m((168, 48, 38), vary=.18), m((104, 28, 26))
    tile, rib = m((224, 164, 50), .45, .12), m((248, 200, 88), .4, .08)
    marble, step, stone = m((232, 226, 210), vary=.1), m((198, 190, 172)), m((156, 144, 122), vary=.25)
    green = m((46, 112, 100))
    v.box(stone, 0, 0, 0, 166, 118, 1.6)
    # Three white terraces with railings and the stairs up the middle.
    for k in range(3):
        w, l = 92 - k * 9, 62 - k * 7
        v.box(marble, 0, 20, 1.6 + k * 5, w, l, 5)
        v.box(step, 0, 20 - l / 2 - .4, 2.6 + k * 5, w - 2, .6, 1.6, bevel=0)
        for i in range(int(w // 6)):
            v.box(marble, -w / 2 + 3 + i * 6, 20 - l / 2 + 1, 6.6 + k * 5, 1.6, 1.6, 3, bevel=0)
    for k in range(6):
        v.box(marble if k % 2 else step, 0, -14 + k * 3, 1.6, 15, 3.2, 2.6 + k * 2.5, bevel=0)
    # Hall of Supreme Harmony: red columns, green and blue beams, two tiers of golden roof.
    v.box(dark, 0, 24, 16.6, 62, 30, 19)
    for i in range(11):
        v.cyl(red, -30 + i * 6, 8.6, 16.6, 1.5, 19, segments=8)
    a.windows(0, 9.4, 20, 58, 10, h=11, ww=2.6, lit=3, dark=(120, 60, 30))
    v.box(green, 0, 24, 33, 65, 33, 3)
    hip(a, tile, rib, 0, 24, 36, 78, 44, 13, 58)
    f.box(red, 0, 24, 45, 52, 20, 9)
    f.box(green, 0, 24, 52, 54, 22, 2.4)
    f.box(m((36, 60, 140)), 0, 12.6, 51, 7, 1, 6)
    hip(a, tile, rib, 0, 24, 55, 66, 34, 19, 42, v=f)
    # Side pavilions.
    for side in (-1, 1):
        x = side * 71
        v.box(marble, x, 14, 1.6, 26, 42, 4)
        v.box(red, x, 14, 5.6, 19, 32, 14)
        a.windows(x, -2, 8, 16, 3, h=8, ww=2.6, lit=3, dark=(120, 60, 30))
        hip(a, tile, rib, x, 14, 19.6, 27, 40, 13, 9)
        # Bronze incense burners breathe smoke.
        bx = side * 24
        v.cyl(m((150, 112, 50), .4, metal=.5), bx, -19, 1.6, 3.4, 6, r2=4)
        for k in range(3):
            u = (k + a.t) / 3
            v.ball(m((206, 204, 200), .95, .1), bx + u * 5, -19, 9 + u * 17, 1.4 + u * 1.7)
    # The Gate: red wall with golden coping, open in the middle.
    for side in (-1, 1):
        x = side * 48
        v.box(red, x, -48, 1.6, 70, 13, 17)
        v.box(step, x, -48, 1.6, 71, 14, 3)
        a.gable(tile, x, -48, 18.6, 73, 17, 6)
        for i in range(12):
            v.rod(rib, (x - 34 + i * 6.2, -56.4, 19), (x - 34 + i * 6.2, -48.4, 24.4), .5, segments=5)
        # Watch towers over the inner ends of the wall.
        v.box(red, side * 25, -47, 18, 20, 13, 13)
        a.windows(side * 25, -53.6, 21, 17, 4, h=6, ww=2, dark=(120, 60, 30))
        hip(a, tile, rib, side * 25, -47, 31, 29, 22, 11, 14, v=v if side < 0 else f)
        for k in (0, 1):
            sway = sin(tau * a.t + k + side) * .8
            lx = side * (40 + k * 22)
            v.rod(m((60, 40, 30)), (lx, -57.4, 17), (lx + sway, -58, 13), .4, segments=5)
            v.ball(m((236, 60, 40), glow=1.0 if (int(a.t * 8) + k) % 4 < 2 else .35), lx + sway, -58, 10.6, 2.5)
    crimson, star = (206, 32, 36), (252, 214, 64)
    a.flag(0, -28, 42, [crimson], w=20, h=13, pole=40,
           pattern=lambda i, j: star if (i, j) in ((1, 1), (1, 2), (2, 1), (2, 2), (4, 0), (4, 3)) else None)
    a.stump(dark, 4, 22, 44, 44, 18, 13)
    a.stump(red, 25, -47, 31, 18, 11, 10)
    a.rubble(-8, -10, 26, tile, 24, z=2)
    a.rubble(28, -58, 14, tile, 12, z=1)
    a.birds(0, 14, 96, 50, 16)


def berlaymont(a):
    v, f, m = a.v, a.f, a.m
    glass, bright = m((84, 124, 160), .2, .2, metal=.2), m((148, 190, 214), .2, .2)
    fins, plaza, dark = m((214, 212, 204)), m((160, 154, 142), vary=.18), m((66, 72, 80))
    v.box(plaza, 0, 0, 0, 118, 94, 1.6)
    # The curved cross: four wings with hollow sides sweep out of a common core.
    def cross(scale):
        points = []
        for q in range(4):
            tips = [(50, 34), (14, 40)][::1] if q % 2 == 0 else [(14, 40), (50, 34)]
            sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]
            (x0, y0), (x1, y1) = tips
            for k in range(7):
                u = k / 6
                pull = 4 * u * (1 - u) * 13
                points.append((sx * (x0 + (x1 - x0) * u - pull) * scale, sy * (y0 + (y1 - y0) * u - pull) * scale + 10))
        return points
    floors = 11
    for k in range(floors):
        g = v if k < 6 else f
        z = 6 + k * 5.4
        g.plate(glass if (k + int(a.t * 4)) % 5 else bright, cross(.985), z, 4, bevel=0)
        g.plate(fins, cross(1.02), z + 4, 1.4, bevel=0)
    v.plate(dark, cross(.86), 1.6, 5, bevel=0)
    # Sun-shade fins down the south wings, and offices whose lights take turns.
    outline = cross(1.03)
    for i in range(14, 28):
        x, y = outline[i]
        for g, z, h in ((v, 6, 32), (f, 38.4, 27)):
            g.box(fins, x, y, z, 1.2, 1.2, h, bevel=0)
    top = 6 + floors * 5.4
    f.plate(dark, cross(.9), top, 1.4, bevel=0)
    f.box(fins, 0, 10, top, 26, 20, 6)
    f.box(dark, 0, 10, top + 6, 20, 14, 3)
    f.rod(m((200, 200, 196)), (6, 10, top + 6), (6, 10, top + 20), .8, segments=6)
    a.lamp(6, 9, top + 21, 1.7, v=f)
    # A ring of twelve golden stars, lit one after another, and the row of flags along the street.
    v.cyl(m((34, 62, 150), .4), 0, -27, 1.6, 15, 1.4, segments=28)
    for k in range(12):
        ang = tau * k / 12
        on = (k - int(a.t * 8)) % 4 == 0
        x, y = sin(ang) * 11, -27 + cos(ang) * 11
        star = [(x + sin(tau * j / 10) * r, y + cos(tau * j / 10) * r) for j in range(10) for r in (1.3 if j % 2 else 3.1,)]
        v.plate(m((255, 214, 60), .4, 0, 1.4 if on else .3), star, 3, 1.2, bevel=0)
    blue, gold = (28, 58, 156), (252, 212, 50)
    ring = {(3, 0), (5, 1), (6, 2), (5, 4), (3, 5), (2, 4), (1, 2), (2, 1)}
    for k, x in enumerate((-55, -37, 21, 39)):
        a.flag(x, -42 + (k % 2) * 2, 30, [blue], w=15, h=10, pole=28, pattern=lambda i, j: gold if (i, j) in ring else None)
    for x in (-50, -32, 32, 50):
        a.tree(x, -30, 4.5)
    # Hit: the upper floors are gone and the burnt-out storey lies open.
    a.r.plate(m((58, 54, 52), .95, .5), cross(.95), 38.4, 1, bevel=0)
    for k in range(16):
        x, y = outline[k * 7 // 4]
        a.r.box(fins if k % 3 else dark, x * .93, (y - 10) * .93 + 10, 38.4, 2.4, 2.4, 3 + k * 5 % 9, taper=(.6, .6), bevel=0)
    for dx in (-22, 0, 24):
        a.stump(dark, dx, 8 + abs(dx) * .3, 38, 18, 14, 15)
    a.rubble(26, -14, 18, fins, 24, z=1)
    a.rubble(-10, 8, 24, glass, 12, z=38, size=4)
    a.birds(0, 8, 104, 40, 18)


def tajmahal(a):
    v, f, m = a.v, a.f, a.m
    marble, shade = m((240, 234, 222), .5, .07), m((204, 198, 196), .55, .08)
    dark, inlay, red = m((78, 76, 96)), m((166, 150, 132)), m((168, 92, 64), vary=.2)
    gold = m((244, 200, 70), .3, 0, .3, .5)
    v.box(red, 0, 22, 0, 118, 98, 4)
    v.box(marble, 0, 24, 4, 104, 84, 7)
    v.box(shade, 0, -18.4, 6, 102, .8, 2, bevel=0)
    base = 11

    def arch(x, y, z, w, h, g=v):
        """A pointed niche in a south face."""
        g.box(inlay, x, y, z, w + 2.6, 1.4, h + 5, bevel=0)
        g.hull(dark, [(x + dx, y - dy, z + dz) for dy in (.9, 1.5) for dx, dz in (
            (-w / 2, 0), (w / 2, 0), (-w / 2, h * .6), (w / 2, h * .6), (-w * .3, h * .86), (w * .3, h * .86), (0, h + 2))], .1)

    # The mausoleum with its cut corners, great portal and two rows of niches.
    v.wedge(marble, [(-31, 2), (-31, 46), (-23, 54), (23, 54), (31, 46), (31, 2), (23, -6), (-23, -6)], base,
            [(-31, 2), (-31, 46), (-23, 54), (23, 54), (31, 46), (31, 2), (23, -6), (-23, -6)], base + 36)
    v.box(marble, 0, -5, base, 26, 5, 43)
    for side in (-1, 1):
        v.box(shade, side * 13, -7.4, base, 1.8, 1.8, 46)
        a.pyramid(marble, side * 13, -7.4, base + 46, 2.6, 2.6, 5)
        for z in (base + 2, base + 19):
            arch(side * 19, -6.6, z, 6, 10)
        v.box(shade, side * 27.4, -2, base, 9, 1, 36, rot=(0, 0, side * 45), bevel=0)
        for z in (base + 2, base + 19):
            v.box(dark, side * 27.6, -2.8, z, 5, 1.2, 11, rot=(0, 0, side * 45), bevel=1)
    arch(0, -8, base + 1, 15, 28)
    # The onion dome on its drum, and four kiosks.
    f.cyl(marble, 0, 24, base + 36, 16, 11, segments=24)
    f.cyl(inlay, 0, 24, base + 45, 16.6, 1.8, segments=24)
    profile = [(0, 16), (6, 19), (13, 20), (20, 18.4), (27, 14), (33, 8), (38, 3.4), (42, 1.2)]
    for (z0, r0), (z1, r1) in zip(profile, profile[1:]):
        f.cyl(marble, 0, 24, base + 47 + z0, r0, z1 - z0, r2=r1, segments=24)
    f.cyl(gold, 0, 24, base + 87, 2.6, 2.6, r2=1)
    f.rod(gold, (0, 24, base + 89), (0, 24, base + 101), .9, segments=6)
    f.ball(gold, 0, 24, base + 95, 1.9)
    glint = int(a.t * 8)
    f.ball(m((255, 255, 244), glow=1.6 if glint < 2 else .2), 0, 23, base + 102, 2 if glint < 2 else 1)
    for i, (x, y) in enumerate(((-21, 4), (21, 4), (-21, 44), (21, 44))):
        g = f if i == 1 else v
        for dx in (-4, 4):
            for dy in (-4, 4):
                g.rod(marble, (x + dx, y + dy, base + 36), (x + dx, y + dy, base + 45), 1.0, segments=6)
        g.box(shade, x, y, base + 45, 12, 12, 1.6)
        a.dome(marble, x, y, base + 47, 6, 1.05, v=g)
        g.rod(gold, (x, y, base + 52), (x, y, base + 58), .7, segments=5)
    # Minarets at the corners of the plinth.
    for i, (x, y) in enumerate(((-47, -12), (47, -12), (-47, 60), (47, 60))):
        g = f if i == 0 else v
        v.cyl(marble, x, y, base, 4.4, 24, r2=4)
        g.cyl(marble, x, y, base + 24, 4, 40, r2=3.1)
        for z in (22, 42, 62):
            (v if z == 22 else g).cyl(shade, x, y, base + z, 5.6, 2.2)
        for dx in (-2.4, 2.4):
            g.rod(marble, (x + dx, y - 1, base + 64), (x + dx, y - 1, base + 71), .9, segments=5)
        a.dome(marble, x, y, base + 72, 4.6, 1.1, v=g)
        g.rod(gold, (x, y, base + 76), (x, y, base + 82), .6, segments=5)
    # The long pool, with the light moving along it, and cypresses.
    v.box(shade, 0, -48, 0, 24, 46, 2.4)
    v.box(m((62, 118, 158), .12), 0, -48, 1.4, 17, 42, 1.4)
    for k in range(6):
        u = (k / 6 + a.t / 6) % 1
        v.box(m((214, 236, 246), .2, 0, .7), -4 + (k * 5) % 9, -68 + u * 40, 2.9, 6, 1.1, .3, bevel=0)
    for side in (-1, 1):
        v.box(m((92, 128, 58), .95, .3), side * 32, -48, 0, 38, 46, 1.4)
        for k in range(4):
            v.cyl(m((38, 84, 44), .9, .3), side * 17, -65 + k * 11, 1, 3.6, 15, r2=.3, segments=8)
        for y in (-62, -42):
            a.tree(side * 40, y, 5)
    a.flag(-36, -31, 34, [(240, 142, 48), (244, 244, 238), (40, 132, 66)], w=18, h=12, pole=32,
           pattern=lambda i, j: (40, 56, 140) if (i, j) in ((3, 2), (4, 3)) else None)
    a.stump(shade, 0, 24, base + 36, 32, 32, 16)
    a.stump(shade, -47, -12, base + 24, 7, 7, 14)
    a.r.rod(marble, (-40, -24, 6), (-8, -36, 5), 3.6, r2=3)
    a.rubble(12, -16, 20, marble, 24, z=8)
    a.birds(4, 20, 116, 44, 18)


def tokyotower(a):
    v, f, m = a.v, a.f, a.m
    orange, white = m((230, 78, 32), .5, .08), m((240, 236, 226), .5, .06)
    paving, blue, glass = m((150, 144, 134), vary=.2), m((74, 104, 132), .3), m((52, 74, 100), .15)
    v.box(paving, 0, 0, 0, 94, 94, 1.6)
    # Four splayed legs in bands of orange and white, laced together, narrowing to the mast.
    levels = [(2, 36, 28), (20, 27, 21), (38, 19.6, 15), (58, 13.6, 10), (78, 10.4, 7.6), (96, 8, 5.8), (114, 6, 4.4),
              (132, 4.4, 3.2), (150, 2.6, 2), (166, 1.5, 1.2)]
    for k, ((z0, x0, y0), (z1, x1, y1)) in enumerate(zip(levels, levels[1:])):
        g, mat = (f if z0 >= 78 else v), (white if k % 2 else orange)
        width = 2.9 if z0 < 40 else 2.0 if z0 < 110 else 1.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.rod(mat, (sx * x0, sy * y0, z0), (sx * x1, sy * y1, z1), width, r2=width * .85, segments=6)
        for sy in (-1, 1):
            g.rod(mat, (-x0, sy * y0, z0), (x1, sy * y1, z1), .95, segments=5)
            g.rod(mat, (x0, sy * y0, z0), (-x1, sy * y1, z1), .95, segments=5)
            g.rod(mat, (-x1, sy * y1, z1), (x1, sy * y1, z1), 1.2, segments=5)
        for sx in (-1, 1):
            g.rod(mat, (sx * x1, -y1, z1), (sx * x1, y1, z1), 1.2, segments=5)
    # Visitor building between the feet.
    v.box(white, 0, 0, 1.6, 40, 30, 18)
    v.box(blue, 0, 0, 19.6, 42, 32, 2)
    a.windows(0, -15, 4, 37, 9, h=4, ww=2.6, rows=2, gap=7.5, lit=3)
    v.box(orange, 0, -16, 9.6, 16, 1.2, 2, bevel=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            v.box(paving, sx * 36, sy * 28, 1.6, 9, 9, 3.4)
    # Main observatory: two glazed storeys. Higher up a small round deck.
    v.box(white, 0, 0, 66, 34, 27, 3)
    v.box(glass, 0, 0, 69, 31, 24, 4.5)
    v.box(white, 0, 0, 73.5, 34, 27, 2.4)
    f.box(glass, 0, 0, 76, 30, 23, 4.5)
    f.box(white, 0, 0, 80.5, 32, 25, 3)
    for k in range(6):
        on = (k + int(a.t * 8) // 2) % 3 == 0
        for g, z in ((v, 70), (f, 77)):
            g.box(m((255, 216, 120), glow=1.8) if on else blue, -12.5 + k * 5, -12.2, z, 3.2, 1, 2.8, bevel=0)
    f.cyl(white, 0, 0, 126, 8, 2.4)
    f.cyl(glass, 0, 0, 128.4, 7, 4)
    f.cyl(white, 0, 0, 132.4, 8, 2.4)
    f.rod(white, (0, 0, 164), (0, 0, 178), 1.4, segments=6)
    f.rod(orange, (0, 0, 178), (0, 0, 192), 1.1, segments=6)
    a.lamp(0, -2, 193, 2.4, v=f)
    for i, (x, y, z) in enumerate(((-34, -28, 22), (34, -28, 22), (-15, -13, 56), (15, -13, 56))):
        a.lamp(x * .9, y * .9, z, 1.5, (255, 220, 120), offset=i)
    for i, (x, z) in enumerate(((-9, 98), (7, 114))):
        a.lamp(x, -6, z, 1.5, (255, 90, 60), offset=i * 2, v=f)
    # Cherry trees in blossom.
    for x, y in ((-41, 6), (41, 6), (-22, -40), (22, -40), (-41, -10)):
        a.tree(x, y, 5, rgb=(232, 156, 178))
    a.flag(4, -36, 34, [(246, 244, 240)], w=18, h=12, pole=32,
           pattern=lambda i, j: (206, 34, 48) if 2 <= i <= 5 and 1 <= j <= 4 and (i, j) not in ((2, 1), (2, 4), (5, 1), (5, 4)) else None)
    a.stump(orange, 0, 0, 76, 24, 18, 17)
    a.r.rod(orange, (20, -24, 4), (44, -44, 7), 2.6, segments=6)
    a.r.rod(white, (12, -28, 3), (36, -46, 4), 1.9, segments=6)
    a.rubble(20, -30, 18, orange, 22, size=4)
    a.birds(0, 0, 122, 38, 18)


def redeemer(a):
    v, f, m = a.v, a.f, a.m
    rock, shade = m((124, 112, 98), .95, .4), m((92, 84, 76), .95, .4)
    jungle, leaf = m((44, 96, 46), .95, .4), m((74, 126, 52), .95, .4)
    stone, fold, pale = m((226, 220, 204), .6, .07), m((186, 180, 166), .6, .08), m((244, 240, 228), .5, .05)
    rng = a.rng
    # Corcovado: a steep granite hump out of the forest.
    v.cyl(jungle, 0, 0, 0, 68, 4, r2=62)
    ground = ((-62, -30), (-34, -54), (22, -58), (60, -34), (62, 24), (28, 56), (-30, 58), (-64, 22))
    for z0, s0, z1, s1, mat in ((2, 1.0, 22, .74, jungle), (20, .74, 44, .46, rock), (42, .46, 54, .3, shade)):
        v.hull(mat, [(x * s, y * s, z) for z, s in ((z0, s0), (z1, s1)) for x, y in ground], 2)
    for i in range(46):
        ang, r = tau * i / 46 + rng.uniform(-.1, .1), rng.uniform(.68, 1)
        v.ball(leaf if i % 3 else jungle, cos(ang) * 60 * r, sin(ang) * 53 * r, 4 + (1 - r) * 58, rng.uniform(5, 8),
               scale=(1, .9, .9))
    for i in range(15):
        ang = tau * i / 15
        v.ball(rock if i % 2 else shade, cos(ang) * 30, sin(ang) * 25, rng.uniform(26, 40), rng.uniform(5, 8), scale=(.9, .8, 1.5))
    # The winding stairs and the terrace.
    for k in range(9):
        v.box(fold if k % 2 else pale, 9 - abs(k - 4) * 3.4, -39 + k * 1.9, 27 + k * 3.4, 9, 3.4, 3, bevel=.2)
    v.cyl(stone, 0, 0, 53, 21, 3.4, segments=24)
    for k in range(14):
        ang = pi * (1.02 + k / 13.5)
        v.box(fold, cos(ang) * 20, sin(ang) * 20, 56, 1.4, 1.4, 3, bevel=0)
    v.box(fold, 0, 0, 56, 17, 17, 10, taper=(.86, .86))
    v.box(m((60, 52, 48)), 0, -8.4, 56.4, 5, 1, 7, bevel=.6)
    # The figure with open arms; the light on it slowly changes.
    v.cyl(stone, 0, 0, 66, 7.8, 30, r2=6.4, segments=14)
    for k in range(7):
        x = -5.6 + k * 1.87
        v.rod(fold if k % 2 else pale, (x * 1.15, -7.4 + abs(x) * .42, 66), (x, -6 + abs(x) * .42, 95), .85, segments=5)
    f.cyl(stone, 0, 0, 95, 6.8, 18, r2=5.4, segments=14)
    f.rod(fold, (-4, -5.6, 97), (3, -5.8, 109), .9, segments=5)
    for side in (-1, 1):
        g = f
        g.rod(stone, (side * 3, 0, 109), (side * 27, -1, 108), 3.7, r2=2.7)
        # Sleeves hanging from the arms.
        g.hull(stone, [(side * x, y, z) for x, z in ((4, 111), (4, 97), (21, 110), (20.4, 102.4)) for y in (-2.2, 2)], .3)
        for x, z in ((8, 99.4), (13, 101), (18, 102.4)):
            g.rod(fold, (side * x, -2.6, z), (side * x, -2.8, 108), .7, segments=5)
        g.rod(pale, (side * 27, -1, 108), (side * 32, -1.4, 108), 2.0, r2=1.4)
    f.cyl(stone, 0, 0, 112, 2.8, 4)
    f.ball(pale, 0, -.8, 120, 4.4, scale=(.9, 1, 1.25))
    f.ball(fold, 0, 1.4, 120, 4.8, scale=(1, .95, 1.22))
    f.rod(fold, (0, -4.6, 117.6), (0, -4.4, 115), 1.5, r2=.6, segments=6)
    for k, x in enumerate((-15, 15)):
        a.lamp(x, -15, 58, 1.7, (255, 236, 170), offset=k * 2)
    # Clouds drift past below the summit.
    cloud = m((236, 240, 244), .95, .03)
    for k, (z, y) in enumerate(((36, -34), (44, -24))):
        u = (a.t + k * .5) % 1
        x, size = -52 + u * 104, sin(u * pi)
        for dx, r in ((-6, 3.4), (0, 4.8), (6, 3.8), (11, 2.4)):
            v.ball(cloud, x + dx, y, z, .4 + r * size, scale=(1.4, .8, .7))
    green, gold, blue = (30, 142, 66), (250, 214, 40), (32, 54, 134)
    diamond = {(1, 2), (1, 3), (2, 1), (2, 2), (2, 3), (2, 4), (3, 1), (3, 4), (4, 1), (4, 4), (5, 1), (5, 2), (5, 3), (5, 4),
               (6, 2), (6, 3)}
    a.flag(26, -30, 48, [green], w=20, h=13, pole=26, pattern=lambda i, j: gold if (i, j) in diamond else
           blue if i in (3, 4) and j in (2, 3) else None)
    a.stump(stone, 0, 0, 94, 11, 11, 14)
    a.r.rod(stone, (-34, -34, 26), (-14, -40, 25), 3.4, r2=2.4)
    a.r.ball(pale, 16, -40, 26, 4.6)
    a.rubble(0, -26, 18, stone, 22, z=30)
    a.birds(0, 0, 84, 50, 24)


def build(name, builder, px, material, t):
    """Called inside Blender for each frame of the loop."""
    globals()[name](Art(builder, px, material, t, name))
    for group in ("body", "fragile", "rubble"):
        builder.group(group)


# ---------------------------------------------------------------- Blender side

def render(out, names):
    import bpy

    argv = sys.argv
    # scene.py renders what is named after "--" on import: name nothing.
    sys.argv = argv[:argv.index("--") + 1] + [str(out)]
    import scene
    sys.argv = argv
    from kit import Builder, Px, material

    scene.SUPER = SUPER
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        folder = Path(out) / name
        folder.mkdir(parents=True, exist_ok=True)
        builder = Builder()
        spec = dict(frame=PLACES[name]["frame"], shadow=True)
        studio = scene.Studio(spec, folder)
        # A higher sun than for units: the towers' shadows would otherwise reach across the street.
        studio.sun.rotation_euler = scene.Vector((-.4, -.14, .9)).to_track_quat("Z", "Y").to_euler()
        for state, groups in (("idle", ["body", "fragile"]), ("damaged", ["body", "rubble"])):
            for p in range(FRAMES):
                scene.clear_parts(builder)
                build(name, builder, Px, material, p / FRAMES)
                for empty in builder.groups.values():
                    # Undo the camera's foreshortening: a model pixel on the ground is a map pixel.
                    empty.scale = (1, 1 / math.sin(scene.ELEVATION), 1.5)
                studio.shot(builder, f"{state}-{p:02d}", groups, f"{state}-00" if p else None)
        print("rendered", name, flush=True)


# ---------------------------------------------------------------- host side

def assemble(name):
    """Turn the renders into a cropped sheet; returns the sprite's offset from the named actor and its size."""
    from PIL import Image

    import build
    import buildanim

    size = PLACES[name]["frame"]
    idle, hurt = ([build.sprite_frame(WORK / name, f"{state}-{p:02d}", size) for p in range(FRAMES)]
                  for state in ("idle", "damaged"))
    hurt = buildanim.damaged(hurt, name, build.nearest)
    frames = idle + hurt
    assert all(f.getbbox() for f in frames), name
    assert len({f.tobytes() for f in idle}) > 1, f"{name} does not move"
    boxes = [f.getbbox() for f in frames]
    left, top = (min(b[i] for b in boxes) for i in (0, 1))
    right, bottom = (max(b[i] for b in boxes) for i in (2, 3))
    assert left > 0 and top > 0 and right < size and bottom < size, f"{name} leaves its {size}px frame"
    right += (right - left) % 2
    bottom += (bottom - top) % 2
    frames = [f.crop((left, top, right, bottom)) for f in frames]

    columns = 8
    w, h = right - left, bottom - top
    sheet = Image.new("P", (w * columns, h * (len(frames) // columns)), 0)
    sheet.putpalette([v for i in range(256) for v in (i, i, i)])
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i % columns * w, i // columns * h))
    info = build.PngInfo()
    info.add_text("FrameSize", f"{w},{h}")
    info.add_text("FrameAmount", str(len(frames)))
    sheet.save(build.BITS / f"ezlm_{name}.png", pnginfo=info, transparency=0, optimize=True)

    # The actor the sprite hangs on is one part of the composition: move from its centre to the composition's.
    place = PLACES[name]
    (W, H), (dx, dy, dw, dh) = place["cells"], place["anchor"]
    offset = (round((left + right - size) / 2 - (dx + dw / 2) * 24 + W * 12),
              round((top + bottom - size) / 2 - (dy + dh / 2) * 24 + H * 12))
    return offset, (w, h)


def write_sequences(offsets):
    from sequences import SEQUENCES, update

    for path, chosen in (("landmarks.yaml", [n for n in offsets if n not in WORLD]),
                         ("world.yaml", [n for n in offsets if n in WORLD])):
        if chosen:
            update(SEQUENCES / path, {f"ezlm_{name}": sequence(name, *offsets[name]) for name in chosen})


def sequence(name, x, y):
    z = PLACES[name].get("z", 0)
    text = f"ezlm_{name}:\n\tDefaults:\n\t\tFilename: ezlm_{name}.png\n\t\tLength: {FRAMES}\n\t\tTick: 140\n"
    text += f"\t\tOffset: {x},{y},0\n" + (f"\t\tZOffset: {z}\n" if z else "")
    return text + f"\tidle:\n\t\tStart: 0\n\tdamaged-idle:\n\t\tStart: {FRAMES}"


def contact(offsets):
    """Every place on its own cells: idle beside damaged, plus a looping GIF of the lot."""
    from PIL import Image, ImageDraw

    import preview

    preview.OUT.mkdir(parents=True, exist_ok=True)
    pages = []
    for phase in range(FRAMES):
        tiles = []
        for name, (ox, oy) in offsets.items():
            place = PLACES[name]
            (W, H), (dx, dy, dw, dh) = place["cells"], place["anchor"]
            cells = preview.frames(f"ezlm_{name}")
            fw, fh = cells[0].size
            tw, th = 264, 232
            tile = Image.new("RGB", (tw * 2, th), preview.GROUND)
            for side, index in enumerate((phase, FRAMES + phase)):
                draw = ImageDraw.Draw(tile)
                x0, y0 = side * tw + tw // 2 - W * 12, th - 8 - H * 24
                for i in range(W + 1):
                    draw.line((x0 + i * 24, y0, x0 + i * 24, y0 + H * 24), fill=(104, 116, 72))
                for i in range(H + 1):
                    draw.line((x0, y0 + i * 24, x0 + W * 24, y0 + i * 24), fill=(104, 116, 72))
                data = Image.open(ROOT / "mods/ezd/bits" / f"ezlm_{name}.png")
                alpha = data.crop((index % 8 * fw, index // 8 * fh, index % 8 * fw + fw, index // 8 * fh + fh))
                mask = Image.frombytes("L", (fw, fh), bytes(255 if v else 0 for v in alpha.tobytes()))
                left = round(x0 + (dx + dw / 2) * 24 + ox - fw / 2)
                top = round(y0 + (dy + dh / 2) * 24 + oy - fh / 2)
                tile.paste(cells[index], (left, top), mask)
            ImageDraw.Draw(tile).text((4, 3), name, fill=(255, 255, 255))
            tiles.append(tile)
        columns = 2
        tw, th = tiles[0].size
        page = Image.new("RGB", (columns * (tw + 2), (len(tiles) + 1) // columns * (th + 2)), (20, 20, 20))
        for i, tile in enumerate(tiles):
            page.paste(tile, (i % columns * (tw + 2), i // columns * (th + 2)))
        pages.append(page)
    pages[0].save(preview.OUT / "landmarks.png")
    height = pages[0].height
    for i in range(2):
        half = pages[0].crop((0, i * height // 2, pages[0].width, (i + 1) * height // 2))
        half.resize((half.width * 3 // 2, half.height * 3 // 2), Image.NEAREST).save(
            preview.OUT / f"landmarks-{i + 1}.png")
    pages[0].save(preview.OUT / "landmarks.gif", save_all=True, append_images=pages[1:], duration=140, loop=0)
    print(f"contact sheets in {preview.OUT}")


def main():
    arguments = sys.argv[1:]
    names = [a for a in arguments if not a.startswith("--")]
    unknown = [n for n in names if n not in PLACES]
    if unknown:
        sys.exit(f"unknown places: {', '.join(unknown)}")
    if "--assemble" not in arguments:
        import build
        WORK.mkdir(parents=True, exist_ok=True)
        log = WORK / "blender.log"
        with open(log, "w") as out:
            code = subprocess.run([build.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-t",
                                   str(len(os.sched_getaffinity(0))), "-P", __file__, "--", WORK,
                                   *(names or PLACES)], stdout=out, stderr=subprocess.STDOUT).returncode
        if code:
            tail = log.read_text()
            sys.exit(f"Blender failed, see {log}\n" + tail[tail.find("Traceback"):][:3000])
    offsets, total = {}, 0
    for name in PLACES:
        if (WORK / name / "damaged-07.png").exists():
            offsets[name], (w, h) = assemble(name)
            bytes_ = (ROOT / "mods/ezd/bits" / f"ezlm_{name}.png").stat().st_size
            total += bytes_
            print(f"ezlm_{name}: {w}x{h}, {2 * FRAMES} frames, {bytes_ // 1024} KiB, offset {offsets[name]}")
    print(f"{len(offsets)} sheets, {total // 1024} KiB")
    write_sequences(offsets)
    if "--contact" in arguments:
        contact(offsets)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        render(sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2:])
    else:
        main()
