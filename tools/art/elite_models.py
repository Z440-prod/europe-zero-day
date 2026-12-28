"""The national defences and elite units (elite.py renders them). Everything large and seen from above is in the
player's colour; the service camouflage stays on the sides, the add-on armour and the weapons.
"""
from math import cos, pi, sin, tau

import models  # noqa: F401  (first: it imports the modules below, which import it)
from aircraft import FOUR, SPIN, canopy, craft, fin, fuselage, jet_life, nozzle, pods, rotor, skin, store, tail_rotor, wing
from buildings import blink, fan, house, pad, phase, radar, working
from kit import mirrored
from vehicles import cab, fittings, gun, hull, smoke, tracks, vehicle, wheels_


def tilted(y0, z0, slope):
    """Points of a barrel or launcher frame that rises by slope from a pivot at (y0, z0)."""
    return lambda x, y, z: (x, y0 + y - z * slope * .5, z0 + z + y * slope)


def slab(v, mat, at, xs, ys, zs, bevel=.25):
    return v.hull(mat, [at(x, y, z) for x in xs for y in ys for z in zs], bevel)


def deck(v, p, length, width, top=8.2, nose=6.0):
    """The player's colour on the rear deck and the glacis of a tank hull."""
    front = length / 2
    v.box(p["team"], 0, -front + 5.4, top - .1, width - .6, 6.6, .5, bevel=.1)
    v.hull(p["team"], [(x, y, z) for x in (-width * .3, width * .3)
                       for y, z in ((front - nose + .4, top - .2), (front - nose + .4, top + .5), (front - .2, 5.7), (front - .2, 6.2))], .1)
    for side in (-1, 1):
        v.box(p["dark"], side * (width / 2 - 2.6), -front + 5.6, top + .4, 2.4, 3.6, .3, bevel=0)


def skirts(v, p, length, width, deck_z=6.2, share=.52):
    """Fender tops in the player's colour, seen beside the turret at every heading."""
    for side in (-1, 1):
        v.box(p["team"], side * (width / 2 - 1.4), length * (.5 - share / 2) - 1.5, deck_z, 3.3, length * share, .45, bevel=0)


# Tanks.

@vehicle("ezleclerc", "desert", turret=True, turn=142, elevation=8, backdrop="dusk")
def leclerc(v, t, p):
    # Leclerc XLR: short hull, flat compact turret stepped at the rear, square armour boxes, remote gun on the roof.
    tracks(v, p, 27, 18, 6, skirt=3.6, segments=6)
    hull(v, p, 26, 11, nose=6)
    deck(v, p, 26, 11)
    skirts(v, p, 27, 18)
    for y in (-11.4, -8.8):
        v.rod(p["light"], (-7.4, y - 3.4, 6.4), (7.4, y - 3.4, 6.4), 1.1)
    t.wedge(p["team"], mirrored([(5.6, -8), (6.2, 1), (4.6, 6.4)]), 8.2, mirrored([(5.2, -8), (5.6, .4), (3.6, 4.8)]), 12.4)
    for side in (-1, 1):
        for y in (-5.4, -1.4, 2.6):
            t.box(p["hull"], side * 6.6, y, 8.8, 1.9, 3.6, 3.2)
    t.box(p["hull"], 0, -10.2, 8.9, 12, 4.4, 2.9)
    t.box(p["dark"], 0, -10.2, 11.8, 9, 2.6, .3, bevel=0)
    t.box(p["light"], -2.6, -4, 12.4, 3, 3, 2.2)
    t.rod(p["dark"], (-2.6, -4, 14.4), (-2.6, 2.4, 14.8), .5)
    t.box(p["shade"], 2.8, .6, 12.4, 2.4, 2.6, 2.6)
    t.box(p["glass"], 2.8, 2, 13, 1.8, .4, 1.4, bevel=0)
    for x in (-5, 5):
        t.rod(p["dark"], (x, -11, 11), (x * 1.1, -12.6, 20), .25, segments=6)
    gun(t, p, 5.6, 26, 10.4, 1.05)


@vehicle("ezpanther", "nato", turret=True, turn=118, elevation=7, backdrop="forest")
def panther(v, t, p):
    # KF51 Panther: the widest turret, all facets, a 130 mm gun beyond every other and a launcher of loitering drones.
    tracks(v, p, 30, 18.5, 7, skirt=4.2, segments=3)
    hull(v, p, 29, 11.5, nose=8)
    deck(v, p, 29, 11.5, nose=8)
    skirts(v, p, 30, 18.5)
    t.wedge(p["hull"], mirrored([(6.4, -12), (9.2, -5), (8.4, 1), (2.6, 8.4)]), 8.4,
            mirrored([(5.6, -11.4), (7.6, -5), (6.4, 0), (1.8, 5)]), 12.6)
    t.wedge(p["team"], mirrored([(5.4, -11), (7.4, -5), (6.2, -.2), (1.6, 4.6)]), 12.4,
            mirrored([(4.8, -10.4), (6.8, -5), (5.4, -.8), (1.4, 3.4)]), 13.3)
    for side in (-1, 1):
        t.hull(p["team"], [(side * x, y, z) for x, y, z in ((9.4, -4.6, 9), (8.7, 1, 9), (7.9, -4.6, 12.2), (6.9, 0, 12.2), (9.6, -4.6, 9.8))], .1)
        t.box(p["dark"], side * 5.6, 3.7, 9.6, 1.0, 1.6, 1.6, rot=(0, 0, side * 40), bevel=0)
    # Four launch cells behind the commander.
    t.box(p["shade"], 3.4, -8.2, 13, 5.2, 5.2, 1.8)
    for x in (2.2, 4.6):
        for y in (-9.4, -7):
            t.box(p["amber"], x, y, 14.8, 1.5, 1.5, .25, bevel=0)
    t.cyl(p["shade"], -3, -6, 13, 2, 1.4)
    t.box(p["shade"], -3, -.8, 13.2, 2.4, 2.4, 2.2)
    t.box(p["glass"], -3, .5, 13.7, 1.8, .4, 1.3, bevel=0)
    t.rod(p["dark"], (-5, -10, 12.4), (-6, -11.6, 21), .25, segments=6)
    gun(t, p, 6.4, 31, 10.6, 1.35)


