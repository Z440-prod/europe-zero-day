"""Own equipment of the six powers that only the world map has, and the heavy transport helicopter everyone gets."""
from math import cos, pi, sin

from aircraft import FOUR, SPIN, canopy, craft, fin, fuselage, jet_life, nozzle, rotor, skin, store, wing
from kit import material, mirrored
from stockunits import TURRET, flag, hull_boat, radar, warship
from vehicles import SCHEMES, cab, fittings, gun, hull, smoke, tracks, vehicle, wheels_

SCHEMES.update({
    "us": ((158, 136, 96), ()),
    "pla": ((112, 128, 78), ((176, 160, 112), (54, 66, 48))),
    "indian": ((184, 146, 88), ((78, 96, 52),)),
    "jgsdf": ((62, 88, 54), ((112, 80, 54),)),
    "brazil": ((74, 104, 58), ((48, 62, 40),)),
})


@vehicle("abrams", "us", turret=True)
def abrams(v, t, p):
    # M1A2: the widest and flattest turret, sharply raked cheeks, a huge rear basket and a remote machine gun.
    tracks(v, p, 30, 19.5, 7, skirt=4.2, segments=7)
    hull(v, p, 29, 12, nose=9)
    v.box(p["dark"], 0, -14.4, 5, 9, .6, 2.6, bevel=0)
    v.box(p["team"], 0, -12.6, 8.1, 10, 2, .5)
    t.wedge(p["hull"], mirrored([(7.6, -9), (8.6, 0), (3.4, 8.6)]), 8.2,
            mirrored([(6.6, -9), (7.2, -.6), (2.6, 5)]), 12.6)
    # Bustle rack: an open basket full of kit.
    t.box(p["dark"], 0, -11.4, 9.2, 14, 4.4, .6)
    for x, w, colour in ((-4.4, 4, "shade"), (0, 4, "sand"), (4.4, 4, "shade")):
        t.box(p[colour], x, -11.4, 9.8, w, 3, 2.4)
    for side in (-1, 1):
        t.box(p["iron"], side * 7, -11.4, 9.2, .5, 4.6, 3, bevel=0)
        t.box(p["light"], side * 5.8, 3.2, 12, 3.4, 4.4, .5, rot=(0, 0, side * 28), bevel=0)
        t.box(p["team"], side * 7.7, -4.6, 9.8, .6, 7, 2.2, bevel=0)
    t.box(p["iron"], 0, -13.7, 9.2, 14, .5, 3, bevel=0)
    t.box(p["team"], 0, -7, 12.6, 9, 2.8, .5)
    smoke(t, p, 7, -2, 11.6)
    fittings(t, p, 12.6, x=-3.6, y=-2.6, antenna=((-6, -9), (6, -9)))
    # Remote weapon station.
    t.box(p["shade"], -3.4, .4, 12.6, 2.4, 2.4, 2.6)
    t.rod(p["dark"], (-3.4, 0, 14.6), (-3.4, 5.6, 14.9), .55)
    gun(t, p, 6.5, 25, 10.4, 1.2)


