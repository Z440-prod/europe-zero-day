"""The stock Red Alert units the mod keeps, redrawn in its modern style: ore truck, MCV and ships.

builder.step is the animation phase; builder.fire says which animation is modelled (see each model).
"""
import random
from math import cos, pi, sin

from aircraft import boat, craft, fuselage, hull_boat, skin
from kit import mirrored
from vehicles import cab, vehicle, wheels_

# Phases of the ore truck: driving, then (rendered apart) harvesting, tipping and pouring.
HARVEST, TIP, POUR = 1, 2, 3
EIGHT = tuple(range(0, 32, 4))
WEST = (8,)
HARVEST_BLOCKS = (
    ("harvest", EIGHT, [(k, HARVEST) for k in range(4)]),
    ("tip", WEST, [(k, TIP) for k in range(4)]),
    ("pour", WEST, [(k, POUR) for k in range(4)]),
)


def tilted(points, degrees, y0, z0):
    """Rotate (x, y, z) points about a sideways hinge at (y0, z0), lifting what lies ahead of it."""
    c, s = cos(degrees * pi / 180), sin(degrees * pi / 180)
    return [(x, y0 + (y - y0) * c - (z - z0) * s, z0 + (y - y0) * s + (z - z0) * c) for x, y, z in points]


def block(x0, x1, y0, y1, z0, z1):
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


def harvester(v, p, load):
    # Six-wheel ore truck: armoured cab, toothed intake drum, open hopper that tips to the rear.
    step, mode = v.b.step, v.b.fire
    if mode:
        v.b.step = 0
    wheels_(v, p, (-10.4, -3.4, 7.6), 10.4, radius=3.7)
    v.b.step = step
    v.box(p["shade"], 0, -1, 4, 12, 27, 2.8)
    # The cab sits ahead of the hopper, offset to the left of the ore boom.
    v.box(p["hull"], 0, 8.4, 6, 14, 8, 8, taper=(.88, .78), shift=-.6)
    v.box(p["glass"], 0, 12, 10.2, 11, .7, 3, rot=(10, 0, 0), bevel=0)
    for side in (-1, 1):
        v.box(p["glass"], side * 6.6, 8.2, 10.4, .5, 4, 2.6, bevel=0)
        v.box(p["lamp"], side * 5, 12.6, 7, 2, .8, 1.2, bevel=0)
    v.box(p["team"], 0, 7.6, 14, 8.4, 4.6, .6)
    v.cyl(p["amber"], -3.6, 7, 14.4, 1.1, 1.2 if (step + mode) % 2 else .7)

    angle = {TIP: 9 + step * 9, POUR: 38}.get(mode, 0)
    lift = lambda points: tilted(points, angle, -16, 7)
    walls = [block(-9, -7.6, -16, 3.4, 7, 14), block(7.6, 9, -16, 3.4, 7, 14),
             block(-9, 9, 2, 3.4, 7, 14), block(-9, 9, -16, -14.8, 7, 12)]
    v.hull(p["shade"], lift(block(-8.4, 8.4, -15.4, 3, 6.6, 8)), .2)
    for wall in walls:
        v.hull(p["hull"], lift(wall))
    for side in (-1, 1):
        v.hull(p["team"], lift(block(side * 9, side * 9.5, -12, -2, 9.4, 12)), .15)
        for y in (-13, -7, -1):
            v.hull(p["light"], lift(block(side * 8.6, side * 9.6, y, y + 1, 7, 13.6)), .15)
    rng = random.Random(4)
    amount = load * (1 - (step + 1) / 6 if mode == TIP else .25 if mode == POUR else 1)
    for k in range(int(amount * 46)):
        x, y = rng.uniform(-6, 6), rng.uniform(-13.4, 1)
        top = 9 + load * 5 + rng.uniform(0, 1.6) - abs(x) * .2
        point = lift([(x, y, top)])[0]
        v.ball(p["brass" if k % 4 else "amber"], *point, rng.uniform(1.1, 2.1))
    if mode == POUR or (mode == TIP and step > 1):
        for k in range(16):
            fall = (k * 5 + step * 3) % 16
            v.ball(p["brass" if k % 3 else "amber"], rng.uniform(-4, 4), -17 - fall * .35, 10 - fall * .65, 1.2)
    if angle:
        v.rod(p["steel"], (0, -6, 6), lift([(0, -5, 7)])[0], .9)

    # Intake: two arms and a drum that drops to the ground and spins while harvesting.
    low = 3.2 if mode == HARVEST else 4.4
    for side in (-1, 1):
        v.hull(p["hull"], block(side * 8.4, side * 10, 6, 7.4, 5, 7.4) + block(side * 8.4, side * 10, 16, 17.4, low - 1, low + 2), .2)
    v.rod(p["team"], (-9.6, 17, low), (9.6, 17, low), 2.7, segments=14)
    spin = step * (15 if mode == HARVEST else 20)
    for x in range(-8, 9, 4):
        for a in range(0, 360, 60):
            turn = (a - spin) * pi / 180 + x
            v.rod(p["steel"], (x, 17, low), (x, 17 + cos(turn) * 4, low + sin(turn) * 4), .75, r2=.25, segments=6)
    if mode == HARVEST:
        dirt = random.Random(20 + step)
        for k in range(14):
            v.ball(p["sand" if k % 3 else "brass"], dirt.uniform(-10, 10), dirt.uniform(17, 22), dirt.uniform(0, 7),
                   dirt.uniform(.7, 1.5))