@vehicle("ezariete", "italian", turret=True, turn=215, elevation=10, backdrop="city")
def ariete(v, t, p):
    # Ariete C2: long knife-edged turret with vertical sides, plain full-length skirts, basket at the back.
    tracks(v, p, 29, 17.6, 7, skirt=4.8, segments=2)
    hull(v, p, 28, 11, nose=9)
    deck(v, p, 28, 11, nose=9)
    skirts(v, p, 29, 17.6)
    t.wedge(p["team"], mirrored([(5.2, -9), (6.2, -1)]) + [(-1.6, 9.6), (1.6, 9.6)], 8.2,
            mirrored([(4.8, -9), (5.2, -1.6)]) + [(-1.2, 5.6), (1.2, 5.6)], 12.8)
    for side in (-1, 1):
        t.hull(p["hull"], [(side * x, y, z) for x, y in ((6.9, -1), (2.4, 9.8), (5.7, -1.4), (1.8, 8.4)) for z in (8.4, 11.6)], .2)
        t.rod(p["shade"], (side * 5.6, -9, 10), (side * 5.6, -14, 10), .5)
        t.rod(p["shade"], (side * 5.6, -9, 12), (side * 5.6, -14, 12), .4)
    t.rod(p["shade"], (-5.6, -14, 11.8), (5.6, -14, 11.8), .5)
    t.box(p["sand"], -1.6, -11.6, 9.4, 6.4, 3.8, 2.6, bevel=.9)
    t.box(p["hull"], 3.6, -11.4, 9.2, 3, 3.4, 2.2)
    fittings(t, p, 12.8, x=2.6, y=-3.6, antenna=((4, -8), (-4, -8)))
    t.rod(p["dark"], (-2.6, -3, 15), (-2.6, 2.4, 15.2), .5)
    smoke(t, p, 6, -5, 11.6)
    gun(t, p, 7, 27, 10.4, 1.0)


@vehicle("ezleo2e", "desert", turret=True, turn=128, elevation=14, backdrop="field")
def leopard_2e(v, t, p):
    # Leopard 2E: arrowhead front standing clear of the turret, armoured roof slab, tall sight, cages with kit behind.
    tracks(v, p, 29, 18.5, 7, skirt=3.4, segments=7)
    hull(v, p, 28, 11.5, nose=8)
    deck(v, p, 28, 11.5, nose=8)
    skirts(v, p, 29, 18.5)
    t.wedge(p["hull"], mirrored([(6.2, -8.6), (6.6, 1)]), 8.2, mirrored([(5.8, -8.6), (6, .6)]), 12.4)
    for side in (-1, 1):
        t.hull(p["light"], [(side * x, y, z) for x, y in ((8.4, -2), (7, -2), (1.6, 11), (1.6, 7)) for z in (8.8, 11.4)]
               + [(side * 7, -1.6, 12.4), (side * 2, 7, 12.4)], .15)
        for y in (-13.4, -9.4):
            t.rod(p["dark"], (side * 6.6, y, 9), (side * 6.6, y, 12.4), .3, segments=6)
        t.rod(p["dark"], (side * 6.6, -9.4, 12.2), (side * 6.6, -13.4, 12.2), .35, segments=6)
        t.box(p["sand"], side * 3.4, -11.4, 9, 5, 3.4, 2.6, bevel=.9)
    t.rod(p["dark"], (-6.6, -13.4, 12.2), (6.6, -13.4, 12.2), .35, segments=6)
    t.box(p["team"], 0, -3.6, 12.3, 11.4, 9.6, .9, bevel=.2)
    t.hull(p["team"], [(x, y, z) for x, y in ((-5, 1), (5, 1), (-1.4, 7.2), (1.4, 7.2)) for z in (12, 12.7)], .1)
    t.cyl(p["shade"], 3, -5, 13.2, 1.9, 1.2)
    t.cyl(p["dark"], -2.8, -3.8, 13.2, 1.0, 3.4)
    t.box(p["shade"], -2.8, -3.8, 16.4, 2.8, 2.6, 2.2)
    t.box(p["glass"], -2.8, -2.4, 16.8, 1.8, .4, 1.3, bevel=0)
    gun(t, p, 6.6, 30, 10.2, 1.05)


@vehicle("ezk2", "polish", turret=True, turn=222, elevation=8, backdrop="field")
def k2(v, t, p):
    # K2: low hull with reactive bricks along the skirts, flat hexagonal turret with radar panels at its corners.
    tracks(v, p, 28, 18.5, 6, skirt=4, segments=9)
    hull(v, p, 27, 11.5, nose=8, top=7.6)
    deck(v, p, 27, 11.5, top=7.6, nose=8)
    skirts(v, p, 28, 18.5)
    t.wedge(p["team"], mirrored([(5.4, -11), (7.8, -3), (6.6, 2), (2.8, 7)]), 7.8,
            mirrored([(4.8, -10.6), (6.4, -3), (5.2, 1), (2, 5)]), 11.4)
    for side in (-1, 1):
        for i in range(4):
            t.box(p["hull"], side * (7.6 - abs(i - 1.6) * .35), -8 + i * 2.7, 8.4, 1.6, 2.4, 2.4, rot=(0, 0, side * (14 - i * 9)))
        t.box(p["white"], side * 4.9, 3.4, 9.6, 2.2, .5, 1.6, rot=(0, 0, -side * 42), bevel=0)
        t.box(p["white"], side * 5.1, -10.4, 9.4, 2.2, .5, 1.6, rot=(0, 0, side * 30), bevel=0)
        t.box(p["shade"], side * 3, -7.6, 11.4, 3.4, 3.8, .8)
    t.cyl(p["shade"], 2.8, -2.8, 11.4, 1.9, 1.1)
    t.rod(p["dark"], (2.8, -2, 13), (2.8, 3.4, 13.2), .5)
    t.box(p["shade"], -2.8, -1, 11.4, 2.6, 2.6, 2.8)
    t.box(p["glass"], -2.8, .4, 12.2, 1.8, .4, 1.4, bevel=0)
    t.rod(p["dark"], (0, -9.6, 11), (0, -10.6, 20.4), .3, segments=6)
    t.ball(p["dark"], 0, -10.6, 20.6, .6)
    gun(t, p, 6, 28.6, 9.6, 1.05)


