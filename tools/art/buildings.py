"""Buildings and emplacements, sized to their footprints (24 pixels to a cell) with height to match."""
from math import cos, pi, sin, tau

from kit import Px, mirrored, paints
from models import model


def house(name, **spec):
    def add(build):
        def run(b, m):
            body = Px(b)
            build(body, body.on("turret"), paints(m), m)
        appended = spec.get("append", False)
        layers = {"body": ["body"], "turret": ["turret"]} if appended else {"body": ["body"]}
        defaults = dict(frame=64, shadow=True, building=True, layers=layers, turn=32, elevation=17, backdrop="city")
        model(name, **dict(defaults, **spec))(run)
        return build
    return add


def pad(v, p, w, l):
    v.box(p["concrete"], 0, 0, 0, w, l, 1.6, taper=(.97, .97))
    for i in range(int(w // 12)):
        v.box(p["asphalt"], -w / 2 + 6 + i * 12, 0, 1.55, .5, l - 3, .2, bevel=0)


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


def block(v, p, wall, x, y, w, l, h, z=1.6, roof="iron"):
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
    v.ball(p["red"], x, y, z + h + 1, 1.2)


def dish(v, p, x, y, z, r, tilt=(.4, -.5, .75)):
    dx, dy, dz = tilt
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
        for k, (dx, dz, r) in enumerate(((0, 34, 5.4), (-2, 37, 3.6), (3, 38, 4.6), (1.5, 41, 4), (6, 41, 4.4), (9, 43.5, 3.4), (11, 45, 2.2))):
            v.b.ball(steam, r / 24, ((x + dx) / 24, y / 24, dz / 24), rough=.6, seed=k + i * 5)
    reactor = m("dome", (176, 170, 156), 0.6, vary=0.1)
    v.cyl(reactor, 21, 5, 1.6, 12, 13)
    v.ball(reactor, 21, 5, 14.6, 12, scale=(1, 1, .72))
    v.cyl(p["team"], 21, 5, 10.4, 12.3, 3.2)
    v.cyl(p["red"], 21, 5, 23.4, 1.2, 1.6)
    brick = p["brick"]
    block(v, p, brick, -8, -13, 44, 14, 9)
    windows(v, p, -8, -13, 1.6, 44, 14, 9)
    vents(v, p, -24, -13, 11.8, 5, 8)
    block(v, p, p["grey"], 24, -13, 17, 14, 7)
    for x in (19, 26):
        v.rod(p["iron"], (x, -8, 8), (x, -1, 8), 1.6)
    for x in (32.5,):
        v.cyl(p["concrete"], x, -3, 1.6, 2.4, 28, r2=1.8)
        v.cyl(p["red"], x, -3, 23, 2.2, 3)
    for x in (-33, -30):
        v.rod(p["iron"], (x, -20, 1.6), (x, -20, 10), .5)
    v.rod(p["iron"], (-35, -20, 10), (-28, -20, 10), .4)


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
    for i in range(8):
        a = tau * i / 8 + .2
        x, y = cx + cos(a) * r, cy + sin(a) * r
        v.b.torus(p["team"] if i % 2 else p["brass"], 7 / 24, 1.9 / 24, (x / 24, y / 24, 11 / 24),
                  rot=(90, 0, a * 180 / pi))
    v.cyl(shell, cx, cy, 5, 7, 18)
    v.ball(plasma, cx, cy, 26, 5.4)
    for z in (9, 15, 21):
        v.cyl(p["lamp"], cx, cy, z, 7.3, 1.2)
    for y in (12, -9):
        v.cyl(p["grey"], 24, y, 1.6, 7, 20)
        for z in (5, 10, 15):
            v.cyl(p["iron"], 24, y, z, 8, 2)
        v.cyl(p["team"], 24, y, 20, 7.4, 3)
        v.ball(plasma, 24, y, 25, 3.4)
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
    v.ball(p["brass"], -7, 5, 34, 7, scale=(1, 1, .75))
    mast(v, p, -7, 5, 37.5, 3, .35)
    for x in (9, 15):
        v.box(p["grey"], x, 8, 28.2, 4, 8, 2.4)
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
    wall = m("hangar", (100, 108, 86), 0.7, vary=0.16)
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
    for x, y in ((13, -10), (7, -18), (18, -18)):
        v.box(p["dark"], x, y, 3, 3, 3, 1.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                v.rod(p["dark"], (x, y, 3.8), (x + sx * 3, y + sy * 3, 4.2), .45)
                v.cyl(p["grey"], x + sx * 3, y + sy * 3, 4.4, 1.8, .3, segments=10)


@house("cy_cmd")
def cyber_command(v, t, p, m):
    # Windowless bunker with server glow slits, a radome, dishes and antenna mast.
    pad(v, p, 46, 45)
    wall = m("bunker", (86, 92, 100), 0.6, 0.2, vary=0.14)
    v.box(wall, -3, 0, 1.6, 36, 34, 13, taper=(.86, .86))
    v.box(p["team"], -3, 0, 14.6, 31.4, 29.6, 2)
    v.box(p["iron"], -3, 0, 16.4, 28, 26, 1.2)
    for i in range(6):
        v.box(p["lamp"], -17 + i * 5.6, -16.4, 5, 2, .8, 6.4, rot=(-11, 0, 0), bevel=0)
        v.box(p["lamp"], 14.4, -12 + i * 5, 5, .8, 2, 6.4, rot=(0, -11, 0), bevel=0)
    v.box(p["dark"], -3, -16.6, 1.6, 7, 3, 8)
    v.cyl(p["iron"], -8, 3, 17.4, 8.6, 2.4)
    v.ball(p["white"], -8, 3, 25.6, 9.4)
    dish(v, p, 8, -5, 22, 5)
    mast(v, p, 8, 9, 17.4, 24)
    vents(v, p, -12, -9, 17.6, 2, 7)
    for y in (-10, -2, 6):
        v.box(p["grey"], 19.4, y, 1.6, 5, 6, 7)


@house("hv_bmb")
def bomber_command(v, t, p, m):
    # Hardened arched hangar with a bomber nosing out, apron markings and a radar.
    pad(v, p, 46, 45)
    v.box(p["asphalt"], 0, -13, 1.6, 40, 17, .5)
    wall = m("hangar-hv", (112, 112, 100), 0.7, vary=0.18)
    for i in range(12):
        a, a2 = pi * i / 12, pi * (i + 1) / 12
        v.hull(p["team"] if i in (5, 6) else wall, [(cos(q) * 20 * k, y, 1.6 + sin(q) * 18 * k)
                                                    for q in (a, a2) for y in (-3, 20) for k in (1, .9)], 0)
    v.hull(p["dark"], [(cos(pi * i / 8) * 17.6, y, 1.6 + sin(pi * i / 8) * 15.8) for i in range(9) for y in (3, 4)], 0)
    paint = m("bomber-nose", (66, 72, 86), 0.5, 0.3)
    v.hull(paint, [(0, -19, 6), (-19, -3, 6), (19, -3, 6), (0, 0, 6), (0, -9, 9.6), (0, -19, 5)])
    v.box(p["glass"], 0, -13, 8, 4, 3, 1.6, rot=(20, 0, 0))
    for x in (-12, -4, 4, 12):
        v.box(p["amber"], x, -21, 2, 4, 1, .4, bevel=0)
    dish(v, p, 17, 15, 21, 4)
    mast(v, p, -17, 17, 14, 14, .4)


@house("hv_cms")
def cruise_battery(v, t, p, m):
    # Three raised canister launchers aimed north-east with a command shelter.
    pad(v, p, 46, 45)
    paint = m("launcher", (102, 110, 74), 0.6, camo=((72, 80, 52),), scale=3)
    for x in (-14, 0, 14):
        v.box(p["iron"], x, -2, 1.6, 9, 22, 2.4)
        at = lambda dx, y, dz: (x + dx * .82, y, 9 + dz + (y + 12) * .95)
        v.hull(paint, [at(dx, y, dz) for dx in (-4.6, 4.6) for y in (-13, 11) for dz in (-4.2, 4.2)])
        for dx in (-2.2, 2.2):
            for dz in (-2, 2):
                v.rod(p["dark"], at(dx, 10.8, dz), at(dx, 11.8, dz), 1.8)
                v.ball(p["red"], *at(dx, 11.6, dz), .8)
        v.hull(p["team"], [at(dx, y, dz) for dx in (-4.8, 4.8) for y in (-8, -4) for dz in (4.2, 5)], .1)
        v.rod(p["steel"], (x, 4, 3), at(0, 3, -4), 1.6)
    block(v, p, p["grey"], -11, -17, 17, 9, 6)
    mast(v, p, 16, -17, 1.6, 17, .4)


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
    paint = m("sam", (110, 118, 80), 0.6, camo=((76, 84, 54),), scale=3)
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
    for x in (-10, 10):
        for y in (-10, 10):
            v.rod(p["steel"], (x, y, 0), (x, y, 16), .9)
            v.ball(p["team"], x, y, 17, 1.6)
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
    paint = m("laser", (176, 180, 176), 0.4, 0.3, vary=0.08)
    v.box(paint, 0, 2, 6, 10, 8, 3)
    for side in (-1, 1):
        v.box(paint, side * 6, 0, 7, 2.6, 5, 9)
    v.ball(paint, 0, 0, 14, 5.6)
    v.rod(p["iron"], (0, -2, 14), (0, -7, 14.6), 3.6)
    v.rod(p["red"], (0, -7, 14.6), (0, -7.8, 14.7), 2.6)
    v.box(p["grey"], 6.5, 3, 4, 4, 6, 5)


@house("dragonfire", frame=40, elevation=20)
def dragonfire(v, t, p, m):
    # DragonFire: boxy naval-style director with two big apertures side by side and a tracker on top.
    emplacement(v, p)
    paint = m("dragonfire", (86, 100, 120), 0.4, 0.4, vary=0.1)
    v.box(paint, 0, 0, 6, 8, 8, 4)
    v.hull(paint, [(x, y, z) for x in (-7.6, 7.6) for y, z in ((-5, 10), (6, 10), (6, 17), (-1, 19), (-5, 18))])
    for x in (-3.6, 3.6):
        v.rod(p["iron"], (x, -4.6, 14), (x, -8, 14), 3.2)
        v.rod(p["lamp"], (x, -8, 14), (x, -8.6, 14), 2.2)
    v.box(p["iron"], 0, 1, 19, 4, 5, 3)
    v.box(p["glass"], 0, -1.6, 19.6, 2.6, .6, 1.8, bevel=0)
    v.box(p["team"], 0, 5, 17.4, 12, 3, 1)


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
                v.box(p["lamp" if (i + j) % 4 else "green"], x, y - 9.1, 4.4 + j * 2.6, 1.8, .4, .8, bevel=0)
        vents(v, p, -15, y, h + 2.8, 4, 6.4)
    for i in range(3):
        y = -14 + i * 12
        v.box(p["grey"], 16.6, y, 1.6, 10, 9, 8)
        v.cyl(p["iron"], 16.6, y, 9.6, 3.6, 1.6)
        v.cyl(p["dark"], 16.6, y, 11.2, 2.8, .4)
        v.rod(p["brass"], (9, y, 6), (12, y, 6), 1.3)
    mast(v, p, 17, 14, 1.6, 17, .45)