@vehicle("99a", "pla", turret=True)
def type_99a(v, t, p):
    # Type 99A: arrowhead add-on armour, fuel drums on the tail, a caged bustle and the laser box on the roof.
    tracks(v, p, 28, 18, 6, skirt=3, segments=5)
    hull(v, p, 27, 11, nose=8)
    v.wedge(p["light"], mirrored([(4.6, 6)]) + [(0, 11.4)], 7, mirrored([(4.2, 5.4)]) + [(0, 9.4)], 9)
    for side in (-1, 1):
        v.rod(p["shade"], (side * 1, -15.4, 7.2), (side * 6.6, -15.4, 7.2), 1.9)
        v.rod(p["team"], (side * 3.2, -15.4, 7.2), (side * 4.6, -15.4, 7.2), 2.05)
    t.wedge(p["hull"], mirrored([(4.8, -8), (6.8, -2), (6.2, 2)]), 8.2,
            mirrored([(4.2, -7.6), (5.4, -2), (4.4, 1)]), 13)
    # Spaced wedge plates either side of the gun, open in the middle.
    for side in (-1, 1):
        t.hull(p["light"], [(side * x, y, z) for x, y, z in (
            (1.6, 9.4, 9), (7.6, .4, 9), (1.6, 7.6, 12.6), (6.6, -.6, 12.6), (1.4, 2, 9), (6, -2, 9), (1.4, 2, 12.4), (5.4, -2, 12.4))])
        t.box(p["dark"], side * 6.4, -6.4, 9, .5, 6, 3.2, bevel=0)
        t.box(p["team"], side * 6.9, -3, 10.2, .6, 4.6, 2, bevel=0)
    t.box(p["dark"], 0, -10.4, 9, 11, 3, .5)
    for x in (-4.6, -1.6, 1.6, 4.6):
        t.rod(p["iron"], (x, -11.8, 9), (x, -11.8, 12.4), .35, segments=6)
    t.box(p["shade"], 0, -10.2, 9.4, 8, 2.2, 2)
    t.box(p["team"], 0, -6, 13, 6, 2.8, .5)
    t.box(p["dark"], 3.4, -4, 13, 2.6, 2.4, 2.4)
    t.box(p["red"], 3.4, -2.7, 13.7, 1.4, .3, 1.1, bevel=0)
    smoke(t, p, 5.6, -7, 12)
    fittings(t, p, 13, x=2.2, y=-1.4, antenna=((-4.6, -8),))
    gun(t, p, 5, 28.5, 10.4, 1.05)
    t.rod(p["iron"], (0, 17, 10.4), (0, 20, 10.4), 1.75)


@vehicle("arjun", "indian", turret=True)
def arjun(v, t, p):
    # Arjun Mk1A: a long heavy hull with explosive brick armour and a tall, square, upright turret.
    tracks(v, p, 31, 19, 7, skirt=2.2, segments=4)
    hull(v, p, 30, 12, nose=6, top=8.8)
    for i in range(5):
        for j in range(2):
            v.box(p["light"], -5 + i * 2.5, 10.4 + j * 2.1, 8 - j * 1.2, 2.1, 1.7, 1.2, rot=(-26, 0, 0), bevel=.2)
    v.box(p["team"], 0, -13, 8.7, 10, 2.4, .5)
    t.wedge(p["hull"], mirrored([(6.4, -10), (7, 5), (4.6, 7)]), 8.8, mirrored([(5.8, -10), (6.4, 4.4), (4, 5.8)]), 15)
    for side in (-1, 1):
        for i in range(3):
            t.box(p["light"], side * 3.4, 6.2 + .1 * i, 9.2 + i * 1.8, 3.4, 1.2, 1.5, rot=(0, 0, side * -14), bevel=.2)
            t.box(p["light"], side * 7, 3 - i * 2.6, 10.2, .9, 2.2, 3.2, bevel=.2)
        t.box(p["team"], side * 6.9, -7, 11, .7, 5, 2.4, bevel=0)
        t.box(p["shade"], side * 4.2, -11.2, 9.6, 4, 2.6, 3.6)
    t.box(p["team"], 0, -7.4, 15, 8, 2.8, .5)
    smoke(t, p, 6.4, -5, 14)
    fittings(t, p, 15, x=3.2, y=-2.4, antenna=((-5, -9), (5, -9)))
    t.rod(p["dark"], (-3.2, -2.6, 17), (-3.2, 3, 17.6), .6)
    t.box(p["glass"], 1.6, 5.4, 13, 2, .6, 1.2, bevel=0)
    gun(t, p, 6.5, 27, 11.6, 1.3)
    t.box(p["dark"], 0, 26.4, 12.6, 1.4, 1.2, 1.2, bevel=0)