for _name, _load in (("harv", 1.0), ("harvhalf", .55), ("harvempty", 0.0)):
    vehicle(_name, "harvest", turn=130, elevation=15, extra=HARVEST_BLOCKS)(
        lambda v, t, p, load=_load: harvester(v, p, load))


@vehicle("mcv", "olive", turn=130, elevation=13)
def mobile_construction_vehicle(v, t, p):
    # Eight-wheel construction carrier: cab, folded crane, containers that become the yard, stabilisers.
    wheels_(v, p, (-12.6, -6, 3.6, 10.8), 12, radius=3.6)
    v.box(p["dark"], 0, -1, 4, 12, 33, 2.6)
    cab(v, p, 11.4, 17, z=5, height=10, length=8.6)
    v.box(p["shade"], 0, -5.6, 6.4, 18, 23, 2)
    v.box(p["hull"], 0, -11.4, 8.4, 17, 10, 8)
    v.box(p["light"], 0, -.8, 8.4, 17, 9, 6.6)
    for side in (-1, 1):
        for y in (-14, -11.4, -8.8, -3, 1.4):
            v.box(p["shade"], side * 8.6, y, 9.2, .5, 1, 5.4, bevel=0)
        v.box(p["team"], side * 8.7, -11.4, 12, .6, 8, 2.4, bevel=0)
        for y in (-15, 4.6):
            v.box(p["iron"], side * 10.4, y, 5.4, 3, 2.2, 2.2)
            v.cyl(p["steel"], side * 11.2, y, 3.4, .8, 2.4)
    v.box(p["team"], 0, -11.4, 16.4, 12, 8, .7)
    # Folded tower crane lying along the roof, with a yellow jib.
    for side in (-1, 1):
        v.rod(p["amber"], (side * 2.6, -15, 17.6), (side * 2.6, 7, 17.6), .7)
    for k in range(10):
        y = -15 + k * 2.2
        v.rod(p["brass"], (-2.6, y, 17.6), (2.6, y + 2.2, 17.6), .4, segments=6)
    v.cyl(p["iron"], 0, -.8, 15, 3, 2.6)
    v.box(p["shade"], 0, 4.4, 15, 5, 3, 3)
    v.cyl(p["amber"], -5.6, 9, 15, 1.2, 1.5 if v.b.step != 1 else .6)
    v.cyl(p["amber"], 5.6, 9, 15, 1.2, 1.5 if v.b.step != 2 else .6)
    v.rod(p["dark"], (6.4, 7.4, 14), (6.4, 6.6, 22), .3)