@vehicle("ezarmata", "soviet", turret=True, turn=110, elevation=12, backdrop="dusk")
def armata(v, t, p):
    # T-14: the longest hull with a crew capsule in the bow, and a narrow, tall uncrewed turret.
    tracks(v, p, 32, 18.5, 7, skirt=4.4, segments=4)
    hull(v, p, 31, 11.5, nose=6)
    deck(v, p, 31, 11.5, nose=6)
    skirts(v, p, 32, 18.5, share=.4)
    for side in (-1, 1):
        v.cyl(p["shade"], side * 2.8, 8.4, 8.5, 1.9, .7)
        v.box(p["glass"], side * 2.8, 10.6, 8.2, 2, .5, .9, bevel=0)
        for i in range(4):
            v.rod(p["dark"], (side * 9.2, -14 + i * 1.6, 2), (side * 9.2, -14 + i * 1.6, 6), .3, segments=6)
    t.cyl(p["shade"], 0, -2, 8, 6.6, 1.2)
    t.wedge(p["team"], mirrored([(3.6, -10), (5.6, -4), (4.8, 1), (1.8, 5)]), 9,
            mirrored([(2.2, -9), (3, -5), (2.8, -1), (1.2, 2.4)]), 16)
    for side in (-1, 1):
        t.hull(p["hull"], [(side * x, y, z) for x, y, z in ((6.8, -6, 9), (6.6, -1, 9), (3.4, 4.6, 9), (4.6, -6, 13), (4.4, -1.4, 13), (2.6, 3, 12.4))], .15)
        for i in range(3):
            t.rod(p["dark"], (side * 5.6, -3.4 + i * 2, 9.4), (side * 7.6, -1.8 + i * 2.2, 9.6), .7)
    t.box(p["shade"], 0, -10.6, 9.6, 6, 2.4, 4)
    t.box(p["shade"], 1.2, -5, 16, 3, 3, 1.8)
    t.rod(p["dark"], (1.2, -4, 17.4), (1.2, 2, 17.8), .5)
    t.box(p["glass"], -1.7, -.6, 14.8, 1.4, .5, 1.6, bevel=0)
    t.rod(p["dark"], (-1.4, -7.6, 15), (-1.8, -9, 25), .3, segments=6)
    gun(t, p, 4, 29, 11.4, 1.1)


@vehicle("ezstrv122", "nordic", turret=True, turn=205, elevation=9, backdrop="forest")
def strv122(v, t, p):
    # Strv 122: Leopard hull with a slab of extra bow armour, blunt wedge cheeks, heat-camouflage blankets and spruce.
    tracks(v, p, 29.6, 19, 7, skirt=4.6, segments=4)
    hull(v, p, 28, 11.5, nose=7)
    deck(v, p, 28, 11.5, nose=7)
    skirts(v, p, 29.6, 19)
    v.box(p["hull"], 0, 12.6, 5.6, 14, 4, 1.6, rot=(-24, 0, 0))
    t.wedge(p["team"], mirrored([(6.2, -10), (6.8, 1)]), 8.2, mirrored([(5.8, -9.6), (6, .6)]), 13)
    for side in (-1, 1):
        # Cheeks end bluntly on both sides of the gun.
        t.hull(p["hull"], [(side * x, y, z) for x, y, z in (
            (8.2, -3, 8.6), (7.6, 1, 8.6), (6, 7.4, 9.6), (2, 8.6, 9.6), (2, 1, 8.6), (7.4, -3, 12.8), (6.6, 1, 12.8), (2, 3, 12.8))], .2)
        t.hull(p["team"], [(side * x, y, z) for x, y, z in (
            (7, 1.4, 12.2), (5.4, 6.2, 10.7), (2.6, 7, 10.7), (2.6, 3, 12.7), (6, 1.4, 13.1), (2.6, 3, 13.1), (5.2, 5.8, 11.4))], .1)
        t.box(p["dark"], side * 4.4, -7.6, 13, 2.4, 2.4, .6, rot=(0, 0, side * 12))
        t.box(p["shade"], side * 7, -6.6, 9.2, 1.6, 5.4, 2.8)
        t.box(p["team"], side * 7, -6.6, 12, 1.5, 4.8, .5, bevel=0)
    t.box(p["shade"], 0, -11.6, 9.2, 11, 2.6, 2.8)
    t.box(p["team"], 0, -11.6, 12, 9, 2, .4, bevel=0)
    for i, (x, y) in enumerate(((-6.6, -11), (6.4, -11.4), (-7.6, -4.8), (5.4, -9.6))):
        t.ball(p["shade"], x, y, 12, 1.5, scale=(1.4, 1, .7))
    fittings(t, p, 13, x=2.8, y=-2.4, antenna=((-5, -9),))
    t.cyl(p["dark"], 0, -5.4, 13, 1.0, 2.6)
    t.box(p["shade"], 0, -5.4, 15.4, 2.6, 2.6, 2)
    gun(t, p, 6, 27, 10.6, 1.1)