@vehicle("type10", "jgsdf", turret=True)
def type_10(v, t, p):
    # Type 10: the smallest and neatest of the tanks; five wheels, modular side boxes, a deep stepped nose.
    tracks(v, p, 26, 17, 5, skirt=3.8, segments=4)
    hull(v, p, 25, 10.5, nose=7)
    v.box(p["team"], 0, -10.8, 8.1, 9, 2.2, .5)
    t.wedge(p["hull"], mirrored([(4.6, -7), (5, 2), (1.8, 7.6)]), 8.2, mirrored([(4.2, -7), (4.4, 1), (1.6, 4.4)]), 13.4)
    for side in (-1, 1):
        # Bolt-on armour boxes with gaps between them.
        for y, l in ((-5, 4.4), (0, 4.4)):
            t.box(p["hull"], side * 6.1, y, 8.8, 2.4, l, 3.8, taper=(.8, .95))
        t.box(p["light"], side * 3.6, 4.4, 9, 1.8, 5.4, 3.4, rot=(0, 0, side * 29))
        t.box(p["team"], side * 7.3, -2.6, 10, .5, 8.4, 1.8, bevel=0)
    t.box(p["shade"], 0, -9, 9, 11, 3.2, 3.2)
    t.box(p["dark"], 0, -10.8, 9.6, 9, .5, 1.8, bevel=0)
    t.box(p["team"], 0, -5.4, 13.4, 6, 2.6, .5)
    smoke(t, p, 5.4, -8, 12)
    fittings(t, p, 13.4, x=-2.4, y=-2.4, antenna=((-4, -9), (4, -9)))
    t.cyl(p["shade"], 2, -1.4, 13.4, 1.5, 2.4)
    t.box(p["white"], 2, -1.2, 15.8, 2.4, 2, 1.8)
    t.box(p["glass"], 2, -.1, 16.1, 1.6, .4, 1.1, bevel=0)
    gun(t, p, 5, 23, 10.4, 1.0)


@vehicle("guarani", "brazil", turret=True, elevation=11)
def guarani(v, t, p):
    # Guarani: three axles, tall flat-sided amphibious body, trim vane on the bow, unmanned autocannon turret.
    wheels_(v, p, (-9, -1, 8.6), 9.2, radius=3.5)
    v.hull(p["hull"], [(x, y, z) for x in (-6.6, 6.6) for y, z in ((-13.6, 4.4), (9, 3.8), (14, 6.6), (8.6, 11), (-13.6, 11.4))])
    v.box(p["light"], 0, 11.4, 7.6, 11, 4.6, .7, rot=(-38, 0, 0))
    for side in (-1, 1):
        v.box(p["lamp"], side * 4.6, 13.6, 6.4, 1.6, .8, 1.1, bevel=0)
        v.box(p["glass"], side * 3, 8.4, 10.6, 3, 1.4, 1, rot=(-30, 0, 0), bevel=0)
        v.box(p["shade"], side * 6.8, -5, 7.4, .7, 12, 2.8)
        v.cyl(p["iron"], side * 5, -13.8, 4.4, 1.2, 1.6)
        v.box(p["team"], side * 7.2, -5, 8, .5, 9, 1.6, bevel=0)
    v.box(p["dark"], 0, -13.8, 5.4, 6.4, .6, 5, bevel=0)
    v.box(p["team"], 0, -11.2, 11.3, 10, 2.8, .5)
    t.cyl(p["shade"], 0, -2.6, 11, 4, 1.4)
    t.wedge(p["hull"], mirrored([(2.6, -6.6), (3.8, -3), (3.2, 1.6)]), 12.4, mirrored([(2, -6), (2.6, -3), (2, .4)]), 16.2)
    t.box(p["shade"], 3.8, -3, 13, 1.8, 4.6, 2.4)
    t.box(p["dark"], -3.6, -2.4, 13, 1.6, 2.6, 2.6)
    t.box(p["glass"], -3.6, -1, 13.6, 1.2, .4, 1.4, bevel=0)
    t.box(p["team"], 0, -3.8, 16.2, 3.6, 3, .5)
    t.rod(p["dark"], (2, -6, 15), (1.6, -7.4, 24), .25, segments=6)
    gun(t, p, 1, 17, 13.8, .7, sleeve=False, brake=True)