# Ships. Phases 0..3 are one swell of the sea and one half turn of the radars.

def radar(v, p, x, y, z, width=8.0, turn=0.0):
    a = (v.b.step * 45 + turn) * pi / 180
    dx, dy = cos(a) * width / 2, sin(a) * width / 2
    v.rod(p["steel"], (x, y, z - 2.4), (x, y, z), .7)
    v.rod(p["white"], (x - dx, y - dy, z), (x + dx, y + dy, z), 1.1)
    v.ball(p["iron"], x, y, z, 1.0)


def flag(v, p, x, y, z):
    """An ensign in the owner's colour, waving aft of its staff."""
    v.rod(p["dark"], (x, y, z - 5), (x, y, z + 3), .35)
    for k in range(3):
        sway = sin(v.b.step * pi / 2 - k * 1.3) * (k + 1) * .5
        v.box(p["team"], x + sway, y - 1.3 - k * 1.8, z, .5, 2, 3.2, bevel=0)


FLEET = dict(states=[(k, 0) for k in range(4)], shadow=False)


def warship(name, **spec):
    return boat(name, **dict(FLEET, rock=(1.2, 3.0), **spec))


@warship("ca", frame=80, turn=122, elevation=12)
def cruiser(v, p, m):
    # Missile cruiser: long flared hull, two tall deckhouses with flat radar faces, masts and hatches.
    paint, dark = skin(m, "cruiser", (138, 146, 152), None), skin(m, "cruiser-deck", (86, 94, 102))
    hull_boat(v, paint, 70, 9.4, 0, 6)
    v.plate(dark, [(-8.4, -34), (8.4, -34), (8.4, 22), (0, 33), (-8.4, 22)], 6, .7)
    for y0, y1, h in ((2, 11, 8), (-13, -5, 7)):
        v.wedge(paint, mirrored([(6.6, y0), (6.6, y1)]), 6.4, mirrored([(4.4, y0 + 1), (4.4, y1 - 2)]), 6.4 + h)
        for side in (-1, 1):
            v.box(p["iron"], side * 5.8, (y0 + y1) / 2, 8.6, .5, 4, 3.6, rot=(0, -side * 14, 0), bevel=0)
            v.box(p["team"], side * 4.8, (y0 + y1) / 2 - .5, 12, .6, 5, 1.8, rot=(0, -side * 14, 0), bevel=0)
    v.box(p["glass"], 0, 9.4, 12.6, 8, .6, 1.4, bevel=0)
    v.rod(p["steel"], (0, 4, 14), (0, 3, 25), .9)
    v.rod(p["steel"], (-4, 3.4, 20), (4, 3.4, 20), .45)
    radar(v, p, 0, 3, 27, 10)
    radar(v, p, 0, -9, 17, 7, turn=90)
    for y in (-2.6, -.4, 14.6, 16.8):
        for x in (-3, 0, 3):
            v.box(p["dark"], x, y, 6.6, 2.2, 1.6, .5, bevel=0)
    for side in (-1, 1):
        v.cyl(p["white"], side * 6, -2, 6.6, 1.6, 2.6)
        v.ball(p["white"], side * 6, -2, 9.6, 1.7)
    v.box(p["team"], 0, -30, 6.8, 11, 4, .5)
    v.box(p["lamp"], 0, 4, 22, 1.2, 1.2, 1.2 if v.b.step % 2 else .2, bevel=0)
    flag(v, p, 0, -33, 11)