@vehicle("ezneptune", "olive", turn=122, elevation=13, fires=True)
def neptune(v, t, p):
    # Neptune: long 8x8 truck with four fat round canisters raised over the tail.
    wheels_(v, p, (-11.4, -5.6, 5.4, 11.2), 9.2, radius=3.0)
    v.box(p["shade"], 0, -.6, 3.6, 9.4, 31, 2.4)
    cab(v, p, 12, 13.6, height=8.6, length=7.6)
    v.box(p["team"], 0, 12, 13.1, 11.4, 5.4, .6)
    v.box(p["hull"], 0, 5.6, 5.8, 13, 4.4, 5)
    v.box(p["team"], 0, 5.6, 10.8, 12, 3.8, .5)
    v.box(p["team"], 0, -6, 5.8, 14.6, 18.4, .8)
    for side in (-1, 1):
        v.box(p["team"], side * 7.4, -6, 4.8, .7, 18, 2.4, bevel=0)
        v.box(p["dark"], side * 7.6, -15, 0, 1.6, 2.4, 5)
    v.cyl(p["shade"], 0, -9, 6.4, 3.6, 2.6)
    at = tilted(-6.6, 13.6, .36)
    slab(v, p["shade"], at, (-6, 6), (-7.6, 5.6), (-3.6, -2.6))
    for i, x in enumerate((-3.2, 3.2)):
        for j, z in enumerate((0, 5.6)):
            v.rod(p["hull"], at(x, -10.6, z), at(x, 10.6, z), 2.75, segments=16)
            for y in (-7.4, 0, 6.6):
                v.rod(p["team"], at(x, y, z), at(x, y + 2.6, z), 2.98, segments=16)
            v.rod(p["dark"], at(x, 10.4, z), at(x, 11, z), 2.4, segments=16)
            if v.b.fire == 0 or (v.b.fire == 2 and i == 0):
                v.rod(p["white"], at(x, 10.8, z), at(x, 12.4, z), 1.7, r2=.5, segments=12)


# Aircraft.

@craft("ezapache", elevation=6, states=SPIN)
def apache(v, p, m):
    # AH-64E: stepped tandem cockpit, mast radar, square engine boxes, four loaded pylons.
    paint = skin(m, "apache-uk", (92, 100, 72))
    own = p["team"]
    fuselage(v, paint, [(-24, .9), (-9, 1.6), (-5, 3.3), (3, 3.2), (10, 2.3), (15.6, 1.0)])
    v.hull(own, [(x, y, z) for x, y, z in ((-1.4, -21, 1), (1.4, -21, 1), (-1.9, -9, 1.6), (1.9, -9, 1.6), (0, -21, 1.7), (0, -9, 2.4))], .1)
    v.hull(paint, [(x, y, z) for x in (-2.6, 2.6) for y, z in ((-7, -2.8), (13, -2.4), (13, -.8), (-7, -.6))], .3)
    for y, z, r in ((2.8, 3.2, 2.4), (8.2, 1.8, 2.2)):
        v.ball(p["glass"], 0, y, z, r, scale=(.9, 1.35, .95))
        v.box(paint, 0, y - 1.6, z + 1.1, 3.6, .5, 1.0, bevel=0)
    fin(v, own, 0, [(-18, 0), (-23.4, 9.6), (-26, 9.6), (-24, -.5)], thick=1.1)
    v.plate(own, [(-7, -21), (7, -21), (7, -23.8), (-7, -23.8)], .2, .7)
    tail_rotor(v, p, 1.4, -24, 6.6)
    for side in (-1, 1):
        v.box(paint, side * 4, -3, 1.2, 3.8, 9.4, 3.4, taper=(.8, .8))
        v.box(own, side * 4, -3, 4.5, 2.6, 7, .4, bevel=0)
        nozzle(v, p, side * 4.4, -7.6, 3, 1.3)
        v.box(paint, side * 2.8, 7, -1.8, 1.6, 9, 2.2)
        v.plate(paint, [(side * 2, 2.4), (side * 13, 1.2), (side * 13, -2.2), (side * 2, -3)], -.8, 1.1)
        v.plate(own, [(side * 7, 1.9), (side * 13, 1.2), (side * 13, -2.2), (side * 7, -2.6)], .3, .3)
        pods(v, p, side * 7.6, -3.6, -2.8, 1.7, 7)
        for dx in (-.9, .9):
            for dz in (-1.9, -3.5):
                v.rod(p["iron"], (side * 11.6 + dx, -3, dz), (side * 11.6 + dx, 3, dz), .7)
        v.rod(p["dark"], (side * 3.4, 4, -2), (side * 4.6, 5.6, -6), .5)
        v.rod(p["rubber"], (side * 4.2, 5.6, -6.2), (side * 5.4, 5.6, -6.2), 1.5)
    v.ball(p["iron"], 0, 15.6, -.6, 1.7)
    v.ball(p["glass"], 0, 16.6, -.4, 1.0)
    v.ball(p["iron"], 0, 11, -3.2, 1.4)
    v.rod(p["dark"], (0, 11, -3.4), (0, 18.6, -3.8), .55)
    v.cyl(p["iron"], 0, -1, 5.8, 1.1, 4.4)
    v.cyl(p["steel"], 0, -1, 8, 1.4, .9)
    v.ball(p["white"], 0, -1, 11.4, 2.5, scale=(1, 1, .62))