@vehicle("brahmos", "indian", turn=122, elevation=14, fires=True, frame=72)
def brahmos(v, t, p):
    # BrahMos launcher: a twelve-wheel truck with three fat canisters, laid flat on the road and raised to fire.
    wheels_(v, p, (-15, -10, -3.4, 1.6, 9, 14), 9, radius=2.7)
    v.box(p["shade"], 0, -.6, 3.6, 10, 37, 2.6)
    cab(v, p, 14, 14, z=4.6, height=8.4, length=7)
    v.box(p["hull"], 0, 7.6, 5.6, 12.6, 4.6, 6.6)
    v.box(p["dark"], 0, 7.6, 12.2, 9, 3, .4, bevel=0)
    for side in (-1, 1):
        v.box(p["hull"], side * 6.8, -7, 5.8, 1.6, 20, 2.2)
        v.box(p["team"], side * 7.7, -7, 6.4, .4, 15, 1.4, bevel=0)
        for y in (-17, 5):
            v.box(p["iron"], side * 8, y, 1.2 if v.b.fire else 4, 2, 2, 5 if v.b.fire else 2.4)
    angle = {0: 5, 1: 56, 2: 30}[v.b.fire] * pi / 180
    at = lambda x, along, up: (x, -16.4 + along * cos(angle) - up * sin(angle), 8 + along * sin(angle) + up * cos(angle))
    tube = material("brahmos-tube", (112, 126, 74), .5, .15, .12, coat=.5)
    for x, up in ((-3.5, 1.8), (3.5, 1.8), (0, 5.4)):
        v.rod(tube, at(x, -1, up), at(x, 24, up), 2.7, segments=16)
        for along in (2, 9, 16):
            v.rod(p["shade"], at(x, along, up), at(x, along + 1, up), 2.95, segments=16)
        spent = v.b.fire == 1 and x == 0
        v.rod(p["dark"] if spent else p["red"], at(x, 24, up), at(x, 24.8, up), 2.4, segments=16)
        if spent:
            # The first round has just left: fire at both ends of its tube.
            v.rod(p["amber"], at(x, 24.8, up), at(x, 30, up), 2.4, r2=.4)
            v.ball(p["white"], *at(x, 26, up), 1.8)
            for k, r in enumerate((3, 2.4, 1.8)):
                v.ball(p["sand"], k * 3.4 - 3.4, -19.4, 2 + k, r)
    v.hull(p["team"], [at(x, along, up) for x in (-1.9, 1.9) for along in (4.4, 8) for up in (7.6, 8.4)], .1)
    if v.b.fire:
        for side in (-1, 1):
            v.rod(p["steel"], (side * 4, -4, 6), at(side * 4, 11, 0), .8)


# ---------------------------------------------------------------- aircraft

@craft("reaper", frame=88, states=FOUR, elevation=9)
def reaper(v, p, m):
    # MQ-9: larger and paler than the common strike drone; a very long wing with upturned tips and a full load.
    paint, dark = skin(m, "us-reaper", (182, 188, 194)), skin(m, "us-reaper-dark", (92, 100, 110))
    fuselage(v, paint, [(-21, 1.2), (-10, 2.3), (6, 2.2), (13, 3.4), (18, 3.1), (22, .7)])
    v.box(dark, 0, -4, 1.6, 2.6, 12, 1.2, taper=(.6, .9))
    wing(v, paint, [(1.4, 3), (38, -1.8), (38, -3.6), (1.4, -4.6)], .2, 1.0)
    wing(v, dark, [(1.6, 3.4), (38, -1.4), (38, -2.2), (1.6, 2.2)], .5, .9)
    wing(v, p["team"], [(27, -.9), (34.6, -2), (34.6, -3.5), (27, -3.8)], 1.3, .4)
    for side in (-1, 1):
        fin(v, paint, side * 38, [(-1.4, 0), (-3, 4.6), (-4.4, 4.6), (-3.8, 0)], lean=side * .25)
        v.hull(paint, [(side * .8, -15, .8), (side * .8, -20.4, .8), (side * 11.6, -20.4, 9.6), (side * 11.6, -23.4, 9.6)], .2)
        v.hull(p["team"], [(side * 8, -18.6, 6.9), (side * 8, -22, 6.9), (side * 11.8, -20.3, 10), (side * 11.8, -23.6, 10)], .1)
        store(v, p, side * 8, -7, length=11, r=1.1, body="iron")
        for x in (13.4, 15.8):
            store(v, p, side * x, -5.4, length=7.6, r=.65)
        store(v, p, side * 21, -5.4, length=7, r=.6)
    fin(v, paint, 0, [(-14, -1), (-18, -6.4), (-20.6, -6.4), (-20, -1)])
    v.ball(p["iron"], 0, 14, -4, 2.1)
    v.ball(p["glass"], 0, 15.4, -4.3, 1.3)
    v.rod(p["iron"], (0, -21, 0), (0, -23, 0), 1.0)
    for a in (0, 120, 240):
        a += v.b.step * 30
        v.rod(p["dark"], (0, -22.6, 0), (cos(a * pi / 180) * 6.8, -22.6, sin(a * pi / 180) * 6.8), .5)
    jet_life(v, p, 38, -2.6, .8, -14, ())