@warship("dd", frame=64, turn=124, elevation=12)
def destroyer(v, p, m):
    # Stealth destroyer: one faceted deckhouse, rotating search radar and a flight deck aft.
    paint, dark = skin(m, "destroyer", (128, 138, 146), None), skin(m, "destroyer-deck", (76, 84, 94))
    hull_boat(v, paint, 50, 7.4, 0, 4.6)
    v.plate(dark, [(-6.4, -24), (6.4, -24), (6.4, 14), (0, 23), (-6.4, 14)], 4.6, .7)
    v.wedge(paint, mirrored([(5.8, -10), (5.8, 1), (2.4, 6)]), 5, mirrored([(3.4, -9), (3.4, -1), (1.2, 2)]), 11.6)
    v.box(p["glass"], 0, .6, 9.4, 5, .8, 1.3, bevel=0)
    v.rod(p["steel"], (0, -5, 11), (0, -6, 19), .7)
    radar(v, p, 0, -6, 20.6, 8)
    for side in (-1, 1):
        v.box(p["team"], side * 4.4, -5.5, 8.4, .6, 7, 1.8, rot=(0, -side * 20, 0), bevel=0)
        v.box(p["dark"], side * 3, -12, 5, 2.4, 4, 1.4, bevel=0)
    v.plate(p["white"], [(-.5, -22), (.5, -22), (.5, -14), (-.5, -14)], 5.3, .2, bevel=0)
    v.plate(p["team"], [(-4, -19.5), (4, -19.5), (4, -16.5), (-4, -16.5)], 5.1, .3)
    v.box(p["lamp"], 0, -5.6, 17, 1.1, 1.1, 1.1 if v.b.step > 1 else .2, bevel=0)
    flag(v, p, 0, -23.4, 9)


@warship("ss", frame=64, turn=118, elevation=10)
def attack_submarine(v, p, m):
    # Diesel attack submarine: fat blunt hull, long low sail set forward, cross tail, turning periscope.
    paint = m("skin-ss", (72, 84, 80), 0.35, 0.45, vary=0.12, coat=.45)
    fuselage(v, paint, [(-23, .8), (-15, 3.4), (-5, 5.4), (13, 5.6), (19, 4.6), (21.4, 2)], z=1.4)
    v.box(p["dark"], 0, -1, 6.4, 4.4, 27, .7, taper=(.6, .95))
    v.wedge(paint, mirrored([(2.2, -3), (2.2, 9)]), 5.6, mirrored([(1.4, -2), (1.4, 7)]), 11)
    v.box(p["team"], 0, 2.4, 11, 2.6, 6.4, .7)
    for side in (-1, 1):
        v.box(p["team"], side * 2.2, 3, 7.4, .4, 5, 1.8, bevel=0)
        v.plate(paint, [(side * 2, 2), (side * 7, 2.4), (side * 7, 4.2), (side * 2, 5)], 8.4, .6)
        v.plate(paint, [(side * 1, -17), (side * 7, -20), (side * 7, -22), (side * 1, -21)], 1.4, .7)
    v.hull(paint, [(x, y, z) for x in (-.4, .4) for y, z in ((-16, 4), (-21, 4), (-21, 10), (-19, 10))], .1)
    a = v.b.step * pi / 2
    v.rod(p["steel"], (0, 5, 11), (0, 5, 16), .55)
    v.box(p["glass"], sin(a) * 1.1, 5 + cos(a) * 1.1, 15.4, 1.3, 1.3, 1.2, bevel=0)
    v.rod(p["steel"], (0, 1.6, 11), (0, 1.6, 13.6), .4)
    # Water washing over the casing moves with the swell.
    for k in range(8):
        y = -18 + (k * 5.2 + v.b.step * 1.3) % 38
        for side in (-1, 1):
            v.ball(p["white"], side * (4.4 + sin(y * .9 + v.b.step) * .5), y, 1.4, .75, scale=(1, 1.8, .6))


# Landing craft: fire 0 floats with the ramp up, 1..4 lower the bow ramp.
@craft("lst", frame=64, shadow=False, states=[(k, 0) for k in range(4)] + [(0, k) for k in range(1, 5)],
       rock=(.8, 2.2), backdrop="sea", elevation=17, turn=125)