@craft("ezkizilelma", states=FOUR, turn=140, elevation=16)
def kizilelma(v, p, m):
    # Kizilelma: an uncrewed jet, so a smooth humped back instead of a canopy; canards, cropped delta, canted fins.
    paint = skin(m, "kizilelma", (74, 80, 88))
    own = p["team"]
    v.hull(paint, [(0, 23, 0), (-3.6, 9, 0), (3.6, 9, 0), (-5, -14, 0), (5, -14, 0), (0, 14, -2.2), (-2.6, -13, -2), (2.6, -13, -2)])
    v.hull(own, [(0, 22, .2), (-3.4, 9, .4), (3.4, 9, .4), (-4.6, -13.4, .4), (4.6, -13.4, .4), (0, 11, 2.8), (-2, 2, 3.8),
                 (2, 2, 3.8), (-2.2, -12.6, 2.6), (2.2, -12.6, 2.6)])
    v.ball(p["glass"], 0, 15.4, -1.8, 1.4)
    v.box(p["dark"], 0, 2.4, 3.2, 3.4, 5, 1.1, taper=(.7, .7))
    wing(v, paint, [(3.6, 3), (17.4, -9.6), (17.4, -13), (4.4, -13)], -.3, .8)
    wing(v, own, [(11, -5.2), (16, -9.6), (16, -12), (11, -12)], .4, .3)
    for side in (-1, 1):
        v.plate(paint, [(side * 2.6, 12.4), (side * 9.6, 6.6), (side * 9.6, 4.8), (side * 3, 7.4)], .6, .7)
        v.plate(p["red"], [(side * 8, 7.8), (side * 9.6, 6.6), (side * 9.6, 4.8), (side * 8, 5.6)], 1.2, .2)
        fin(v, own, side * 4, [(-7, 1), (-14, 9.6), (-17.6, 9.6), (-16, 1)], lean=side * .5, thick=.9)
        store(v, p, side * 9.4, -8, z=-1.4, length=11, r=.75)
        store(v, p, side * 13.4, -10.4, z=-1.0, length=9, r=.6)
    v.b.torus(p["iron"], 2.0 / 24, .6 / 24, (0, -14.6 / 24, .4 / 24), rot=(90, 0, 0))
    nozzle(v, p, 0, -14, .4, 2.0)
    jet_life(v, p, 17.2, -11.4, .4, -16, (0,), 1.8)


# Defences: 48 pixel frames stand on one cell, 64 pixel frames on two by two.

def footing(v, p, r=11.4):
    """A one-cell concrete ring whose top plates carry the player's colour."""
    v.cyl(p["concrete"], 0, 0, 0, r, 3.4, r2=r - 1, segments=8, smooth=False)
    for i in range(8):
        a = tau * (i + .5) / 8
        v.box(p["team"], cos(a) * (r - 2.2), sin(a) * (r - 2.2), 3.2, 5.6, 3.2, .9, rot=(0, 0, a * 180 / pi + 90), bevel=.15)
    v.cyl(p["iron"], 0, 0, 3.4, r - 4.6, 2.2)
    for i in range(4):
        a = tau * (i + .5) / 4
        blink(v, p, cos(a) * (r - .9), sin(a) * (r - .9), 4.4, .8, offset=i * 2, every=8, colour="amber")


def platform(v, p, w=46, l=45):
    """A two-by-two pad with painted aprons in the player's colour."""
    pad(v, p, w, l)
    for x in (-1, 1):
        for y in (-1, 1):
            v.box(p["team"], x * (w / 2 - 5), y * (l / 2 - 5), 1.6, 8, 8, .7, bevel=.2)
        v.box(p["team"], x * (w / 2 - 2), 0, 1.6, 2.6, l - 22, 1.2, bevel=.2)
    v.box(p["team"], 0, -l / 2 + 2, 1.6, w - 22, 2.6, 1.2, bevel=.2)


@house("ezskysabre", append=True, turn=40, elevation=17)
def sky_sabre(v, t, p, m):
    # Sky Sabre: a tall upright block of eight slim canisters, with the mast radar on its own cabin.
    platform(v, p)
    v.cyl(p["iron"], 0, -1, 1.6, 10, 3.4)
    v.box(p["grey"], -15, 14, 1.6, 10, 9, 7)
    v.box(p["team"], -15, 14, 8.6, 9, 8, .8)
    v.rod(p["steel"], (-15, 14, 9), (-15, 14, 21), .9)
    radar(v, p, -15, 14, 24, 11)
    v.box(p["grey"], 15, 15, 1.6, 9, 7, 6)
    fan(v, p, 15, 15, 7.8, 2.6)
    blink(v, p, 15, -17, 3.6, 1.2)
    paint = m("sabre", (112, 120, 84), .6, camo=((74, 84, 56),), scale=3)
    t.box(p["iron"], 0, -1, 5, 13, 11, 3.6)
    at = tilted(-3, 16, 1.1)
    slab(t, paint, at, (-8.4, 8.4), (-7, -5), (-3.6, 3.6))
    for x in (-6.3, -2.1, 2.1, 6.3):
        for z in (-1.8, 1.9):
            slab(t, p["team"] if z > 0 else paint, at, (x - 1.85, x + 1.85), (-6, 9), (z - 1.7, z + 1.7))
            slab(t, p["dark"], at, (x - 1.4, x + 1.4), (9, 9.5), (z - 1.3, z + 1.3), 0)
            t.ball(p["white"], *at(x, 9.8, z), 1.05)
    for side in (-1, 1):
        t.rod(p["steel"], (side * 7.4, 3.4, 8), at(side * 7.4, 3, -3), 1.0)