@craft("wingswarm", states=FOUR, elevation=26, bank=(0, -10))
def wing_swarm(v, p, m):
    # A flight of five small jet-powered flying wings that shift about in their formation.
    paint, light = skin(m, "wingswarm", (76, 88, 104)), skin(m, "wingswarm-light", (120, 134, 150))
    step = v.b.step
    for i, (x0, y0, z0, s) in enumerate(((0, 15, 2, 1.12), (-13.6, 3, 0, 1), (13.6, 3, 0, 1),
                                         (-23.4, -12.5, 3, .9), (23.4, -12.5, 3, .9), (0, -11, 5, 1))):
        sway = (step + i * 1.7) * pi / 2
        cx, cy, cz = x0 + sin(sway) * .8, y0 + cos(sway) * 1.1, z0 + sin(sway) * .5
        at = lambda outline: [(cx + x * s, cy + y * s) for x, y in outline]
        right = [(0, 6), (7.4, -3.4), (7.4, -5.2), (3.6, -3), (0, -4.4)]
        v.plate(paint, at(right + [(-x, y) for x, y in right[-2:0:-1]]), cz, 1.0, bevel=.3)
        v.hull(light, [(cx + x * s, cy + y * s, cz + z) for x, y, z in (
            (0, 5, 1), (-1.6, 0, 1), (1.6, 0, 1), (0, -3.8, 1), (0, 1.4, 2.8), (0, -2, 2.4))], .2)
        for side in (-1, 1):
            v.plate(p["team"], at([(side * 3.8, -.4), (side * 7, -3.8), (side * 7, -4.8), (side * 3.8, -2.6)]), cz + 1, .3)
            v.box(p["red" if side < 0 else "green"] if (step + i) % 4 < 2 else p["dark"],
                  cx + side * 7.4 * s, cy - 4.2 * s, cz + .3, .9, 1.2, .8, bevel=0)
        v.ball(p["glass"], cx, cy + 3 * s, cz + 1.4, .9 * s, scale=(1, 1.6, .8))
        v.rod(p["amber"], (cx, cy - 4.2 * s, cz + .8), (cx, cy - (5.4 + (step + i) % 4 * .7) * s, cz + .8), .9, r2=.2)


@craft("tucano", states=FOUR)
def super_tucano(v, p, m):
    # Super Tucano: slim turboprop with straight wings, long two-seat canopy, tall fin and a five-blade propeller.
    paint, dark = skin(m, "tucano", (104, 122, 84)), skin(m, "tucano-dark", (66, 84, 62))
    fuselage(v, paint, [(-21, .7), (-10, 1.7), (0, 2.7), (10, 2.5), (18, 1.6), (20.6, 1.0)])
    v.box(dark, 0, -9, .8, 2.4, 13, 1.4, taper=(.5, .9))
    wing(v, paint, [(1.6, 5.4), (22.4, 1.6), (22.4, -1.6), (1.6, -2.6)], -1.4, 1.0)
    wing(v, dark, [(6, 4.6), (11, 3.7), (11, -2.1), (6, -2.4)], -.5, .35)
    wing(v, p["team"], [(15.6, 2.8), (20.6, 1.9), (20.6, -1.5), (15.6, -1.8)], -.4, .4)
    wing(v, paint, [(.8, -16.4), (8.6, -18.2), (8.6, -20.6), (.8, -20.8)], .4, .7)
    fin(v, paint, 0, [(-12, 1), (-18, 9.6), (-21.6, 9.6), (-20.8, .6)])
    fin(v, p["team"], 0, [(-16.4, 6.6), (-18, 9.8), (-21.7, 9.8), (-21.4, 6.6)], thick=1.1)
    canopy(v, p, 3.4, 2.6, 1.9, 3.2)
    v.box(paint, 0, 3.6, 3.2, 3.2, .7, 1.4, bevel=0)
    for side in (-1, 1):
        v.rod(p["iron"], (side * 1.8, 14, .4), (side * 2.6, 11.4, .2), .7)
        v.rod(p["dark"], (side * 6.2, 3, -1), (side * 6.2, 7.4, -1), .45)
        store(v, p, side * 9, -3, z=-2.6, length=8, r=1.1, body="iron")
        store(v, p, side * 14, -2.4, z=-2.2, length=6.4, r=.7)
    v.rod(p["white"], (0, 20.4, 0), (0, 23.6, 0), 1.3, r2=.3)
    for k in range(5):
        a = (k * 72 + v.b.step * 18) * pi / 180
        v.rod(p["dark"], (0, 21.4, 0), (cos(a) * 6.8, 21.4, sin(a) * 6.8), .5, r2=.4)
        v.ball(p["amber"], cos(a) * 6.8, 21.4, sin(a) * 6.8, .5)
    jet_life(v, p, 22.4, 0, -.6, -21, ())


