"""Buildings and emplacements, sized to their footprints (24 pixels to a cell) with height to match.

builder.phase runs from 0 to 1 over one idle loop and drives everything that moves; builder.constructing
hides steam, plasma and flying things on a building site.
"""
from math import cos, pi, sin, tau

from kit import Px, mirrored, paints
from models import model


# Roofs flatter than this wear the player's colour (see kit.material).
ROOF = .5


def house(name, **spec):
    def add(build):
        def run(b, m):
            body = Px(b)
            p = paints(m)
            # Sheds, chillers and other plant have roofs in the player's colour.
            p["grey"] = m("grey-plant", (112, 118, 124), 0.5, 0.2, vary=0.12, coat=ROOF)
            p["roof"] = m("roof", (112, 118, 124), 0.7, vary=0.3, coat=-1, scale=4)
            build(body, body.on("turret"), p, m)
        appended = spec.get("append", False)
        layers = {"body": ["body"], "turret": ["turret"]} if appended else {"body": ["body"]}
        defaults = dict(frame=64, shadow=True, building=True, anim=True, layers=layers, turn=32, elevation=17, backdrop="city")
        model(name, **dict(defaults, **spec))(run)
        return build
    return add


def phase(v):
    return getattr(v.b, "phase", 0.0)


def working(v):
    return not getattr(v.b, "constructing", False)