@house("ezfortgun", append=True, turn=48, elevation=14)
def fortress_gun(v, t, p, m):
    # 155 mm fortress gun: a riveted steel cupola in a star-shaped concrete work.
    v.cyl(p["concrete"], 0, 0, 0, 23, 4, r2=21, segments=6, smooth=False)
    v.cyl(p["asphalt"], 0, 0, 4, 18, .5, segments=6, smooth=False)
    v.cyl(p["concrete"], 0, 0, 4, 14.6, 4.4, r2=13.4, segments=12, smooth=False)
    for i in range(6):
        a = tau * (i + .5) / 6
        v.box(p["team"], cos(a) * 17.2, sin(a) * 17.2, 4.4, 13, 3.6, 1.4, rot=(0, 0, a * 180 / pi + 90), bevel=.2)
        a = tau * i / 6
        v.box(p["concrete"], cos(a) * 18.4, sin(a) * 18.4, 4, 5, 5, 3.4, rot=(0, 0, a * 180 / pi))
        blink(v, p, cos(a) * 18.4, sin(a) * 18.4, 8, 1, offset=i, every=4, colour="amber")
    fan(v, p, -9, -17.6, 6.2, 2.4)
    v.box(p["dark"], 9, -18.4, 4.4, 5, 1.6, 4, bevel=0)
    steel = m("cupola", (108, 112, 104), .45, .5, vary=.15)
    t.cyl(steel, 0, 0, 8.2, 12, 3, segments=24)
    t.ball(p["team"], 0, 0, 10.6, 11, scale=(1, 1, .62))
    for i in range(12):
        a = tau * i / 12
        t.ball(p["iron"], cos(a) * 11.2, sin(a) * 11.2, 11.3, .7)
    t.box(steel, 0, 7.4, 9.4, 8, 7, 6.4, taper=(.8, .8))
    t.box(p["iron"], -5.6, -2, 15.4, 3, 4, 2.6)
    t.box(p["glass"], -5.6, .2, 16, 2.2, .4, 1.3, bevel=0)
    t.cyl(p["iron"], 4.6, -3.4, 15.6, 2.2, 1.3)
    t.rod(steel, (0, 9, 13), (0, 17, 14), 2.5)
    t.rod(p["iron"], (0, 16, 13.9), (0, 30, 15.6), 1.6)
    t.rod(p["dark"], (0, 29, 15.5), (0, 32, 15.9), 2.3)


@house("ezrailgun", append=True, turn=44, elevation=16)
def railgun(v, t, p, m):
    # Railgun: two long open rails between lit coils on a slewing mount, fed by capacitor banks.
    platform(v, p)
    v.cyl(p["iron"], 0, 0, 1.6, 12, 4)
    v.b.torus(p["lamp"], 12 / 24, .7 / 24, (0, 0, 5.4 / 24))
    level = round(phase(v) * 8)
    for i, x in enumerate((-17, -11, 11, 17)):
        v.cyl(p["white"], x, 16.6, 1.6, 2.6, 8)
        v.cyl(p["lamp" if working(v) and (level - i) % 4 < 2 else "dark"], x, 16.6, 9.6, 1.8, 1)
        v.rod(p["dark"], (x, 14, 3), (x * .55, 6, 4), .6)
    fan(v, p, -16, -5, 3, 2.6)
    paint = m("rail", (96, 108, 128), .4, .4, vary=.12)
    t.cyl(paint, 0, -1, 5.6, 9, 3)
    t.wedge(p["team"], mirrored([(6, -11), (8.6, -3), (5, 6)]), 8.6, mirrored([(4.4, -10), (5.8, -3), (3.4, 4)]), 15)
    t.box(p["dark"], 0, -8.6, 14.6, 6, 2.4, 1, bevel=0)
    at = tilted(4, 13, .1)
    for side in (-1, 1):
        slab(t, paint, at, (side * 1.5, side * 3.4), (-2, 25), (-1.7, 1.7))
        slab(t, p["dark"], at, (side * 1.3, side * 3.9), (24, 26), (-2.1, 2.1))
    slab(t, p["lamp"], at, (-1.1, 1.1), (0, 24.4), (-.7, .7), 0)
    for y in (4, 10, 16, 22):
        slab(t, p["iron"], at, (-4.4, 4.4), (y - .9, y + .9), (-2.5, 2.4))
        slab(t, p["lamp"], at, (-3.6, 3.6), (y - .5, y + .5), (2.4, 3), 0)


@house("ezrapid76", frame=48, append=True, turn=48, elevation=14)
def rapid76(v, t, p, m):
    # 76 mm Super Rapid: the smooth egg-shaped naval gunhouse with one slim, quick barrel.
    footing(v, p)
    v.box(p["iron"], -8.6, -8.6, 3.4, 3.4, 3.4, 3)
    radar(v, p, -8.6, -8.6, 9, 5.4)
    grey = m("rapid", (166, 172, 174), .4, .2, vary=.06)
    t.cyl(p["iron"], 0, 0, 5.4, 7, 1.2)
    t.ball(grey, 0, -.6, 8, 7.4, scale=(.92, 1.08, .8))
    t.ball(p["team"], 0, -1.4, 9.6, 6.7, scale=(.86, 1.02, .8))
    t.box(p["dark"], 0, 5.6, 8.6, 3, 3, 4.4)
    t.rod(p["iron"], (0, 6, 11), (0, 12, 12.4), 1.5)
    t.rod(p["steel"], (0, 11, 12.2), (0, 20.6, 14.6), .95)
    t.rod(p["dark"], (0, 20, 14.4), (0, 22, 14.9), 1.4)


@house("ezmortarbunker", frame=48, turn=30, elevation=22)
def mortar_bunker(v, t, p, m):
    # Mortar bunker: a square, sandbagged concrete box with an open round well and the tube standing in it.
    v.box(p["concrete"], 0, 0, 0, 25, 24, 2)
    v.box(p["concrete"], 0, 0, 2, 21, 20, 6.4, taper=(.92, .92))
    v.box(p["team"], 0, 0, 8.3, 18.6, 17.8, .9, bevel=.2)
    for x in (-5, 5):
        v.box(p["dark"], x, -10, 4, 6, 1.2, 1.6, bevel=0)
    v.b.torus(p["concrete"], 6.3 / 24, 1.2 / 24, (0, 0, 9.4 / 24))
    v.cyl(p["dark"], 0, 0, 9, 5.8, .4)
    for i in range(9):
        v.ball(p["sand"], -11 + i * 2.75, -11.6, 2.2, 1.8, scale=(1.1, .8, .7))
    for i in range(6):
        for side in (-1, 1):
            v.ball(p["sand"], side * 12, -9 + i * 3.4, 2.2, 1.8, scale=(.8, 1.1, .7))
    # The crew keep re-laying the tube: it swings round the well.
    a = .7 * sin(tau * phase(v)) + .5
    foot, mouth = (-cos(a) * 1.6, -sin(a) * 1.6, 8), (cos(a) * 5, sin(a) * 5, 21)
    v.rod(p["steel"], foot, mouth, 1.9)
    v.rod(p["dark"], mouth, tuple(q + (q - f) * .05 for f, q in zip(foot, mouth)), 1.3)
    v.b.torus(p["iron"], 1.9 / 24, .5 / 24, [q / 24 for q in mouth])
    for k in (-.7, .7):
        v.rod(p["iron"], tuple(f + (q - f) * .7 for f, q in zip(foot, mouth)), (cos(a + k) * 5, sin(a + k) * 5, 9), .5)
    v.box(p["brass"], 7.6, 7, 9.2, 3, 3.4, 1.8)
    blink(v, p, -8.4, 7.8, 10.2, 1)