@craft("chinook", frame=80, elevation=8, states=SPIN)
def chinook(v, p, m):
    # CH-47F: a much longer and fatter body than the light transport, full-length side tanks, square windows,
    # twin engines on the tall rear pylon and a loading ramp. The two wide rotors are overlays.
    paint, dark = skin(m, "ch47", (120, 108, 78)), skin(m, "ch47-dark", (78, 72, 54))
    v.hull(paint, [(x, y, z) for x in (-5.4, 5.4) for y, z in ((-22, -2), (-25, 4), (-21, 7), (17, 7), (24, 2), (22, -3), (-17, -4))])
    v.hull(paint, [(x, y, z) for x in (-3.6, 3.6) for y, z in ((17, 6.4), (27.6, 1), (27, -1.6), (18, -3))])
    v.box(p["glass"], 0, 21.6, 1.6, 8.4, 2.6, 3.2, rot=(38, 0, 0), bevel=.6)
    v.box(p["dark"], 0, 27.2, -.8, 2.6, 1.2, 1.4)
    v.box(dark, 0, -24, -3, 8.6, 1.4, 6, rot=(-24, 0, 0))
    for side in (-1, 1):
        v.box(dark, side * 6.6, -1, -4, 3, 32, 4, taper=(.7, .94))
        v.box(p["team"], side * 8, -1, -2.6, .5, 12, 1.8, bevel=0)
        for y in (-12, -6, 0, 6, 12):
            v.box(p["glass"], side * 5.5, y, 2.4, .3, 2.6, 2.4, bevel=0)
        v.rod(p["iron"], (side * 6, -23, 9), (side * 6, -14, 9), 2.4)
        v.rod(p["dark"], (side * 6, -14, 9), (side * 6, -13, 9), 1.9)
        nozzle(v, p, side * 6, -23, 9, 1.8)
        for y in (-15, 13):
            v.rod(p["rubber"], (side * 5, y, -5.8), (side * 7.4, y, -5.8), 1.9)
        lit = v.b.step == (side > 0)
        v.box(p["green" if side > 0 else "red"] if lit else p["dark"], side * 8.2, 12, -1.6, .8, 1.4, 1.2, bevel=0)
    v.hull(paint, [(x, y, z) for x in (-2.6, 2.6) for y, z in ((-25, 5), (-22.6, 16), (-17, 16), (-11, 6))])
    v.hull(paint, [(x, y, z) for x in (-2.6, 2.6) for y, z in ((21, 5.4), (18.6, 10.4), (13.6, 10.4), (10, 6))])
    v.box(p["team"], 0, 0, 7, 7.4, 10, .5)
    v.box(dark, 0, -8.6, 7, 3, 5, .8)
    v.box(p["red"] if v.b.step else p["dark"], 0, 6.8, 7.2, 1.4, 1.4, 1, bevel=0)
    rotor(v, p, 16, 12.4)
    rotor(v, p, -20, 18)


# ---------------------------------------------------------------- ships