def landing_craft(v, p, m):
    paint, dark = skin(m, "landing", (120, 130, 124), None), skin(m, "landing-deck", (70, 76, 72))
    v.hull(paint, [(x, y, z) for x in (-8, 8) for y, z in ((-21, 0), (-22, 3.4), (16, 0), (18, 3.4))])
    v.plate(dark, [(-6, -12), (6, -12), (6, 17.4), (-6, 17.4)], 3.4, .6)
    for side in (-1, 1):
        v.box(paint, side * 7.4, -1.5, 3.4, 2.6, 39, 4.4)
        v.box(p["team"], side * 8.8, 1, 4.6, .5, 14, 2, bevel=0)
        v.box(p["rubber"], side * 8.6, -8, 1.6, 1.2, 22, 1.2)
        for y in (-4, 3, 10):
            v.box(p["sand"], side * 4.6, y, 3.8, 1, 3, .5, bevel=0)
    v.box(paint, 0, -17, 3.4, 16, 8, 4.6)
    v.box(paint, 5, -16.4, 8, 6.6, 6.4, 5.4, taper=(.85, .8))
    v.box(p["glass"], 5, -13.4, 11, 5, .6, 1.6, bevel=0)
    v.box(p["team"], -3.6, -17, 8, 6, 6, .6)
    v.rod(p["steel"], (5, -18, 13), (5, -18, 18), .5)
    radar(v, p, 5, -18, 19, 6)
    flag(v, p, -7, -21, 12)
    # The ramp: upright when closed, lying forward when open.
    angle = (82, 62, 42, 22, -8)[v.b.fire]
    c, s = cos(angle * pi / 180), sin(angle * pi / 180)
    at = lambda x, along, up: (x, 17.6 + along * c - up * s, 3.6 + along * s + up * c)
    v.hull(paint, [at(x, along, up) for x in (-6.4, 6.4) for along in (0, 10) for up in (0, 1)], .2)
    for along in (2.4, 5.4, 8.4):
        v.hull(p["sand"], [at(x, a, u) for x in (-4.6, 4.6) for a in (along, along + .8) for u in (.9, 1.5)], .1)


# Turrets and launchers, drawn apart so that the game aims them; only the group around the origin turns.
TURRET = dict(frame=40, shadow=False, backdrop="sea", turn=130, elevation=14, fill=(.9, .7))


@craft("caturret", **TURRET)
def cruiser_turret(v, p, m):
    paint = skin(m, "cruiser-gun", (150, 158, 162))
    v.cyl(skin(m, "cruiser-ring", (70, 76, 84)), 0, 0, 6.2, 6.2, 1.4)
    v.wedge(paint, mirrored([(5, -5), (5.4, 1), (2.8, 5.4)]), 7.4, mirrored([(3.4, -4.4), (3.6, 0), (1.6, 3)]), 11.8)
    v.box(p["team"], 0, -1.6, 11.8, 4.6, 4.4, .6)
    for x in (-2.4, 2.4):
        v.rod(paint, (x, 3, 9.6), (x, 12.6, 9.8), .85)
        v.rod(p["dark"], (x, 12, 9.8), (x, 13.6, 9.8), 1.1)


@craft("ddturret", **TURRET)
def destroyer_launcher(v, p, m):
    paint = skin(m, "launcher", (146, 154, 160))
    v.cyl(p["iron"], 0, 0, 5, 3.2, 2.6)
    for side in (-1, 1):
        v.box(paint, side * 3.2, .4, 7.2, 3.6, 8.6, 3.6, rot=(16, 0, 0))
        for x in (-.8, .8):
            v.ball(p["dark"], side * 3.2 + x, 4.8, 10.6, .8)
        v.box(p["team"], side * 3.2, -1.2, 10.8, 2.4, 3.6, .5, rot=(16, 0, 0))
    v.box(p["iron"], 0, -1, 7.4, 3, 4, 3)
    v.ball(p["glass"], 0, 1.4, 11, 1.1)