@house("ezpilica", frame=48, append=True, turn=46, elevation=16)
def pilica(v, t, p, m):
    # Pilica: open two-wheeled 23 mm twin mount with the gunner's seat and two Grom tubes on its right.
    for i in range(16):
        a = tau * i / 16
        v.ball(p["sand"], cos(a) * 10.6, sin(a) * 10.6, 2.0, 2.3, scale=(1.1, 1, .8))
        v.ball(p["sand"], cos(a + .2) * 10.4, sin(a + .2) * 10.4, 4.2, 1.9, scale=(1.1, 1, .7))
    v.cyl(p["team"], 0, 0, 0, 9.6, 1.6, segments=20)
    v.cyl(p["iron"], 0, 0, 1.6, 4.6, 2)
    for i in range(4):
        a = tau * (i + .5) / 4
        v.rod(p["steel"], (cos(a) * 10.6, sin(a) * 10.6, 4), (cos(a) * 10.6, sin(a) * 10.6, 9), .5)
        blink(v, p, cos(a) * 10.6, sin(a) * 10.6, 9.6, 1.1, offset=i * 2, every=8, colour="green")
    olive = m("pilica", (104, 114, 70), .6, vary=.15)
    t.cyl(p["iron"], 0, 0, 3.4, 4, 3)
    t.box(p["team"], 0, -2.4, 6, 10, 7.6, 3.2, taper=(.9, .8))
    t.box(p["team"], 0, 1.8, 8, 9.6, 1.0, 5.6, rot=(18, 0, 0), bevel=.1)
    for side in (-1, 1):
        t.box(olive, side * 5.2, -1.6, 7.4, 2.8, 5, 3.4)
        t.rod(p["iron"], (side * 2.2, -1, 9.4), (side * 2.2, 6, 13), 1.1)
        t.rod(p["dark"], (side * 2.2, 5, 12.4), (side * 2.2, 16.4, 18.2), .7)
        t.rod(p["dark"], (side * 2.2, 15.6, 17.8), (side * 2.2, 17.6, 18.8), 1.2, r2=.9)
    for z in (0, 2.4):
        t.rod(olive, (8.2, -7, 7.6 + z), (8.2, 7.4, 13.6 + z), 1.25)
        t.ball(p["white"], 8.2, 7.8, 13.8 + z, 1.0)
    t.box(p["dark"], -.4, -6, 8, 3.4, 2.4, 4, bevel=.6)


