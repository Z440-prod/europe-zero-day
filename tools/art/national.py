#!/usr/bin/env python3
"""National art: the waving flags and the ten national tech centres. Usage: national.py [flags | NAME... ] (default: all)

Writes mods/ezd/bits: ezflags.png (ten countries, eight frames each), eztek<country>.png and its cameo.
models.py imports this file inside Blender for the buildings, so nothing at the top may need Pillow.
The flags are drawn from their geometry; nothing is traced or taken from another mod.
"""
import sys
from math import cos, hypot, pi, sin, tau
from pathlib import Path

COUNTRIES = "england france germany italy spain poland ukraine russia turkey sweden".split()
LABELS = {"england": "British Tech", "france": "French Tech", "germany": "German Tech", "italy": "Italian Tech",
          "spain": "Spanish Tech", "poland": "Polish Tech", "ukraine": "Ukraine Tech", "russia": "Russian Tech",
          "turkey": "Turkish Tech", "sweden": "Swedish Tech"}

# Tech centres --------------------------------------------------------------------------------------------------------
# Footprint 3x2 cells: a pad of 72x47 pixels. Every design keeps the back right corner low, where the flag flies, and
# wears the owner's colour on its roofs. builder.phase drives what moves, as in buildings.py.


def register():
    """Called by models.py, inside Blender or with its modules stubbed."""
    from buildings import blink, block, dish, fan, house, lathe, mast, pad, phase, radar, vents, windows, working

    def site(v, p):
        """The pad, with a kerb in the owner's colour."""
        pad(v, p, 72, 47)
        v.box(p["team"], 0, -22.4, 1.6, 70, 2.2, .7, bevel=0)
        for side in (-1, 1):
            v.box(p["team"], side * 34.6, 0, 1.6, 2, 43, .7, bevel=0)

    def roofing(p):
        """Two shades of the owner's colour, darker than the trim, so that roofs show their form and their seams."""
        from kit import material
        return (material("roof-team", (134, 127, 112), .7, team=True), material("seam-team", (74, 70, 62), .8, team=True))

    def gable(v, mat, x, y, z, w, l, h, over=1.2, along="x"):
        """A pitched roof with its ridge along x or y; one in the owner's colour gets standing seams."""
        a, b = w / 2 + over, l / 2 + over
        ridge = [(x - a, y, z + h), (x + a, y, z + h)] if along == "x" else [(x, y - b, z + h), (x, y + b, z + h)]
        corners = [(x + i * a, y + j * b, z) for i in (-1, 1) for j in (-1, 1)]
        if isinstance(mat, dict):
            roof, seam = roofing(mat)
            v.hull(roof, corners + ridge, .2)
            length = a if along == "x" else b
            for i in range(1, int(length // 2.2)):
                at = -length + i * 2 * length / int(length // 2.2)
                for side in (-1, 1):
                    low, top = ((x + at, y + side * b, z + .2), (x + at, y, z + h)) if along == "x" else \
                               ((x + side * a, y + at, z + .2), (x, y + at, z + h))
                    v.rod(seam, low, top, .42, segments=6)
            v.rod(mat["grey"], ridge[0], ridge[1], .7, segments=6)
        else:
            v.hull(mat, corners + ridge, .2)

    def deck(v, p, x, y, z, w, l, step=5):
        """A flat roof in the owner's colour: panels, a parapet and skylights."""
        roof, seam = roofing(p)
        v.box(roof, x, y, z, w, l, .9)
        for i in range(1, int(w // step)):
            v.box(seam, x - w / 2 + i * w / int(w // step), y, z + .8, .7, l - 1, .3, bevel=0)
        for side in (-1, 1):
            v.box(p["grey"], x, y + side * l / 2, z, w + .8, 1, 1.7, bevel=0)
            v.box(p["grey"], x + side * w / 2, y, z, 1, l, 1.7, bevel=0)

    def hip(v, mat, x, y, z, w, l, h, top=.45, over=.8):
        v.wedge(mat, [(x + i * (w / 2 + over), y + j * (l / 2 + over)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z,
                [(x + i * w / 2 * top, y + j * l / 2 * top) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z + h)

    def clock(v, p, x, y, z, r):
        """A clock face on the south side; the hand goes round once a loop."""
        v.rod(p["white"], (x, y, z), (x, y - .8, z), r)
        a = tau * phase(v)
        v.rod(p["dark"], (x, y - 1.2, z), (x + sin(a) * r * .85, y - 1.2, z + cos(a) * r * .85), .5, segments=6)

    @house("eztekengland", frame=80)
    def england(v, t, p, m):
        # A stone hall with a clock tower, and two white radomes on the lawn.
        site(v, p)
        stone = m("uk-stone", (178, 152, 104), .8, vary=.18)
        lawn = m("uk-lawn", (62, 98, 48), 1, vary=.3)
        v.box(lawn, 17, -4, 1.6, 30, 32, .5, bevel=0)
        v.box(stone, -15, 2, 1.6, 34, 24, 13)
        windows(v, p, -15, 2, 1.6, 34, 24, 13, rows=2)
        gable(v, p, -15, 2, 14.6, 34, 24, 8)
        for x in (-20, -6):
            v.box(p["brick"], x, 6, 17, 2.4, 3.4, 8)
        for x in range(5):
            v.cyl(stone, -31 + x * 8, -10.4, 1.6, 1.1, 16, r2=.8)
            v.cyl(p["iron"], -31 + x * 8, -10.4, 17.6, 1, 3, r2=.1)
        v.box(stone, -27, -13, 1.6, 9.5, 9.5, 31)
        clock(v, p, -27, -17.9, 27, 3.6)
        v.box(p["brass"], -27, -13, 32.4, 10.6, 10.6, 1.4)
        v.hull(p["team"], [(-27 + i * 4.8, -13 + j * 4.8, 33.8) for i in (-1, 1) for j in (-1, 1)] + [(-27, -13, 45)], .1)
        blink(v, p, -27, -13, 45.4, .9)
        shell = m("uk-radome", (206, 208, 206), .5, vary=.06)
        for x, y, r in ((13, -9, 8.6), (25, 5, 7)):
            v.cyl(p["concrete"], x, y, 1.6, r * .85, 3)
            v.ball(shell, x, y, 3.4 + r * .8, r)
            v.b.torus(p["team"], r * .99 / 24, .8 / 24, (x / 24, y / 24, (3.4 + r * .8) / 24))
        dish(v, p, 27, -14, 7, 4)

    @house("eztekfrance", frame=80)
    def france(v, t, p, m):
        # A glass pyramid in the court of a palace with zinc roofs, and a white rocket on its stand.
        site(v, p)
        stone = m("fr-stone", (206, 188, 148), .8, vary=.12)
        for x, y, w, l in ((-4, 14, 60, 10), (-29, 0, 10, 34)):
            v.box(stone, x, y, 1.6, w, l, 10)
            windows(v, p, x, y, 1.6, w, l, 10, rows=2, step=4)
            hip(v, roofing(p)[0], x, y, 11.6, w, l, 5, top=.86)
            # Zinc along the top, dormers along the slope.
            v.box(p["grey"], x, y, 16.6, w * .86, l * .8, .6, bevel=0)
            for i in range(int(max(w, l) // 7) - 1):
                off = -max(w, l) / 2 + 7 + i * 7
                dx, dy = (off, -l / 2) if w > l else (w / 2, off)
                v.box(stone, x + dx, y + dy, 12, 2.2, 2.2, 3.4, bevel=0)
        for x, y in ((-29, 14), (-29, -15), (24, 14)):
            v.box(stone, x, y, 1.6, 12, 12, 13)
            hip(v, p["team"], x, y, 14.6, 12, 12, 8, top=.4)
            v.box(p["grey"], x, y, 22.6, 5, 5, .7, bevel=0)
        glass = m("fr-glass", (92, 158, 196), .1, .4)
        c, s = (-4, -7), 14
        base = [(c[0] - s, c[1] - s), (c[0] + s, c[1] - s), (c[0] + s, c[1] + s), (c[0] - s, c[1] + s)]
        v.hull(glass, [(x, y, 1.6) for x, y in base] + [(*c, 20)], 0)
        for x, y in base:
            v.rod(p["white"], (x, y, 1.8), (*c, 20.2), .5, segments=6)
        for k in (.25, .5, .75):
            ring = [(c[0] + (x - c[0]) * (1 - k), c[1] + (y - c[1]) * (1 - k), 1.6 + 18.4 * k) for x, y in base]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                v.rod(p["white"], a, b, .32, segments=6)
        # A light climbs the pyramid.
        if working(v):
            v.ball(p["lamp"], c[0], c[1] - 14 * (1 - phase(v)) - .5, 2 + 18 * phase(v), 1.4)
        v.cyl(p["concrete"], 25, -11, 1.6, 7, 2)
        lathe(v, p["white"], 25, -11, [(3.6, 3.4), (26, 3.4), (34, .3)])
        v.cyl(p["team"], 25, -11, 20, 3.6, 4)
        for side in (-1, 1):
            lathe(v, p["white"], 25 + side * 4.6, -12, [(3.6, 1.7), (15, 1.7), (19, .2)], 14)
        v.box(p["iron"], 31, -8, 3.6, 2.4, 2.4, 27)
        v.box(p["iron"], 29, -9, 25, 5, 1, 1, bevel=0)
        blink(v, p, 31, -8, 31.6, 1)

    @house("eztekgermany", frame=80)
    def germany(v, t, p, m):
        # A grey stone parliament block with corner towers under a great turning glass dome.
        site(v, p)
        stone = m("de-stone", (138, 136, 128), .8, vary=.14)
        v.box(stone, 0, 0, 1.6, 58, 32, 13)
        windows(v, p, 0, 0, 1.6, 58, 32, 13, rows=2)
        deck(v, p, 0, 0, 14.6, 57, 31)
        for x in (-17, 17):
            for y in (-9, 11):
                v.box(p["glass"], x, y, 15.4, 9, 3.6, 1.4)
        for x in (-27, 27):
            for y in (-14, 14):
                v.box(stone, x, y, 1.6, 10, 10, 18 if y < 0 else 15)
                v.box(p["team"], x, y, 19.6 if y < 0 else 16.6, 10.8, 10.8, 1.8)
                v.box(stone, x, y, 21.2 if y < 0 else 18.2, 7, 7, .7, bevel=0)
        for i in range(6):
            v.cyl(p["white"], -8.5 + i * 3.4, -19, 1.6, 1.1, 11)
        gable(v, stone, 0, -17.5, 12.6, 21, 7, 5, along="y")
        v.box(p["concrete"], 0, -20, 1.6, 24, 4, 1.6)
        v.cyl(stone, 0, 2, 16, 13, 2.4, segments=32)
        dome = m("de-dome", (120, 168, 190), .1, .5)
        v.ball(dome, 0, 2, 18.4, 12, scale=(1, 1, 1.05))
        for k in range(10):
            a = tau * k / 10 + phase(v) * tau / 10
            points = [(cos(a) * 12.2 * cos(e), 2 + sin(a) * 12.2 * cos(e), 18.4 + 12.8 * sin(e)) for e in (0, .5, 1.0, 1.5)]
            for one, two in zip(points, points[1:]):
                v.rod(p["white"], one, two, .5, segments=6)
        v.b.torus(p["white"], 10.6 / 24, .5 / 24, (0, 2 / 24, 25 / 24))
        v.cyl(p["white"], 0, 2, 30.6, 2.6, 1.2)
        fan(v, p, -18, 4, 16, 3.6)
        fan(v, p, 18, 4, 16, 3.6, .5)
        for x in (-27, 27):
            blink(v, p, x, -14, 22, .9, offset=x > 0 and 2 or 0)

    @house("eztekitaly", frame=80)
    def italy(v, t, p, m):
        # A round arcade of travertine with a deep-space dish turning inside, beside a slim bell tower.
        site(v, p)
        stone = m("it-stone", (204, 168, 116), .85, vary=.16)
        tile = m("it-tile", (176, 84, 46), .8, vary=.2)
        cx, cy, r = -8, 0, 20
        for level, (z, radius, h) in enumerate(((1.6, r, 7), (8.6, r - .8, 7))):
            v.b.torus(stone, (radius - 1) / 24, 2.6 / 24, (cx / 24, cy / 24, (z + h - 1) / 24))
            for i in range(22):
                a = tau * i / 22
                v.cyl(stone, cx + cos(a) * radius, cy + sin(a) * radius, z, 1.3, h, segments=8)
            v.cyl(p["dark"], cx, cy, z, radius - 2, h - 1, segments=32)
        roof, seam = roofing(p)
        v.cyl(roof, cx, cy, 15.2, r - 2, 1.2, segments=32)
        for i in range(16):
            a = tau * i / 16
            v.rod(seam, (cx + cos(a) * 5, cy + sin(a) * 5, 16.4), (cx + cos(a) * 17.6, cy + sin(a) * 17.6, 16.4), .45, segments=6)
        v.b.torus(p["concrete"], 11 / 24, .9 / 24, (cx / 24, cy / 24, 16.4 / 24))
        v.b.torus(p["team"], (r - 1) / 24, 1.7 / 24, (cx / 24, cy / 24, 17 / 24))
        v.cyl(p["grey"], cx, cy, 16.4, 5, 3)
        dish(v, p, cx, cy, 22, 11)
        v.box(stone, 24, -11, 1.6, 9, 9, 29)
        for z in (8, 15, 22):
            v.box(p["dark"], 24, -15.6, z, 2.6, .6, 4.4, bevel=0)
        v.box(p["team"], 24, -11, 26, 9.8, 9.8, 2.6)
        v.hull(tile, [(24 + i * 5.6, -11 + j * 5.6, 30.6) for i in (-1, 1) for j in (-1, 1)] + [(24, -11, 39)], .1)
        blink(v, p, 24, -11, 39.4, .9)
        v.box(stone, 24, 8, 1.6, 16, 16, 8)
        windows(v, p, 24, 8, 1.6, 16, 16, 8)
        gable(v, tile, 24, 8, 9.6, 16, 16, 5)

    @house("eztekspain", frame=80)
    def spain(v, t, p, m):
        # A white ribbed shell like a half-open eye, and a solar tower glowing over its field of mirrors.
        site(v, p)
        white = m("es-white", (222, 220, 208), .5, vary=.05)
        pool = m("es-pool", (50, 128, 170), .1, .3)
        v.box(pool, -13, -3, 1.6, 42, 36, .6, bevel=0)
        v.b.ball(p["glass"], 11 / 24, (-13 / 24, -2 / 24, 4 / 24), scale=(1.15, .95, 1))
        for i in range(11):
            a = pi * i / 10
            reach = 18 * sin(a) + 4
            x = -13 - 19 * cos(a)
            for side in (-1, 1):
                v.rod(white, (x, -2 + side * reach * .85, 2), (x * .9 - 1.3, -2 + side * reach * .4, 3 + reach * .8), .95, segments=8)
            v.rod(white, (x * .9 - 1.3, -2 - reach * .4, 3 + reach * .8), (x * .9 - 1.3, -2 + reach * .4, 3 + reach * .8), .95, segments=8)
        v.hull(roofing(p)[0], [(-13 - 17 * cos(pi * i / 8), -2 + s * (3 + 5 * sin(pi * i / 8)), 7.2 + 13.4 * sin(pi * i / 8))
                           for i in range(9) for s in (-1, 1)], .1)
        x, y = 23, 4
        lathe(v, p["concrete"], x, y, [(1.6, 3.6), (30, 2.2)], 16)
        v.box(p["team"], x, y, 23, 6.4, 6.4, 3)
        hot = m("es-hot", (255, 226, 130), glow=2.4 if working(v) else 0)
        glow = 1 + .28 * sin(tau * phase(v))
        v.cyl(hot, x, y, 29, 3.4 * glow, 4.5)
        v.cyl(p["iron"], x, y, 33.5, 3, 1.4)
        for row in range(3):
            for i in range(4):
                mx, my = 12 + i * 6.6, -19 + row * 5.6
                tilt = 34 + 9 * sin(tau * (phase(v) + i / 4))
                v.rod(p["iron"], (mx, my, 1.6), (mx, my, 5), .5, segments=6)
                v.box(p["team" if (i + row) % 3 == 0 else "glass"], mx, my, 5, 5.4, 4.2, .7, rot=(tilt, 0, 0), bevel=0)

    @house("eztekpoland", frame=80)
    def poland(v, t, p, m):
        # A stepped stone skyscraper with a needle spire between two wings of red brick.
        site(v, p)
        stone = m("pl-stone", (186, 170, 136), .8, vary=.12)
        brick = m("pl-brick", (150, 62, 42), .85, vary=.22, scale=12)
        for side in (-1, 1):
            v.box(brick, side * 23, 0, 1.6, 20, 34, 9)
            windows(v, p, side * 23, 0, 1.6, 20, 34, 9)
            gable(v, p, side * 23, 0, 10.6, 20, 34, 7, along="y")
            for y in (-6, 8):
                v.box(p["glass"], side * 23 - side * 5.5, y, 13.6, 4.4, 4, 1.8, rot=(0, side * 32, 0))
            v.box(brick, side * 23, -17, 1.6, 12, 3, 13)
            v.hull(brick, [(side * 23 + i * 6, -17 + j * 1.5, 14.6) for i in (-1, 1) for j in (-1, 1)]
                   + [(side * 23, -18, 20), (side * 23, -16, 20)], .1)
        for w, z, h in ((26, 1.6, 15), (18, 16.6, 11), (11, 27.6, 8)):
            v.box(stone, 0, -2, z, w, w * .9, h)
            windows(v, p, 0, -2, z, w, w * .9, h, rows=max(1, int(h // 5)))
            v.box(p["team"], 0, -2, z + h - .6, w + 1, w * .9 + 1, 1.5)
            v.box(stone, 0, -2, z + h + .8, w - 2, w * .9 - 2, .5, bevel=0)
            for i in (-1, 1):
                for j in (-1, 1):
                    v.cyl(stone, i * w / 2, -2 + j * w * .45, z + h, 1, 3.4, r2=.2)
        clock(v, p, 0, -7.4, 32, 2.6)
        v.cyl(p["steel"], 0, -2, 36.6, 2.4, 11, r2=.4)
        blink(v, p, 0, -2, 48, 1)
        radar(v, p, 23, 12, 22, 11)

    @house("eztekukraine", frame=80)
    def ukraine(v, t, p, m):
        # A great arched aircraft hangar with a drone rising from its yard, and a white tower with a gold dome.
        site(v, p)
        white = m("ua-white", (216, 216, 206), .6, vary=.06)
        gold = m("ua-gold", (236, 178, 40), .25, .7)
        blue = m("ua-blue", (36, 96, 170), .5, vary=.08)
        for i in range(9):
            y = 19 - i * 4
            v.b.torus(roofing(p)[0] if i % 2 else p["grey"], 16 / 24, 2.1 / 24, (-15 / 24, y / 24, 3 / 24), rot=(90, 0, 0), arc=180)
        v.hull(p["iron"], [(-15 + cos(pi * k / 10) * 16, y, 3 + sin(pi * k / 10) * 16) for k in range(11) for y in (-14, 20)], .1)
        v.hull(p["dark"], [(-15 + cos(pi * k / 10) * 12, y, 2 + sin(pi * k / 10) * 13) for k in range(11) for y in (-15, -14)], 0)
        v.box(blue, -25, -15.6, 1.6, 7, 1, 9)
        v.box(blue, -5, -15.6, 1.6, 7, 1, 9)
        v.box(white, 21, 8, 1.6, 22, 20, 10)
        windows(v, p, 21, 8, 1.6, 22, 20, 10, rows=2, step=4)
        deck(v, p, 21, 8, 11.6, 23, 21)
        v.cyl(white, 14, 3, 12, 5.2, 11)
        v.cyl(p["team"], 14, 3, 19, 5.5, 2)
        v.ball(gold, 14, 3, 26, 6, scale=(1, 1, .95))
        v.cyl(gold, 14, 3, 31, 1.8, 6, r2=.1)
        vents(v, p, 23, 10, 13.2, 2)
        v.cyl(p["concrete"], 21, -12, 1.6, 8, .8, segments=28)
        v.b.torus(p["amber"], 6.4 / 24, .5 / 24, (21 / 24, -12 / 24, 2.6 / 24))
        # The drone goes up and settles again.
        z = 5 + 9 * (.5 - .5 * cos(tau * phase(v))) if working(v) else 4
        v.box(p["dark"], 21, -12, z, 4, 5, 2)
        for i in (-1, 1):
            for j in (-1, 1):
                v.rod(p["dark"], (21, -12, z + 1), (21 + i * 4.6, -12 + j * 4.6, z + 1.6), .6, segments=6)
                v.cyl(p["white"], 21 + i * 4.6, -12 + j * 4.6, z + 2, 2.4, .4)

    @house("eztekrussia", frame=80)
    def russia(v, t, p, m):
        # A blunt concrete pyramid with round radar faces, inside a red wall with pointed corner towers.
        site(v, p)
        wall = m("ru-wall", (142, 40, 32), .85, vary=.2, scale=12)
        slab = m("ru-slab", (156, 156, 148), .8, vary=.14)
        green = m("ru-green", (30, 104, 72), .5, vary=.1)
        for y in (-18, 18):
            v.box(wall, 0, y, 1.6, 62, 3, 7)
            for i in range(14):
                v.box(wall, -28.5 + i * 4.4, y, 8.6, 2.4, 3, 1.8, bevel=0)
        for x in (-31, 31):
            v.box(wall, x, 0, 1.6, 3, 36, 7)
        for x, y, h in ((-31, -18, 14), (31, -18, 14), (-31, 18, 12), (31, 18, 9)):
            v.cyl(wall, x, y, 1.6, 4.6, h, segments=12)
            v.cyl(p["team"], x, y, h + .6, 5, 2, segments=12)
            v.cyl(green, x, y, h + 2.6, 4.8, 11 if h > 9 else 6, r2=.2, segments=12)
        c, low, high = (0, 1), 20, 11
        square = lambda s: [(c[0] + i * s, c[1] + j * s * .72) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        v.wedge(slab, square(low), 1.6, square(high), 24)
        v.wedge(p["team"], square(high + .8), 24, square(high - .5), 26.4)
        deck(v, p, 0, 1, 26.2, 18, 12.4, step=3.6)
        for side in (-1, 1):
            for k in (.25, .5, .75):
                half = low + (high - low) * k
                v.box(p["dark"], side * (half + .1), 1, 1.6 + 22.4 * k, 1.4, 9, 1.4, bevel=0)
        # The radar face lies on the south slope; its sweep goes round.
        a = (c[0], c[1] - low * .72, 1.6)
        b = (c[0], c[1] - high * .72, 24)
        mid = [(i + j) / 2 for i, j in zip(a, b)]
        out = (0, -.96, .28)
        face = lambda dx, up, off: (mid[0] + dx, mid[1] + up * .28 + out[1] * off, mid[2] + up * .96 + out[2] * off)
        v.rod(p["white"], face(0, 0, 0), face(0, 0, 1), 8.6, segments=28)
        v.rod(p["team"], face(0, 0, 0), face(0, 0, 1.5), 7.2, segments=28)
        turn = tau * phase(v)
        for k in (0, .35):
            v.rod(p["lamp"], face(0, 0, 1.9), face(sin(turn - k) * 6.8, cos(turn - k) * 6.8, 1.9), .6, segments=6)
        v.cyl(p["iron"], 0, 1, 26.4, 1.4, 5)
        v.ball(p["red"], 0, 1, 33, 2)
        blink(v, p, 0, 1, 35.5, .9)

    @house("eztekturkey", frame=80)
    def turkey(v, t, p, m):
        # A turquoise-tiled observatory dome with four small ones, two slender masts, and a slit that turns.
        site(v, p)
        stone = m("tr-stone", (196, 184, 160), .8, vary=.12)
        tile = m("tr-tile", (40, 150, 150), .35, .2, vary=.12)
        v.box(stone, -3, 1, 1.6, 46, 34, 11)
        windows(v, p, -3, 1, 1.6, 46, 34, 11, rows=2, step=4.4)
        deck(v, p, -3, 1, 12.6, 47, 35)
        v.cyl(stone, -3, 1, 14.2, 14.6, 5, segments=32)
        v.cyl(p["team"], -3, 1, 17.4, 15, 2, segments=32)
        v.ball(tile, -3, 1, 19, 14, scale=(1, 1, .85))
        a = tau * phase(v) / 2 - pi
        # Two ribs either side of the slit; the dome looks the same after half a turn.
        for turn in (0, pi):
            for off in (-.12, .12):
                points = [(-3 + cos(a + turn + off / cos(min(e, 1.2))) * 14.2 * cos(e),
                           1 + sin(a + turn + off / cos(min(e, 1.2))) * 14.2 * cos(e), 19 + 12.2 * sin(e)) for e in (.05, .45, .85, 1.25)]
                for one, two in zip(points, points[1:]):
                    v.rod(p["white"], one, two, .7, segments=6)
        v.cyl(p["brass"], -3, 1, 30.6, 1, 5, r2=.2)
        for x in (-22, 16):
            for y in (-11, 13):
                v.cyl(stone, x, y, 14, 5, 2)
                v.ball(tile, x, y, 16, 4.6, scale=(1, 1, .9))
        for x in (-31, 29):
            lathe(v, stone, x, -16, [(1.6, 2.6), (12, 1.9), (30, 1.6)], 14)
            v.cyl(p["team"], x, -16, 19, 2.9, 1.8)
            v.cyl(p["team"], x, -16, 28, 2.6, 1.8)
            v.cyl(tile, x, -16, 30, 1.8, 8, r2=.1)
            blink(v, p, x, -16, 38.4, .8, offset=2 if x > 0 else 0)
        dish(v, p, 28, 6, 7, 5)

    @house("ezteksweden", frame=80)
    def sweden(v, t, p, m):
        # A bunker blasted into a granite hill, its blast door sliding, with red timber houses beside it.
        site(v, p)
        granite = m("se-granite", (112, 112, 112), .95, vary=.3, scale=3)
        moss = m("se-moss", (66, 90, 52), 1, vary=.3)
        red = m("se-red", (150, 40, 28), .85, vary=.15)
        v.b.ball(granite, 17 / 24, (-15 / 24, 5 / 24, 1 / 24), scale=(1.12, .9, 1.22), rough=.35, seed=4)
        v.b.ball(moss, 12 / 24, (-19 / 24, 10 / 24, 9 / 24), scale=(1, .8, .9), rough=.4, seed=9)
        v.box(p["concrete"], -14, -11, 1.6, 27, 10, 15, taper=(.9, .8))
        v.box(p["dark"], -14, -16.2, 1.6, 18, 1, 11, bevel=0)
        v.box(p["team"], -14, -13, 16.6, 25, 8, 1.6)
        slide = 6.5 * (.5 - .5 * cos(tau * phase(v))) if working(v) else 0
        for side in (-1, 1):
            v.box(p["steel"], -14 + side * (4.6 + slide * .75), -17, 1.6, 9 - slide * .8, 1, 11, bevel=0)
            v.box(p["team"], -14 + side * (4.6 + slide * .75), -17.6, 5, 9 - slide * .8, .6, 3, bevel=0)
        for x, y, w, l, h in ((22, 8, 20, 18, 9), (23, -13, 18, 12, 7)):
            v.box(red, x, y, 1.6, w, l, h)
            for i in (-1, 1):
                v.box(p["white"], x + i * w / 2, y - l / 2, 1.6, 1.3, 1.3, h, bevel=0)
            for i in range(3):
                v.box(p["white"], x - w / 3 + i * w / 3, y - l / 2 - .3, 4, 3.6, .6, 4, bevel=0)
                v.box(p["glass"], x - w / 3 + i * w / 3, y - l / 2 - .6, 4.6, 2.4, .6, 2.8, bevel=0)
            gable(v, p, x, y, 1.6 + h, w, l, 7)
            v.box(p["brick"], x + w / 4, y + 2, h + 4, 2.4, 2.4, 7)
        mast(v, p, -20, 8, 19, 16)
        radar(v, p, -8, 4, 25, 12)


# Flags ---------------------------------------------------------------------------------------------------------------

WHITE, BLACK, RED, YELLOW = (244, 244, 240), (24, 22, 22), (208, 24, 34), (252, 204, 20)


def stripes(colours, upright=False, weights=None):
    weights = weights or [1] * len(colours)

    def paint(u, v):
        at = (u if upright else v) * sum(weights)
        for colour, weight in zip(colours, weights):
            at -= weight
            if at < 0:
                return colour
        return colours[-1]
    return paint


def union(u, v):
    """The Union Flag, 2:1 geometry squeezed to the sprite's shape, with the counterchanged diagonals."""
    x, y = (u - .5) * 60, (v - .5) * 30
    if abs(x) < 3.6 or abs(y) < 3.2:
        return RED
    if abs(x) < 6 or abs(y) < 5.4:
        return WHITE
    down, up = (x - 2 * y) / hypot(1, 2), (x + 2 * y) / hypot(1, 2)
    for d, side in ((down, 1 if x > 0 else -1), (up, 1 if x > 0 else -1)):
        if abs(d) < 3.2:
            return RED if 0 < d * side < 2.0 else WHITE
    return (18, 40, 130)


def crescent(u, v):
    x, y = u * 1.5, v
    if hypot(x - .5, y - .5) < .27 and hypot(x - .57, y - .5) > .215:
        return WHITE
    dx, dy = x - .87, y - .5
    r = hypot(dx, dy)
    if r < .15:
        from math import atan2
        a = (atan2(dy, dx) - pi) % (tau / 5)
        a = min(a, tau / 5 - a)
        # The edge of a five-pointed star between a tip and a notch.
        tip, notch = .15, .062
        if r * (tip * sin(a) * 1 + notch * sin(pi / 5 - a)) < tip * notch * sin(pi / 5):
            return WHITE
    return (222, 14, 26)


def nordic(u, v):
    return (252, 204, 10) if .31 < u < .45 or .41 < v < .59 else (0, 92, 168)


FLAGS = {
    "england": union,
    "france": stripes([(10, 50, 160), WHITE, RED], True),
    "germany": stripes([BLACK, (214, 10, 16), YELLOW]),
    "italy": stripes([(0, 148, 10), WHITE, RED], True),
    "spain": lambda u, v: (150, 40, 30) if hypot((u - .33) * 1.5, v - .5) < .12 else
    stripes([(190, 16, 32), YELLOW, (190, 16, 32)], weights=[1, 2, 1])(u, v),
    "poland": stripes([WHITE, (216, 18, 56)]),
    "ukraine": stripes([(0, 86, 180), (255, 214, 0)]),
    "russia": stripes([WHITE, (0, 54, 164), (212, 38, 28)]),
    "turkey": crescent,
    "sweden": nordic,
}

FRAME, FRAMES = (40, 48), 8  # The foot of the pole is the centre of the frame.
CLOTH = (24, 15)


def flat(country, width, height, scale=6):
    """The flag as a plain picture: lobby map, cameos."""
    from PIL import Image
    big = Image.new("RGB", (width * scale, height * scale))
    big.putdata([FLAGS[country]((x + .5) / big.width, (y + .5) / big.height) for y in range(big.height) for x in range(big.width)])
    return big.resize((width, height), Image.LANCZOS)


def waving(country, step):
    """One RGBA frame: gold-topped pole, cloth rippling away from it, and an outline so it reads on any ground."""
    from PIL import Image, ImageDraw
    scale = 6
    width, height = CLOTH
    image = Image.new("RGBA", (FRAME[0] * scale, FRAME[1] * scale))
    pixels = image.load()
    left, top = 14 * scale, 3 * scale
    for x in range(width * scale):
        u = x / (width * scale)
        angle = tau * (1.15 * u - step / FRAMES)
        rise = (sin(angle) * 1.5 * min(1, u * 2.2) + u * .8) * scale
        light = 1 + .24 * cos(angle) * min(1, .25 + u * 2)
        for y in range(height * scale):
            colour = FLAGS[country](u, y / (height * scale))
            pixels[left + x, int(top + y + rise)] = (*(min(255, round(c * light)) for c in colour), 255)
    small = image.resize(FRAME, Image.BOX)
    cloth = small.getchannel("A").point(lambda a: 255 if a > 127 else 0)
    solid = Image.composite(small.convert("RGB"), Image.new("RGB", FRAME), cloth)
    # Undo the darkening of half-covered edge pixels.
    out = Image.new("RGBA", FRAME)
    rim = {(x + dx, y + dy) for x in range(FRAME[0]) for y in range(FRAME[1]) if cloth.getpixel((x, y))
           for dx, dy in ((0, 1), (0, -1), (1, 0))}
    for x, y in rim:
        if 0 <= x < FRAME[0] and 0 <= y < FRAME[1]:
            out.putpixel((x, y), (22, 22, 26, 255))
    out.paste(solid, (0, 0), cloth)
    pen = ImageDraw.Draw(out)
    foot = FRAME[1] // 2
    pen.line((12, 2, 12, foot + 3), fill=(236, 236, 230, 255))
    pen.line((13, 2, 13, foot + 3), fill=(96, 98, 104, 255))
    pen.rectangle((12, 0, 13, 1), fill=(250, 200, 60, 255))
    return out


def flags():
    import build
    from PIL import Image
    frames = []
    for country in COUNTRIES:
        for step in range(FRAMES):
            picture = waving(country, step)
            indexed = picture.convert("RGB").quantize(palette=build.TABLE, dither=Image.Dither.NONE)
            frame = Image.new("P", FRAME, 0)
            frame.putdata([build.USABLE[min(i, len(build.USABLE) - 1)] if a else 0
                           for i, a in zip(indexed.getdata(), picture.getchannel("A").getdata())])
            frames.append(frame)
    sheet = Image.new("P", (FRAME[0] * FRAMES, FRAME[1] * len(COUNTRIES)), 0)
    sheet.putpalette([v for i in range(256) for v in (i, i, i)])
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i % FRAMES * FRAME[0], i // FRAMES * FRAME[1]))
    info = build.PngInfo()
    info.add_text("FrameSize", f"{FRAME[0]},{FRAME[1]}")
    info.add_text("FrameAmount", str(len(frames)))
    sheet.save(build.BITS / "ezflags.png", pnginfo=info, transparency=0)
    print("built ezflags")


def cameo_flags(names):
    """The flag in the upper left corner of each cameo."""
    import build
    from PIL import Image
    for name in names:
        path = build.BITS / f"{name}icon.png"
        icon = Image.open(path).convert("RGBA")
        icon.paste((16, 16, 18, 255), (2, 2, 22, 16))
        icon.paste(flat(name.removeprefix("eztek"), 18, 12), (3, 3))
        icon.convert("RGB").quantize(palette=build.TABLE, dither=Image.Dither.NONE).convert("RGBA").save(path)


def main(names):
    import build
    if not names or "flags" in names:
        flags()
    chosen = [n for n in (names or [f"eztek{c}" for c in COUNTRIES]) if n != "flags"]
    if chosen:
        build.LABELS.update({f"eztek{c}": label for c, label in LABELS.items()})
        build.build(chosen, 4)
        cameo_flags(chosen)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main(sys.argv[1:])