def blink(v, p, x, y, z, r=1.2, offset=0, every=4, colour="red"):
    """A warning lamp, lit on every Nth frame of the loop."""
    lit = working(v) and (round(phase(v) * 8) + offset) % every < max(1, every // 2)
    v.ball(p[colour if lit else "dark"], x, y, z, r * (1.2 if lit else 1))


def fan(v, p, x, y, z, r, offset=0.0):
    """Roof fan: three blades, a third of a turn per loop, so the loop closes."""
    v.cyl(p["dark"], x, y, z, r, .5)
    for i in range(3):
        a = tau * (i + phase(v) + offset) / 3
        v.rod(p["white"], (x, y, z + .8), (x + cos(a) * r, y + sin(a) * r, z + .8), .5, segments=6)


def radar(v, p, x, y, z, w, offset=0.0):
    """A turning search radar: a tilted bar antenna on a short post."""
    a = tau * (phase(v) + offset)
    c, s = cos(a) * w / 2, sin(a) * w / 2
    v.rod(p["iron"], (x, y, z - 3), (x, y, z + 1), .8)
    v.hull(p["white"], [(x + k * c - s * d, y + k * s + c * d, z + h) for k in (-1, 1)
                        for d, h in ((.0, .5), (.18, 4), (-.08, .5), (.1, 4))], .1)
    v.rod(p["red"], (x, y, z + 2), (x - s * .5, y + c * .5, z + 2), .4, segments=6)


def pad(v, p, w, l):
    v.box(p["concrete"], 0, 0, 0, w, l, 1.6, taper=(.97, .97))
    for i in range(int(w // 12)):
        v.box(p["asphalt"], -w / 2 + 6 + i * 12, 0, 1.55, .5, l - 3, .2, bevel=0)
    # A kerb in the player's colour marks whose ground this is.
    for side in (-1, 1):
        v.box(p["team"], side * (w / 2 - 1.5), 0, 1.55, 1.8, l - 1, .5, bevel=0)
        v.box(p["team"], 0, side * (l / 2 - 1.5), 1.55, w - 1, 1.8, .5, bevel=0)


def windows(v, p, x, y, z, w, l, h, rows=1, step=4.6, lit="glass"):
    """Window bands on the south and east/west faces of a block."""
    for row in range(rows):
        zz = z + 2 + row * step
        n = int(w // 4.2)
        for i in range(n):
            v.box(p[lit if (i * 7 + row * 3) % 5 else "amber"], x - w / 2 + (i + .5) * w / n, y - l / 2 - .2, zz,
                  w / n - 1.3, .5, 2.4, bevel=0)
        n = int(l // 4.2)
        for side in (-1, 1):
            for i in range(n):
                v.box(p[lit], x + side * (w / 2 + .2), y - l / 2 + (i + .5) * l / n, zz, .5, l / n - 1.3, 2.4, bevel=0)


def block(v, p, wall, x, y, w, l, h, z=1.6, roof="roof"):
    v.box(wall, x, y, z, w, l, h)
    v.box(p[roof], x, y, z + h, w + 1, l + 1, 1.2)
    v.box(p["team"], x, y - l / 2 - .5, z + h - 1.8, w + 1.2, 1.2, 2.6)
    for side in (-1, 1):
        v.box(p["team"], x + side * (w / 2 + .3), y, z + h - 1.2, .8, l, 2)


def vents(v, p, x, y, z, n=3, step=6):
    for i in range(n):
        v.box(p["grey"], x + i * step, y, z, 4, 4, 2)
        v.cyl(p["dark"], x + i * step, y, z + 2, 1.5, .5)


def mast(v, p, x, y, z, h, r=.55):
    for dx, dy in ((-2, -1.4), (2, -1.4), (0, 2)):
        v.rod(p["iron"], (x + dx, y + dy, z), (x + dx * .2, y + dy * .2, z + h), r, segments=6)
    for i in range(1, 4):
        k = 1 - i / 4.4
        v.box(p["iron"], x, y, z + h * i / 4, 4 * k + .6, .6, .6, bevel=0)
    blink(v, p, x, y, z + h + 1)


def dish(v, p, x, y, z, r, offset=0.0):
    a = tau * (phase(v) + offset) - .9
    dx, dy, dz = cos(a) * .64, sin(a) * .64, .75
    v.rod(p["iron"], (x, y, z - 3), (x, y, z), 1.0)
    v.rod(p["white"], (x, y, z), (x + dx * 2.4, y + dy * 2.4, z + dz * 2.4), r * .25, r2=r)
    v.rod(p["grey"], (x + dx * 2.4, y + dy * 2.4, z + dz * 2.4), (x + dx * 2.7, y + dy * 2.7, z + dz * 2.7), r * .8)
    v.rod(p["dark"], (x + dx * 2.6, y + dy * 2.6, z + dz * 2.6), (x + dx * 6, y + dy * 6, z + dz * 6), .35)
    v.ball(p["red"], x + dx * 6, y + dy * 6, z + dz * 6, .8)


def lathe(v, mat, x, y, profile, segments=24):
    for (z0, r0), (z1, r1) in zip(profile, profile[1:]):
        v.cyl(mat, x, y, z0, r0, z1 - z0, r2=r1, segments=segments)


@house("nuclear", frame=80, view_turn=20)
def nuclear_plant(v, t, p, m):
    # Two tall hyperbolic cooling towers with steam, a domed reactor hall and a turbine shed.
    pad(v, p, 72, 47)
    tower = m("tower", (164, 154, 134), 0.85, vary=0.2, scale=2)
    band = m("towerband", (150, 56, 40), 0.7, vary=0.15)
    steam = m("steam", (196, 198, 204), 1.0, vary=0.2, scale=6)
    for i, (x, y) in enumerate(((-22, 7), (-1, 11))):
        profile = [(1.6, 11.8), (8, 9.6), (16, 7.8), (23, 7.2), (29, 7.8), (33, 8.8)]
        lathe(v, tower, x, y, profile)
        v.cyl(band, x, y, 26, 7.9, 3, r2=8.1)
        v.cyl(p["concrete"], x, y, 32.6, 9.3, 1.4)
        v.cyl(p["dark"], x, y, 33.6, 7.8, .6)
        # A plume of puffs, one spacing further up each loop.
        for k in range(4) if working(v) else ():
            u = (k + phase(v) + i * .5) % 4 / 4
            r = 2.4 + 3 * u if u < .7 else 4.5 * (1.05 - u) / .35
            v.b.ball(steam, r / 24, ((x + 17 * u * u + sin(u * 8) * 1.6) / 24, y / 24, (34 + 10 * u) / 24),
                     rough=.6, seed=7)
    reactor = m("dome", (176, 170, 156), 0.6, vary=0.1)
    v.cyl(reactor, 21, 5, 1.6, 12, 13)
    v.ball(reactor, 21, 5, 14.6, 12, scale=(1, 1, .72))
    v.cyl(p["team"], 21, 5, 10.4, 12.3, 3.2)
    v.cyl(p["red"], 21, 5, 23.4, 1.2, 1.6)
    brick = p["brick"]
    block(v, p, brick, -8, -13, 44, 14, 9)
    windows(v, p, -8, -13, 1.6, 44, 14, 9)
    for i in range(5):
        v.box(p["grey"], -24 + i * 8, -13, 11.8, 5, 5, 2)
        fan(v, p, -24 + i * 8, -13, 13.8, 2.2, i * .3)
    block(v, p, p["grey"], 24, -13, 17, 14, 7)
    for x in (19, 26):
        v.rod(p["iron"], (x, -8, 8), (x, -1, 8), 1.6)
    for x in (32.5,):
        v.cyl(p["concrete"], x, -3, 1.6, 2.4, 28, r2=1.8)
        v.cyl(p["red"], x, -3, 23, 2.2, 3)
        blink(v, p, x, -3, 30.6, 1.1)
    for i in range(4):
        blink(v, p, 13 + i * 5.4, -20.6, 9.6, .8, offset=i * 2, every=8, colour="amber")
    travel = 5 + 4.5 * sin(tau * phase(v))
    for x in (-35, -24):
        v.rod(p["iron"], (x, -21, 1.6), (x, -21, 11), .6)
    v.rod(p["brass"], (-35, -21, 11), (-24, -21, 11), .7)
    v.box(p["red"], -34.5 + travel, -21, 9.4, 2.6, 2.6, 2)
    v.rod(p["dark"], (-34.5 + travel, -21, 9.4), (-34.5 + travel, -21, 5), .25)


@house("fusion", frame=80)
def fusion_plant(v, t, p, m):
    # A great tokamak ring held by magnet coils, glowing plasma and two tall capacitor towers.
    pad(v, p, 72, 47)
    shell = m("fusion-shell", (96, 112, 132), 0.3, 0.7, vary=0.12)
    plasma = m("plasma", (110, 200, 255), glow=2.6)
    cx, cy, r = -10, 1, 19
    v.cyl(p["iron"], cx, cy, 1.6, 23, 4, segments=12, smooth=False)
    v.b.torus(shell, r / 24, 6 / 24, (cx / 24, cy / 24, 11 / 24))
    v.b.torus(plasma, r / 24, 1.3 / 24, (cx / 24, cy / 24, 17.4 / 24))
    hot = m("plasma-hot", (235, 250, 255), glow=3.0)
    pulse = sin(tau * phase(v))
    for i in range(3) if working(v) else ():
        for k in range(3):
            a = tau * (i + phase(v)) / 3 - k * .16
            v.ball(hot if k == 0 else plasma, cx + cos(a) * r, cy + sin(a) * r, 17.8, 2.8 - k * .6)
    for i in range(8):
        a = tau * i / 8 + .2
        x, y = cx + cos(a) * r, cy + sin(a) * r
        v.b.torus(p["team"] if i % 2 else p["brass"], 7 / 24, 1.9 / 24, (x / 24, y / 24, 11 / 24),
                  rot=(90, 0, a * 180 / pi))
    v.cyl(shell, cx, cy, 5, 7, 18)
    v.ball(plasma, cx, cy, 26, 5.4 + pulse * 1.1)
    for i, z in enumerate((9, 15, 21)):
        lit = (round(phase(v) * 8) - i * 2) % 8 < 3
        v.cyl(hot if lit and working(v) else p["lamp"], cx, cy, z, 7.3 + (.5 if lit else 0), 1.2)
    for y in (12, -9):
        v.cyl(p["grey"], 24, y, 1.6, 7, 20)
        for z in (5, 10, 15):
            v.cyl(p["iron"], 24, y, z, 8, 2)
        v.cyl(p["team"], 24, y, 20, 7.4, 3)
        v.ball(plasma, 24, y, 25, 3.4 - pulse * .8 * (1 if y > 0 else -1))
        if working(v) and (round(phase(v) * 8) + (0 if y > 0 else 3)) % 8 < 2:
            v.rod(hot, (24, y, 27), (20, y + 2, 31), .4, segments=6)
            v.rod(hot, (20, y + 2, 31), (22, y - 1, 34), .4, segments=6)
        v.rod(p["brass"], (17, y, 12), (6, y * .5, 12), 1.6)
    block(v, p, p["grey"], 29, -19, 12, 8, 6)


@house("finance")
def finance(v, t, p, m):
    # Stepped glass office tower with a podium, columns and a gold dome.
    pad(v, p, 46, 46)
    stone = m("stone", (178, 164, 132), 0.8, vary=0.14)
    glass = m("tower-glass", (52, 96, 128), 0.15, 0.5, vary=0.2, scale=9)
    block(v, p, stone, 0, -6, 40, 26, 9)
    for i in range(7):
        v.cyl(p["white"], -15 + i * 5, -20.4, 1.6, 1.1, 8)
    v.box(stone, 0, -20, 9.4, 36, 4, 2)
    for x, y, w, h in ((-7, 5, 19, 30), (12, 7, 14, 22)):
        v.box(glass, x, y, 1.6, w, w, h)
        for z in range(14, int(h), 5):
            v.box(stone, x, y, z, w + .7, w + .7, 1)
        for side in (-1, 1):
            v.box(stone, x + side * w / 2, y - w / 2, 1.6, 1.6, 1.6, h)
        v.box(p["team"], x, y, h + 1.6, w + 1.4, w + 1.4, 2.6)
        z = 12 + (phase(v) + (.0 if x < 0 else .5)) % 1 * (h - 14)
        v.box(p["amber"], x, y - w / 2 - .3, z, w - 2, .6, 2.2, bevel=0)
        v.box(p["amber"], x + w / 2 + .3, y, z, .6, w - 2, 2.2, bevel=0)
    for i in range(13):
        lit = (i - round(phase(v) * 8)) % 4 < 2
        v.box(p["green" if lit else "dark"], -18 + i * 3, -19.4, 9.8, 2.2, .6, 1.4, bevel=0)
    for i in range(3) if working(v) else ():
        a = tau * (i + phase(v)) / 3
        v.ball(p["amber"], -7 + cos(a) * 9, 5 + sin(a) * 9, 35, 1.5)
    v.ball(p["brass"], -7, 5, 34, 7, scale=(1, 1, .75))
    mast(v, p, -7, 5, 37.5, 3, .35)
    for i, x in enumerate((9, 15)):
        v.box(p["grey"], x, 8, 28.2, 5, 8, 2.4)
        fan(v, p, x, 6, 30.6, 2.2, i * .5)
    v.cyl(p["brass"], 13, -10, 11.8, 6, 1.4)
    v.cyl(p["amber"], 13, -10, 13.2, 3.4, .6)


@house("hub")
def drone_hub(v, t, p, m):
    # Drone depot: marked launch pad, open hangar, parked quadcopters and a control tower.
    pad(v, p, 46, 45)
    v.cyl(p["asphalt"], -9, -7, 1.6, 13.4, .8)
    v.b.torus(p["amber"], 12 / 24, .9 / 24, (-9 / 24, -7 / 24, 2.6 / 24))
    for x in (-13, -5):
        v.box(p["white"], x, -7, 2.4, 2, 12, .5, bevel=0)
    v.box(p["white"], -9, -7, 2.4, 8, 2, .5, bevel=0)
    for i in range(8):
        a = tau * i / 8
        blink(v, p, -9 + cos(a) * 12.6, -7 + sin(a) * 12.6, 3, .9, offset=-i, every=8, colour="lamp")
    wall = m("hangar", (100, 108, 86), 0.7, vary=0.16, coat=ROOF)
    for i in range(10):
        a, a2 = pi * i / 10, pi * (i + 1) / 10
        v.hull(p["grey"] if i % 3 else wall, [(-9 + cos(q) * 13, y, 1.6 + sin(q) * 11 + dz)
                                              for q in (a, a2) for y in (8, 21) for dz in (0, 1)], 0)
    v.box(p["dark"], -9, 9, 1.6, 20, 1, 8, bevel=0)
    v.box(p["team"], -9, 14, 13.2, 5, 14, .8)
    block(v, p, p["grey"], 14, 7, 12, 14, 12)
    windows(v, p, 14, 7, 1.6, 12, 14, 12, 2)
    v.cyl(p["concrete"], 14, 8, 14.8, 4, 10)
    v.cyl(p["glass"], 14, 8, 24.8, 6, 5, r2=7, segments=10, smooth=False)
    v.cyl(p["team"], 14, 8, 29.8, 7.4, 1.6, segments=10, smooth=False)
    dish(v, p, 14, 8, 36, 4)
    lift = 9 - 8 * cos(tau * phase(v)) if working(v) else 0
    for k, (x, y, z) in enumerate(((-9, -7, lift + 2), (7, -18, 0), (18, -18, 0))):
        v.box(p["dark"], x, y, 3 + z, 3, 3, 1.4)
        blink(v, p, x, y - 1.8, 3.8 + z, .7, offset=k, every=2, colour="green")
        for sx in (-1, 1):
            for sy in (-1, 1):
                v.rod(p["dark"], (x, y, 3.8 + z), (x + sx * 3, y + sy * 3, 4.2 + z), .45)
                v.cyl(p["grey"], x + sx * 3, y + sy * 3, 4.4 + z, 1.8, .3, segments=10)
                a = tau * (phase(v) * 3 + .125) * sx * sy + k
                v.rod(p["white"], (x + sx * 3 - cos(a) * 2, y + sy * 3 - sin(a) * 2, 4.9 + z),
                      (x + sx * 3 + cos(a) * 2, y + sy * 3 + sin(a) * 2, 4.9 + z), .3, segments=4)


@house("cy_cmd")
def cyber_command(v, t, p, m):
    # Windowless bunker with server glow slits, a radome, dishes and antenna mast.
    pad(v, p, 46, 45)
    wall = m("bunker", (86, 92, 100), 0.6, 0.2, vary=0.14, coat=ROOF)
    v.box(wall, -3, 0, 1.6, 36, 34, 13, taper=(.86, .86))
    v.box(p["team"], -3, 0, 14.6, 31.4, 29.6, 2)
    v.box(p["iron"], -3, 0, 16.4, 28, 26, 1.2)
    for i in range(6):
        lit = lambda k: p["lamp" if (k - round(phase(v) * 8)) % 4 < 2 else "glass"]
        v.box(lit(i), -17 + i * 5.6, -16.4, 5, 2, .8, 6.4, rot=(-11, 0, 0), bevel=0)
        v.box(lit(i + 6), 14.4, -12 + i * 5, 5, .8, 2, 6.4, rot=(0, -11, 0), bevel=0)
    v.box(p["dark"], -3, -16.6, 1.6, 7, 3, 8)
    v.cyl(p["iron"], -8, 3, 17.4, 8.6, 2.4)
    v.ball(p["white"], -8, 3, 25.6, 9.4)
    dish(v, p, 8, -5, 22, 5.6)
    mast(v, p, 8, 9, 17.4, 24)
    for i, x in enumerate((-12, -5)):
        v.box(p["grey"], x, -9, 17.6, 5.6, 5.6, 2)
        fan(v, p, x, -9, 19.6, 2.4, i * .5)
    for y in (-10, -2, 6):
        v.box(p["grey"], 19.4, y, 1.6, 5, 6, 7)


@house("hv_bmb")
def bomber_command(v, t, p, m):
    # Hardened arched hangar with a bomber nosing out, apron markings and a radar.
    pad(v, p, 46, 45)
    v.box(p["asphalt"], 0, -13, 1.6, 40, 17, .5)
    wall = m("hangar-hv", (112, 112, 100), 0.7, vary=0.18, coat=.75)
    for i in range(12):
        a, a2 = pi * i / 12, pi * (i + 1) / 12
        v.hull(p["team"] if i in (5, 6) else wall, [(cos(q) * 20 * k, y, 1.6 + sin(q) * 18 * k)
                                                    for q in (a, a2) for y in (-3, 20) for k in (1, .9)], 0)
    v.hull(p["dark"], [(cos(pi * i / 8) * 17.6, y, 1.6 + sin(pi * i / 8) * 15.8) for i in range(9) for y in (3, 4)], 0)
    paint = m("bomber-nose", (66, 72, 86), 0.5, 0.3)
    v.hull(paint, [(0, -19, 6), (-19, -3, 6), (19, -3, 6), (0, 0, 6), (0, -9, 9.6), (0, -19, 5)])
    v.box(p["glass"], 0, -13, 8, 4, 3, 1.6, rot=(20, 0, 0))
    for i in range(8):
        lit = (i - round(phase(v) * 8)) % 4 == 0
        v.box(p["amber" if lit else "dark"], -17.5 + i * 5, -21, 2, 3, 1.4, .8 if lit else .4, bevel=0)
    blink(v, p, -18, -5, 7.4, 1, every=4)
    blink(v, p, 18, -5, 7.4, 1, offset=2, every=4, colour="green")
    blink(v, p, 0, -3, 20.6, 1.4, every=8, colour="amber")
    radar(v, p, 17, 15, 21, 13)
    mast(v, p, -17, 17, 14, 14, .4)


@house("hv_cms")
def cruise_battery(v, t, p, m):
    # Three raised canister launchers aimed north-east with a command shelter.
    pad(v, p, 46, 45)
    paint = m("launcher", (102, 110, 74), 0.6, camo=((72, 80, 52),), scale=3, coat=ROOF)
    for x in (-14, 0, 14):
        v.box(p["iron"], x, -2, 1.6, 9, 22, 2.4)
        at = lambda dx, y, dz: (x + dx * .82, y, 9 + dz + (y + 12) * .95)
        v.hull(paint, [at(dx, y, dz) for dx in (-4.6, 4.6) for y in (-13, 11) for dz in (-4.2, 4.2)])
        for dx in (-2.2, 2.2):
            for dz in (-2, 2):
                v.rod(p["dark"], at(dx, 10.8, dz), at(dx, 11.8, dz), 1.8)
                blink(v, p, *at(dx, 11.6, dz), .8, offset=round(x / 14) * 2 + (dz > 0), every=6)
        v.hull(p["team"], [at(dx, y, dz) for dx in (-4.8, 4.8) for y in (-8, -4) for dz in (4.2, 5)], .1)
        v.rod(p["steel"], (x, 4, 3), at(0, 3, -4), 1.6)
    block(v, p, p["grey"], -11, -17, 17, 9, 6)
    radar(v, p, -11, -17, 13, 11)
    for i in range(3):
        blink(v, p, -16 + i * 5, -22, 5, .8, offset=i * 2, every=8, colour="amber")
    mast(v, p, 16, -17, 1.6, 17, .4)


@house("hv_hbomb")
def hydrogen_bomb_silo(v, t, p, m):
    # An armoured silo collar ringed with hazard stripes, its doors swung open round a fat warhead.
    pad(v, p, 46, 45)
    armour = m("silo-armour", (96, 98, 92), 0.6, 0.4, vary=0.16)
    yellow = m("hazard", (232, 190, 30), 0.6)
    v.cyl(armour, 0, -1, 1.6, 17, 7, segments=12, smooth=False)
    for i in range(16):
        a = tau * i / 16
        v.box(yellow if i % 2 else p["dark"], cos(a) * 15.2, -1 + sin(a) * 15.2, 8.6, 5, 5, .6, rot=(0, 0, a * 180 / pi))
    v.cyl(p["dark"], 0, -1, 8.6, 12.5, 1)
    body = m("warhead", (56, 60, 66), 0.35, 0.6, vary=0.06)
    v.cyl(p["iron"], 0, -1, 9.6, 8.6, 6)
    v.cyl(body, 0, -1, 9.6, 7.6, 17)
    v.cyl(body, 0, -1, 26.6, 7.6, 7, r2=4.6)
    v.cyl(p["red"], 0, -1, 33.6, 4.6, 6, r2=.6)
    v.cyl(yellow, 0, -1, 20, 7.9, 3)
    v.cyl(p["red"], 0, -1, 15.5, 7.8, 1.6)
    # The two armoured doors, hinged outward.
    for side in (-1, 1):
        v.box(armour, side * 19.5, -1, 8, 5, 22, 3, rot=(0, -side * 38, 0))
        v.box(p["team"], side * 20.6, -1, 10.4, 2.6, 18, 1, rot=(0, -side * 38, 0))
        v.rod(p["steel"], (side * 15, 7, 6), (side * 19, 7, 10), 1.1)
    # Cryogenic tanks and the control bunker.
    for x in (-18, -11):
        v.cyl(p["white"], x, 17, 1.6, 3.4, 11)
        v.ball(p["white"], x, 17, 12.6, 3.4)
    block(v, p, p["concrete"], 13, 17, 15, 9, 7)
    mast(v, p, 19, 17, 9, 14, .4)
    for i, (x, y) in enumerate(((-13, -13), (13, -13), (-13, 11), (13, 11))):
        blink(v, p, x, y, 10, 1.2, offset=i * 2, every=4, colour="amber")
    blink(v, p, 0, -1, 40, 1.2, every=2)
    vapour = m("silo-vapour", (214, 222, 232), 1.0, vary=0.15, scale=6)
    for side, lag in ((-1, 0.0), (1, .5)):
        for k in range(3) if working(v) else ():
            u = (k + phase(v) + lag) % 3 / 3
            r = (1.4 + 2.4 * u) * min(1.0, (1 - u) * 3)
            v.b.ball(vapour, r / 24, (side * (9 + 5 * u) / 24, (-9 - 3 * u) / 24, (11 + 4 * u) / 24), rough=.6, seed=5)


model("hv_hbombpower", cameo_only=True, turn=28, elevation=8, backdrop="dusk")(
    lambda b, m: falling_bomb(Px(b), paints(m), m))


def falling_bomb(v, p, m):
    body = m("bomb-body", (84, 90, 100), 0.35, 0.6, vary=0.08)
    yellow = m("bomb-band", (236, 190, 30), 0.5)
    # Nose down and to the right, seen from the side.
    at = lambda s: (s * .80, 0, 24 - s * .55)
    v.rod(body, at(-16), at(10), 9, r2=9)
    v.rod(body, at(10), at(20), 9, r2=5)
    v.rod(p["red"], at(20), at(26), 5, r2=.8)
    v.rod(yellow, at(2), at(6), 9.3)
    v.rod(p["red"], at(-4), at(-1), 9.2)
    v.rod(body, at(-24), at(-16), 4, r2=9)
    x, _, z = at(-23)
    for dx, dz in ((-6, 9), (6, -9)):
        v.hull(p["iron"], [(x + px, y, z + pz) for px, pz in ((0, 0), (dx * 1.8, dz * 1.2), (dx * .6 + 8, dz * .6 - 5))
                           for y in (-1, 1)], 0)


@house("hv_hsm")
def missile_site(v, t, p, m):
    # A tall ballistic missile standing on its launch table beside a gantry, with blast doors open.
    pad(v, p, 46, 45)
    v.cyl(p["iron"], -4, 0, 1.6, 15, 4, segments=8, smooth=False)
    v.b.torus(p["amber"], 14 / 24, 1 / 24, (-4 / 24, 0, 5.8 / 24))
    v.cyl(p["dark"], -4, 0, 5.6, 11, .5)
    white = m("missile", (206, 204, 196), 0.4, 0.1, vary=0.06)
    v.cyl(p["dark"], -4, 0, 5.6, 5.2, 3)
    v.cyl(white, -4, 0, 8.6, 5, 30)
    v.cyl(white, -4, 0, 38.6, 5, 11, r2=.4)
    v.cyl(p["red"], -4, 0, 30, 5.2, 3)
    v.cyl(p["team"], -4, 0, 17, 5.2, 4)
    v.cyl(p["dark"], -4, 0, 25, 5.1, .8)
    for a in (0, 90, 180, 270):
        c, s = cos(a * pi / 180), sin(a * pi / 180)
        v.hull(p["iron"], [(-4 + c * q + -s * d, s * q + c * d, z) for q, z in ((4.6, 8.6), (9, 8.6), (4.6, 18))
                           for d in (-.5, .5)], 0)
    for dx, dy in ((9, -4), (9, 4), (15, -4), (15, 4)):
        v.rod(p["iron"], (dx - 1, dy, 1.6), (dx - 1, dy, 36), .8)
    for z in (9, 17, 25, 33):
        v.box(p["iron"], 11, 0, z, 8, 9, .9)
        v.box(p["brass"], 3, 0, z, 9, 1.6, .9)
    for x in (-17, 9):
        v.box(p["team"], x, -18, 1.6, 12, 6, 3, rot=(0, 0, 0))
    vapour = m("vapour", (214, 222, 232), 1.0, vary=0.15, scale=6)
    for side, lag in ((-1, 0.0), (1, .5)):
        for k in range(3) if working(v) else ():
            u = (k + phase(v) + lag) % 3 / 3
            r = (1.6 + 2.6 * u) * min(1.0, (1 - u) * 3)
            v.b.ball(vapour, r / 24, ((-4 + side * (6 + 7 * u)) / 24, (-5 - 3 * u) / 24, (10 - 5 * u) / 24),
                     rough=.6, seed=3)
    car = 8 + 24 * (.5 - .5 * cos(tau * phase(v)))
    v.box(p["amber"], 15.6, -5.2, car, 3, 2, 3.4)
    for i, y in enumerate((-4, 4)):
        blink(v, p, 14, y, 37.6, 1.2, offset=i * 2, every=4)
    blink(v, p, -10, 14, 8.4, 1.2, every=2, colour="amber")
    block(v, p, p["concrete"], -15, 17, 12, 8, 6)


@house("hv_sam", append=True, turn=38, elevation=19)
def long_range_sam(v, t, p, m):
    # Patriot-like: four square canisters on a slewing mount with a flat radar behind.
    pad(v, p, 46, 45)
    v.cyl(p["concrete"], 0, 0, 1.6, 17, 3, segments=8, smooth=False)
    v.cyl(p["iron"], 0, 0, 4.6, 10, 3)
    for x in (-17, 17):
        v.box(p["team"], x, -17, 1.6, 8, 8, 4)
    for x in (-18, 18):
        v.box(p["grey"], x, 16, 1.6, 7, 8, 7)
    radar(v, p, -18, 16, 12, 11)
    fan(v, p, 18, 16, 8.6, 2.8)
    for i, x in enumerate((-17, 17)):
        blink(v, p, x, -21.4, 4.4, 1, offset=i * 2, colour="green")
    paint = m("sam", (110, 118, 80), 0.6, camo=((76, 84, 54),), scale=3, coat=ROOF)
    t.box(p["iron"], 0, -3, 7.6, 12, 12, 5)
    at = lambda x, y, z: (x, y - 1, 17 + z + y * .5)
    for x in (-8.4, -2.8, 2.8, 8.4):
        t.hull(paint, [at(x + dx, y, dz) for dx in (-2.5, 2.5) for y in (-12, 13) for dz in (-3.6, 3.6)])
        t.hull(p["white"], [at(x + dx, y, dz) for dx in (-1.9, 1.9) for y in (13, 13.6) for dz in (-2.8, 2.8)], 0)
        t.ball(p["red"], *at(x, 14, 0), 1.3)
    t.hull(p["team"], [at(x, y, z) for x in (-11.4, 11.4) for y in (-7, -2) for z in (3.6, 4.6)], .1)
    for x in (-6, 6):
        t.rod(p["steel"], (x, -2, 9), at(x, 2, -3), 1.2)


@house("net", frame=40, elevation=26)
def drone_net(v, t, p, m):
    # Anti-drone cage: posts and a mesh canopy over a sandbagged position.
    v.box(p["concrete"], 0, 0, 0, 22, 22, 1.4)
    for i in range(14):
        a = tau * i / 14
        v.ball(p["sand"], cos(a) * 8, sin(a) * 8, 2.6, 2.6, scale=(1.2, 1, .7))
    v.box(p["iron"], 0, 0, 1.4, 7, 7, 4)
    a = tau * phase(v) / 2
    v.rod(p["steel"], (0, 0, 5), (0, 0, 19), .7)
    v.rod(p["white"], (-cos(a) * 5, -sin(a) * 5, 19), (cos(a) * 5, sin(a) * 5, 19), 1.1)
    blink(v, p, 0, 0, 21, 1.5, every=4, colour="lamp")
    for x in (-10, 10):
        for y in (-10, 10):
            v.rod(p["steel"], (x, y, 0), (x, y, 16), .9)
            v.ball(p["team"], x, y, 17, 1.6)
            blink(v, p, x, y, 19, .9, offset=(x > 0) * 2 + (y > 0) * 2 * (1 if x < 0 else -1), every=8,
                  colour="lamp")
    for i in range(-10, 11, 4):
        v.rod(p["iron"], (i, -10, 16), (i, 10, 16), .35, segments=6)
        v.rod(p["iron"], (-10, i, 16), (10, i, 16), .35, segments=6)
    for a, b in (((-10, -10), (10, -10)), ((10, -10), (10, 10)), ((10, 10), (-10, 10)), ((-10, 10), (-10, -10))):
        v.rod(p["team"], (*a, 15.4), (*b, 15.4), .8)
        v.rod(p["iron"], (*a, 2), (*b, 15), .3, segments=6)


def emplacement(v, p):
    v.cyl(p["concrete"], 0, 0, 0, 11.6, 3, r2=10.4, segments=8, smooth=False)
    v.cyl(p["iron"], 0, 0, 3, 7, 3)
    for i in range(8):
        a = tau * (i + .5) / 8
        v.box(p["team"], cos(a) * 9, sin(a) * 9, 3, 3.6, 2, 1.4, rot=(0, 0, a * 180 / pi + 90))


@house("laser", frame=40, elevation=20)
def point_laser(v, t, p, m):
    # Compact beam director: a ball turret on a yoke with one glowing lens.
    emplacement(v, p)
    paint = m("laser", (176, 180, 176), 0.4, 0.3, vary=0.08, coat=ROOF)
    v.box(paint, 0, 2, 6, 10, 8, 3)
    # The head scans left and right; points are turned about the vertical axis through the pivot.
    a = .75 * sin(tau * phase(v))
    at = lambda x, y, z: (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z)
    for side in (-1, 1):
        v.rod(paint, at(side * 6, 0, 7), at(side * 6, 0, 16), 1.6)
    v.ball(paint, 0, 0, 14, 5.6)
    v.rod(p["iron"], at(0, -2, 14), at(0, -7, 14.6), 3.6)
    charge = round(phase(v) * 8) % 4
    v.rod(p["red"], at(0, -7, 14.6), at(0, -7.8, 14.7), 2.2 + charge * .25)
    v.ball(p["amber" if charge > 1 else "red"], *at(0, -7.6, 14.7), .7 + charge * .4)
    v.box(p["grey"], 6.5, 3, 4, 4, 6, 5)
    fan(v, p, 6.5, 3, 9, 1.8)
    blink(v, p, 0, 0, 20.4, .9, every=4, colour="green")


@house("dragonfire", frame=40, elevation=20)
def dragonfire(v, t, p, m):
    # DragonFire: boxy naval-style director with two big apertures side by side and a tracker on top.
    emplacement(v, p)
    paint = m("dragonfire", (86, 100, 120), 0.4, 0.4, vary=0.1, coat=ROOF)
    v.box(paint, 0, 0, 6, 8, 8, 4)
    a = .65 * sin(tau * phase(v))
    at = lambda x, y, z: (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z)
    v.hull(paint, [at(x, y, z) for x in (-7.6, 7.6)
                   for y, z in ((-5, 10), (6, 10), (6, 17), (-1, 19), (-5, 18))])
    charge = round(phase(v) * 8) % 4
    for x in (-3.6, 3.6):
        v.rod(p["iron"], at(x, -4.6, 14), at(x, -8, 14), 3.2)
        v.rod(p["lamp"], at(x, -8, 14), at(x, -8.6, 14), 1.6 + charge * .3)
    v.hull(p["iron"], [at(x, y, z) for x in (-2, 2) for y in (-1.5, 3.5) for z in (19, 22)])
    v.hull(p["glass"], [at(x, y, z) for x in (-1.3, 1.3) for y in (-2, -1.4) for z in (19.6, 21.4)], 0)
    v.hull(p["team"], [at(x, y, z) for x in (-6, 6) for y in (3.5, 6.5) for z in (17.4, 18.4)], 0)
    blink(v, p, *at(0, 2, 23), 1, every=4, colour="green")


@house("cydc", frame=48)
def data_centre(v, t, p, m):
    # Server halls with glowing racks behind slot windows, roof chillers and cooling units.
    pad(v, p, 46, 45)
    wall = m("dc", (132, 140, 146), 0.6, 0.2, vary=0.1)
    for y, h in ((7, 11), (-11, 9)):
        block(v, p, wall, -6, y, 30, 17, h)
        for i in range(6):
            x = -18 + i * 4.8
            v.box(p["dark"], x, y - 8.7, 3.4, 2.8, .6, h - 6, bevel=0)
            for j in range(3):
                state = (i * 3 + j * 5 + round(phase(v) * 8)) % 7
                v.box(p["dark" if state < 2 else "green" if state == 2 else "lamp"], x, y - 9.1, 4.4 + j * 2.6,
                      1.8, .4, .8, bevel=0)
        for i in range(4):
            v.box(p["grey"], -15 + i * 6.4, y, h + 2.8, 5, 5, 2)
            fan(v, p, -15 + i * 6.4, y, h + 4.8, 2.3, i * .25)
    for i in range(3):
        y = -14 + i * 12
        v.box(p["grey"], 16.6, y, 1.6, 10, 9, 8)
        v.cyl(p["iron"], 16.6, y, 9.6, 3.6, 1.6)
        fan(v, p, 16.6, y, 11.2, 3.4, i * .33)
        v.rod(p["brass"], (9, y, 6), (12, y, 6), 1.3)
    mast(v, p, 17, 14, 1.6, 17, .45)