@warship("aegis", frame=96, turn=122, elevation=12)
def aegis_destroyer(v, p, m):
    # Aegis destroyer: long flared hull, one tall slab bridge with octagonal radar faces, two raked funnels,
    # rows of launch hatches, a tripod mast and a helicopter deck with hangar. The bow gun is its own sheet.
    paint, dark = skin(m, "aegis", (152, 158, 164), None), skin(m, "aegis-deck", (112, 76, 70))
    pale = skin(m, "aegis-pale", (206, 210, 210), None)
    hull_boat(v, paint, 84, 9.6, 0, 6.4)
    v.plate(dark, [(-8.6, -41), (8.6, -41), (8.6, 29), (0, 40), (-8.6, 29)], 6.4, .6)
    # The bridge block with radar faces on its slanted corners.
    v.wedge(paint, mirrored([(7.4, 2), (7.4, 12), (4, 17)]), 6.8, mirrored([(5.4, 3), (5.4, 10.6), (3, 14)]), 18)
    v.box(p["glass"], 0, 14.2, 15.4, 6.4, .7, 1.5, rot=(8, 0, 0), bevel=0)
    for side in (-1, 1):
        v.rod(pale, (side * 5.4, 13.6, 11.6), (side * 6.1, 14.4, 11.3), 2.5, segments=8)
        v.rod(pale, (side * 6.2, 4.4, 12), (side * 7, 4.2, 11.7), 2.5, segments=8)
        v.box(p["team"], side * 7, 8.4, 9, .5, 5, 2, rot=(0, -side * 12, 0), bevel=0)
        v.box(p["dark"], side * 6.6, -10, 7, 2, 6, 1.8)
        v.rod(p["white"], (side * 5, -3.6, 8.6), (side * 7.6, -1.6, 9.4), 1.0)
    v.rod(p["steel"], (0, 5, 18), (0, 3, 33), 1.0)
    for side in (-1, 1):
        v.rod(p["steel"], (side * 3, 3, 18), (0, 3.4, 27), .6)
    v.rod(p["steel"], (-5.4, 3.6, 26), (5.4, 3.6, 26), .55)
    v.ball(p["white"], 0, 3, 33.6, 1.4)
    radar(v, p, 0, 6.6, 22.6, 9)
    # Two funnels.
    for y in (-3, -15):
        v.wedge(paint, mirrored([(4, y - 3.6), (4, y + 3.6)]), 6.8, mirrored([(2.8, y - 3.6), (2.8, y + 1.6)]), 15.6)
        v.box(p["dark"], 0, y - 1.1, 15.6, 5, 4.4, .8)
        v.box(p["team"], 0, y + 2.4, 11, 6, .5, 1.8, rot=(12, 0, 0), bevel=0)
        for k in range(2):
            u = (v.b.step + k * 2) % 4
            v.ball(p["grey"], 0, y - 2 - u * 1.2, 17 + u * 1.2, 1.2 + u * .25)
    v.wedge(paint, mirrored([(7, -27), (7, -20)]), 6.8, mirrored([(5.8, -26.6), (5.8, -21)]), 13)
    radar(v, p, 0, -23, 15.6, 6, turn=90)
    v.box(p["dark"], 0, -27.2, 7.4, 8, .5, 4.4, bevel=0)
    # Launch cells fore and aft.
    for y0, rows in ((19, 3), (-19.6, 1)):
        for j in range(rows):
            for x in (-3.6, -1.2, 1.2, 3.6):
                v.box(p["iron"], x, y0 + j * 2.4, 7 if y0 > 0 else 13, 1.8, 1.8, .5, bevel=0)
    # Helicopter deck.
    v.plate(p["white"], [(-5.4, -33.4), (5.4, -33.4), (5.4, -34), (-5.4, -34)], 7, .2, bevel=0)
    v.plate(p["white"], [(-.4, -29), (.4, -29), (.4, -39.4), (-.4, -39.4)], 7, .2, bevel=0)
    v.plate(p["team"], [(-5, -39.8), (5, -39.8), (5, -36.6), (-5, -36.6)], 7, .3)
    v.cyl(p["iron"], 0, 29.4, 6.8, 3.6, .8)
    v.box(p["lamp"], 0, 3.2, 29, 1.2, 1.2, 1.2 if v.b.step % 2 else .2, bevel=0)
    flag(v, p, 0, -40.6, 12)


@craft("aegisturret", **TURRET)
def aegis_gun(v, p, m):
    # Faceted 127 mm mount: a single long barrel in an angular stealth shield.
    paint = skin(m, "aegis-gun", (168, 174, 178))
    v.wedge(paint, mirrored([(3.8, -4.6), (4.4, 0), (2, 5)]), 7, mirrored([(2.4, -3.8), (2.6, -.6), (1, 2)]), 12)
    v.box(p["team"], 0, -1.8, 12, 3.2, 3, .5)
    v.rod(paint, (0, 3, 9.6), (0, 8, 10.2), 1.2)
    v.rod(p["iron"], (0, 8, 10.2), (0, 16, 11.2), .75)
    v.rod(p["dark"], (0, 15.4, 11.1), (0, 17, 11.3), 1.0)