@house("ezfpvnest", turn=34, elevation=20)
def fpv_nest(v, t, p, m):
    # FPV nest: a log-roofed dugout under netting with four launch pads, drones rising from them in turn.
    v.box(m("earth", (106, 84, 56), .95, vary=.25), 0, 0, 0, 46, 44, 1.6, taper=(.96, .96))
    timber = m("timber", (126, 92, 56), .85, vary=.25, scale=9)
    net = m("net", (92, 104, 60), .95, camo=((62, 76, 44), (128, 118, 78)), scale=7)
    v.hull(net, [(x * k, 9 + y * k, z) for k, z in ((1, 1.4), (.72, 8.4)) for x in (-21, 21) for y in (-11, 11)], .8)
    v.box(p["team"], 0, 9, 8.2, 28, 14.6, .9, bevel=.3)
    for i in range(7):
        v.rod(timber, (-13.4 + i * 4.46, 1.4, 9.3), (-13.4 + i * 4.46, 16.6, 9.3), .8, segments=8)
    v.box(p["dark"], 0, -2, 1.6, 9, 1.4, 5, bevel=0)
    for x in (-5.4, 5.4):
        v.rod(timber, (x, -2.4, 1), (x, -2.4, 7.6), 1.0)
    v.rod(timber, (-7, -2.4, 7.6), (7, -2.4, 7.6), 1.1)
    for i in range(15):
        v.ball(p["sand"], -21 + i * 3, -20.6, 2.4, 2.1, scale=(1.1, .8, .8))
    v.rod(p["steel"], (17, 13, 5), (17, 13, 24), .6)
    v.rod(p["white"], (14, 13, 22), (20, 13, 22), .7)
    blink(v, p, 17, 13, 25, 1.1)
    for i, x in enumerate((-16.6, -6, 6, 16.6)):
        v.box(p["team"], x, -12.6, 1.6, 8.4, 8.4, .9, bevel=.2)
        v.box(p["dark"], x, -12.6, 2.5, 5.4, 5.4, .3, bevel=0)
        # One loop: a drone climbs and hangs, then settles again.
        u = (phase(v) + i / 4) % 1
        z = 3.4 + (max(0.0, sin(tau * u)) * 11 if working(v) else 0)
        a = tau * phase(v) * 2 if z > 3.6 else .4
        v.box(p["iron"], x, -12.6, z, 3, 3.8, 1.5)
        v.rod(p["brass"], (x, -13.4, z - .6), (x, -9.6, z - .6), .8, r2=.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                hx, hy = x + sx * 3, -12.6 + sy * 3
                v.rod(p["dark"], (x, -12.6, z + 1), (hx, hy, z + 1.2), .4, segments=6)
                v.rod(p["white"], (hx - cos(a) * 2, hy - sin(a) * 2, z + 2), (hx + cos(a) * 2, hy + sin(a) * 2, z + 2), .4, segments=6)


@house("ezpantsir", frame=48, append=True, turn=30, elevation=17)
def pantsir(v, t, p, m):
    # Pantsir: twelve tubes in two raised blocks, a gun under each, round tracking dish between, search radar behind.
    footing(v, p)
    olive = m("pantsir", (110, 118, 70), .6, camo=((78, 88, 52),), scale=4)
    t.cyl(p["iron"], 0, 0, 5.4, 6, 1.4)
    t.box(p["team"], 0, -1.4, 6.8, 9, 11, 7, taper=(.86, .8))
    t.rod(p["white"], (0, 3.4, 11), (0, 5, 11.6), 2.9, segments=16)
    t.ball(p["dark"], 0, 5.2, 11.6, 1.0)
    t.rod(p["iron"], (0, -5, 13), (0, -5, 17), .9)
    t.box(p["white"], 0, -5, 16.4, 8.4, 1.4, 3.6, rot=(-14, 0, 0))
    at = tilted(-1, 11.4, .42)
    for side in (-1, 1):
        for i in range(2):
            for j in range(3):
                x, z = side * (7.2 + i * 2.9), -2.7 + j * 2.8
                t.rod(p["team"] if j == 2 else olive, at(x, -7, z), at(x, 7, z), 1.36)
                t.rod(p["dark"], at(x, 6.9, z), at(x, 7.4, z), 1.05)
        for x in (4.9, 5.9):
            t.rod(p["dark"], (side * x, 1, 7.4), (side * x, 14, 11), .6)


@house("ezkorkut", frame=48, append=True, turn=46, elevation=16)
def korkut(v, t, p, m):
    # Korkut: a broad flat-faced gunhouse, two long parallel 35 mm barrels, square radar plate on the roof.
    footing(v, p)
    v.box(p["iron"], 8.6, -8.6, 3.4, 3.6, 3.6, 3.4)
    fan(v, p, 8.6, -8.6, 6.8, 1.6)
    sand = m("korkut", (166, 146, 100), .6, camo=((124, 104, 70),), scale=4)
    t.cyl(p["iron"], 0, 0, 5.4, 7, 1.2)
    t.wedge(sand, mirrored([(7, -8), (8.4, 0), (6, 5)]), 6.4, mirrored([(5.8, -7.4), (6.8, -.6), (4.6, 2.6)]), 12.4)
    t.wedge(p["team"], mirrored([(5.8, -7.4), (6.8, -.6), (4.6, 2.6)]), 12.3, mirrored([(5.2, -6.8), (6, -.8), (4.2, 1.8)]), 13.4)
    for side in (-1, 1):
        t.box(p["team"], side * 7.6, -2.6, 8, 1.2, 6.6, 3.4, rot=(0, -side * 14, 0), bevel=.1)
        t.box(p["iron"], side * 3.4, 3.4, 9, 2.8, 4.4, 3.4)
        t.rod(p["iron"], (side * 3.4, 5, 10.6), (side * 3.4, 10, 13), 1.15)
        t.rod(p["dark"], (side * 3.4, 9, 12.6), (side * 3.4, 20, 18), .75)
        t.rod(p["steel"], (side * 3.4, 18.6, 17.3), (side * 3.4, 21, 18.5), 1.3)
    t.rod(p["iron"], (0, -4, 13), (0, -4, 16), 1.0)
    t.box(p["white"], 0, -3.8, 15.4, 6, 1.6, 5, rot=(-22, 0, 0))
    t.box(p["dark"], 0, -3, 16.2, 4.4, 1.4, 3.4, rot=(-22, 0, 0), bevel=0)


@house("ezrbs15", append=True, turn=36, elevation=18)
def rbs15(v, t, p, m):
    # RBS 15: two pairs of big square, ribbed box launchers side by side, crossing over a rocky footing.
    platform(v, p)
    rock = m("rock", (120, 122, 120), .95, vary=.2)
    for i, (x, y, r) in enumerate(((-20, 14, 3.4), (-15, 18, 2.6), (20, 16, 3.2), (19, 8, 2.4))):
        v.b.ball(rock, r / 24, (x / 24, y / 24, 2.4 / 24), rough=.5, seed=i, scale=(1.1, 1, .8))
    v.box(p["grey"], 14, 17.4, 1.6, 9, 6, 6)
    radar(v, p, 14, 17.4, 11, 8)
    blink(v, p, -10, -19, 3.8, 1.1, colour="amber")
    blink(v, p, 10, -19, 3.8, 1.1, offset=2, colour="amber")
    v.cyl(p["iron"], 0, 0, 1.6, 11, 3.6)
    splinter = m("splinter", (84, 104, 78), .6, camo=((46, 56, 48), (124, 126, 98)), scale=3)
    t.box(p["iron"], 0, -3, 5.2, 14, 13, 3.4)
    at = tilted(-2, 14.6, .42)
    for i, x in enumerate((-6.2, 6.2)):
        slab(t, splinter, at, (x - 5.4, x + 5.4), (-13, 14), (-4.6, 4.2), .4)
        slab(t, p["team"], at, (x - 4.7, x + 4.7), (-11.6, 9), (4.1, 4.8), .1)
        for y in (-13, 0, 13):
            slab(t, p["iron"], at, (x - 5.8, x + 5.8), (y - .7, y + .7), (-5, 5), .1)
        slab(t, p["dark"], at, (x - 4.6, x + 4.6), (14, 14.5), (-3.8, 3.4), 0)
        for dx in (-2.4, 2.4):
            t.ball(p["white"], *at(x + dx, 14.4, 0), 1.7)
            slab(t, p["white"], at, (x + dx - .3, x + dx + .3), (14.4, 14.9), (-2.8, 2.8), 0)
    for side in (-1, 1):
        t.rod(p["steel"], (side * 5, 3, 8), at(side * 5, 5, -4), 1.3)
