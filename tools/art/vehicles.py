"""Ground vehicles, each with its own running gear, hull and weapon outline."""
from math import cos, pi, sin

from kit import Px, mirrored, paints
from models import model

# Muted service paints: base colour and camouflage patches.
SCHEMES = {
    "olive": ((96, 100, 66), ()),
    "nato": ((92, 104, 62), ((108, 80, 52), (48, 50, 42))),
    "british": ((104, 112, 72), ((50, 54, 42),)),
    "desert": ((172, 144, 94), ((128, 100, 66),)),
    "polish": ((112, 112, 70), ((74, 84, 52), (132, 108, 72))),
    "nordic": ((78, 100, 74), ((44, 52, 46), (126, 120, 92))),
    "italian": ((148, 134, 90), ((96, 104, 66), (90, 68, 48))),
    "soviet": ((114, 118, 66), ((160, 134, 86),)),
    "stealth": ((82, 98, 124), ()),
    "harvest": ((196, 150, 52), ()),
    "grey": ((126, 132, 128), ()),
}


# Decks, glacis plates and roofs wear the player's colour; skirts and hull sides the scheme.
HULL_COAT = .5


def kit(b, m, scheme):
    p = paints(m)
    base, camo = SCHEMES[scheme]
    lift = lambda c: tuple(min(255, int(v * 1.12)) for v in c)
    base, camo = lift(base), tuple(map(lift, camo))
    p["hull"] = m(f"hull-{scheme}", base, 0.6, 0.15, vary=0 if camo else 0.18, camo=camo, scale=3.4,
                  coat=HULL_COAT)
    p["shade"] = m(f"shade-{scheme}", tuple(int(v * .68) for v in base), 0.65, 0.15, vary=0.2)
    p["light"] = m(f"light-{scheme}", tuple(min(255, int(v * 1.22)) for v in base), 0.6, 0.1, vary=0.14, coat=HULL_COAT)
    return p


def tracks(v, p, length, width, wheels, deck=5.6, skirt=0.0, segments=0):
    """width is between the outer faces; skirt is how far armour drops from the deck."""
    half, front = width / 2, length / 2
    for side in (-1, 1):
        x = side * (half - 2)
        outline = [(y, z) for y, z in ((-front, 2.8), (-front + 2.6, 0), (front - 2.6, 0), (front, 2.8),
                                       (front - 1, 4.8), (-front + 1, 4.8))]
        v.hull(p["track"], [(x + dx, y, z) for dx in (-2, 2) for y, z in outline], 0.6)
        for i in range(wheels):
            y = -front + 2.6 + i * (length - 5.2) / (wheels - 1)
            v.rod(p["iron"], (x + side * 1.5, y, 2.1), (x + side * 2.3, y, 2.1), min(2.0, length / wheels / 2 + .1))
            v.rod(p["dark"], (x + side * 2.2, y, 2.1), (x + side * 2.55, y, 2.1), .7)
        # Track links travel forwards along the top run.
        travel = v.b.step * 2.2 / 3
        for i in range(int(length / 2.2)):
            v.box(p["steel"], x + side * .55, -front + 1.0 + i * 2.2 + travel, 4.75, 5.2, .7, .5, bevel=0)
        v.box(p["shade"], x + side * .1, -.4, deck - .7, 4.6, length - 6, .9)
        v.box(p["team"], x + side * 1.4, -length * .2, deck + .2, 1.7, length * .42, .4, bevel=0)
        if skirt:
            panels = segments or 1
            step = (length - 2) / panels
            for i in range(panels):
                v.box(p["hull"], x + side * 2.55, -front + 1 + (i + .5) * step, deck - skirt, .8, step - .45, skirt)


def wheels_(v, p, ys, half, radius=3.0, deck=5.0):
    for side in (-1, 1):
        for y in ys:
            x = side * (half - 1.7)
            v.rod(p["rubber"], (x - 1.6, y, radius), (x + 1.6, y, radius), radius, segments=16)
            v.rod(p["iron"], (x + side * 1.5, y, radius), (x + side * 1.85, y, radius), radius * .56)
            v.rod(p["dark"], (x + side * 1.8, y, radius), (x + side * 2.1, y, radius), radius * .2)
            # Tread lugs and a hub mark turn with the wheel.
            for k in range(6):
                a = (k * 60 - v.b.step * 20 + 8) * pi / 180
                v.box(p["grey"], x, y + cos(a) * radius, radius + sin(a) * radius - .35, 3.3, .8, .7, bevel=0)
            a = (90 - v.b.step * 40) * pi / 180
            v.box(p["white"], x + side * 2.15, y + cos(a) * radius * .36, radius + sin(a) * radius * .36 - .4,
                  .3, .8, .8, bevel=0)
            v.box(p["team" if y == min(ys) else "shade"], x, y, radius * 2 - .2, 3.8, radius * 2.1, 1.1, taper=(1, .7))


def hull(v, p, length, width, z=3.6, top=8.2, nose=6.0, rear=1.0):
    """Sloped glacis hull with engine grilles and headlights."""
    half, front = width / 2, length / 2
    v.hull(p["hull"], [(x, y, h) for x in (-half, half) for y, h in (
        (-front, z), (front - 2.4, z), (front, z + 1.8), (front - nose, top), (-front + rear, top))])
    for i in range(4):
        v.box(p["dark"], 0, -front + 2 + i * 1.3, top - .15, width - 5, .65, .35, bevel=0)
    for side in (-1, 1):
        v.box(p["lamp"], side * (half - 2), front - 1.2, z + 2.2, 1.5, .8, 1.0, bevel=0)
        v.box(p["dark"], side * (half - 2), -front - .2, z + 1.6, 2.2, .8, 1.4, bevel=0)
    v.cyl(p["shade"], -width * .2, front - nose - 1.6, top - .2, 1.7, .8)


def gun(t, p, y0, y1, z, r, brake=False, sleeve=True, rise=0.0, x=0.0):
    # A self-propelled gun recoils in its mount; turret guns recoil in the game.
    kick = (0, 3.2, 1.4)[t.b.fire]
    at = lambda f: (x, y0 + (y1 - y0) * f - kick, z + rise * f - kick * rise / max(1, y1 - y0))
    t.rod(p["hull"], at(0), at(1), r)
    if sleeve:
        t.rod(p["shade"], at(.12), at(.34), r * 1.35)
        t.rod(p["light"], at(.52), at(.66), r * 1.55)
    if brake:
        t.rod(p["dark"], at(.9), at(1.03), r * 2.0)
    else:
        t.rod(p["dark"], at(.95), at(1.02), r * 1.35)
    t.box(p["shade"], x, y0 + 1, z - 1.6, r * 4.2, 3.2, 3.2, taper=(.8, .7))


def fittings(t, p, z, x=3.0, y=-2.5, antenna=((-5, -8),)):
    """Cupola, sight, hatch and antennas that break up a turret roof."""
    t.cyl(p["shade"], -x, y - .5, z, 2.0, 1.3)
    t.cyl(p["dark"], -x, y - .5, z + 1.3, 1.2, .4)
    t.box(p["shade"], x, y + 2.5, z, 2.6, 2.6, 2.4)
    t.box(p["glass"], x, y + 3.9, z + .5, 1.8, .4, 1.4, bevel=0)
    for ax, ay in antenna:
        t.rod(p["dark"], (ax, ay, z - 1), (ax - .6, ay - 1.4, z + 8), .25, segments=6)


def smoke(t, p, x, y, z):
    for side in (-1, 1):
        for i in range(3):
            t.rod(p["dark"], (side * x, y + i * 1.3, z), (side * (x + 1.6), y + i * 1.3 + .5, z + 1.2), .5)


def vehicle(name, scheme, turret=False, rail=False, fires=False, **spec):
    """Register a ground vehicle drawn in pixel units; turreted ones get their own sheet."""
    def add(build):
        def run(b, m):
            body = Px(b, "body")
            build(body, body.on("turret"), kit(b, m, scheme))
        layers = {"body": ["body"], "turret": ["turret"]} if turret else {"body": ["body"]}
        states = [(0, 0), (1, 0), (2, 0)] + ([(0, 1), (0, 2)] if fires else [])
        defaults = dict(frame=64, shadow=True, states=states, layers=layers, turn=140, elevation=9, backdrop="field", append=rail, fill=(1.02, .8))
        model(name, **dict(defaults, **spec))(run)
        return build
    return add


@vehicle("challenger", "british", turret=True)
def challenger(v, t, p):
    # Challenger 3: long flat hull, deep skirts, tall slab-sided turret with a big rear bustle.
    tracks(v, p, 29, 18, 6, skirt=4.6, segments=5)
    hull(v, p, 28, 11, nose=7)
    v.box(p["team"], 0, -12, 8.1, 9, 2.4, .5)
    t.wedge(p["hull"], mirrored([(6.6, -10), (7.6, 1), (4.2, 7)]), 8.2,
            mirrored([(5.6, -10), (6.0, 0), (2.8, 5)]), 13.4)
    t.box(p["shade"], 0, -11.6, 9.2, 13, 3.6, 3.6)
    t.box(p["team"], 0, -6.6, 13.4, 9, 3.4, .5)
    for side in (-1, 1):
        t.box(p["light"], side * 4.1, 4.2, 9, 2.6, 4.2, 3.6, rot=(0, 0, side * 33))
        t.box(p["team"], side * 6.9, -5, 10, .5, 6, 2.2, bevel=0)
    smoke(t, p, 6.4, 0, 12)
    fittings(t, p, 13.4, x=3.2, y=-2)
    t.rod(p["dark"], (-3.4, -1.5, 15), (-3.4, 3.5, 15.4), .5)
    gun(t, p, 6, 26, 10.6, 1.15)


@vehicle("leopard", "nato", turret=True)
def leopard(v, t, p):
    # Leopard 2A8: arrowhead turret front, the longest gun, tall panoramic sight and Trophy boxes.
    tracks(v, p, 29, 18.5, 7, skirt=3.4, segments=6)
    hull(v, p, 28, 11.5, nose=8)
    v.box(p["team"], 0, -12.4, 8.1, 9, 2, .5)
    t.wedge(p["hull"], mirrored([(6, -9), (7.4, -.5)]) + [(0, 9.5)], 8.2,
            mirrored([(5, -9), (6.2, -1.5)]) + [(0, 7.5)], 12.4)
    t.box(p["shade"], 0, -10.6, 8.8, 11, 3, 3)
    t.box(p["team"], 0, -7, 12.4, 8, 2.6, .5)
    for side in (-1, 1):
        t.box(p["shade"], side * 7.6, -4.5, 9.6, 1.8, 5.4, 3.0)
        t.box(p["dark"], side * 8.6, -4.5, 10.2, .4, 3.4, 1.8, bevel=0)
        t.box(p["team"], side * 7.6, -4.5, 12.6, 1.6, 4.6, .4, bevel=0)
    smoke(t, p, 6, -9, 11.4)
    fittings(t, p, 12.4, x=3, y=-1)
    t.cyl(p["dark"], -2.6, -4.5, 12.4, 1.0, 3.6)
    t.box(p["shade"], -2.6, -4.5, 15.6, 2.4, 2.4, 2.0)
    t.box(p["glass"], -2.6, -3.3, 16, 1.6, .4, 1.1, bevel=0)
    gun(t, p, 6.5, 29, 10.3, 1.05)


@vehicle("centauro", "italian", turret=True)
def centauro(v, t, p):
    # Centauro II: four big axles under a sharp boat hull and a full tank turret.
    wheels_(v, p, (-10.5, -3.6, 3.6, 10.5), 9.4, radius=3.3)
    v.hull(p["hull"], [(x, y, z) for x in (-5.6, 5.6) for y, z in ((-14, 4), (10, 3.4), (15, 6), (6, 9), (-14, 9))])
    for side in (-1, 1):
        v.box(p["hull"], side * 7.4, -1.5, 7.2, 3.2, 25, 1.4, taper=(.7, 1))
        v.box(p["lamp"], side * 3.6, 14, 6, 1.4, .8, 1.0, bevel=0)
    v.box(p["team"], 0, -12.6, 9, 9, 2.4, .5)
    t.wedge(p["hull"], mirrored([(4.8, -9), (6.4, -1), (2.4, 6.5)]), 9,
            mirrored([(3.8, -9), (4.6, -2), (1.8, 4)]), 13.8)
    t.box(p["team"], 0, -7, 13.8, 6.4, 3, .5)
    t.box(p["shade"], 0, -10, 9.8, 8, 2.8, 3)
    fittings(t, p, 13.8, x=2.4, y=-2, antenna=((-4, -8), (4, -8)))
    smoke(t, p, 5, -3, 12)
    gun(t, p, 5.5, 25, 11.4, .95, brake=True)


@vehicle("ifv", "olive", turret=True)
def ifv(v, t, p):
    # Bradley-style: tall troop hull, small offset turret, thin autocannon and a missile box on one side.
    tracks(v, p, 26, 17, 6, deck=6, skirt=2.6, segments=3)
    v.hull(p["hull"], [(x, y, z) for x in (-6, 6) for y, z in ((-13, 4), (10, 4), (13.4, 6), (5, 11), (-13, 11))])
    v.box(p["dark"], 0, -13.2, 5, 6, .6, 4.6, bevel=0)
    for side in (-1, 1):
        v.box(p["lamp"], side * 4, 12.4, 6.2, 1.5, .8, 1.0, bevel=0)
        for i in range(3):
            v.box(p["shade"], side * 6.2, -9 + i * 4.4, 6.4, .7, 3.4, 3.4)
    v.box(p["team"], 0, -10, 11, 9, 3.4, .5)
    v.cyl(p["shade"], 2.6, -7, 11, 2.2, .9)
    t.wedge(p["hull"], mirrored([(3.8, -4.5), (4.2, 1), (2.2, 4)]), 11, mirrored([(3, -4), (3, .5), (1.6, 2.8)]), 15)
    t.box(p["light"], -5.8, -1, 11.8, 3, 7.4, 3.2)
    for z in (12.6, 14):
        t.rod(p["dark"], (-5.8, 2.6, z), (-5.8, 3.4, z), .65)
    t.box(p["team"], 0, -2, 15, 4.6, 3, .5)
    fittings(t, p, 15, x=1.6, y=-2.6, antenna=((3, -4),))
    gun(t, p, 3.5, 17, 13, .55, sleeve=False, brake=True)


@vehicle("borsuk", "polish", turret=True)
def borsuk(v, t, p):
    # Borsuk: amphibious hull with an upright bow float and a tall unmanned turret carrying twin Spike tubes.
    tracks(v, p, 27, 18, 6, skirt=2.8, segments=4)
    v.hull(p["hull"], [(x, y, z) for x in (-6.6, 6.6) for y, z in ((-13.5, 4), (11, 3.6), (15.5, 8), (9, 9), (-13.5, 9.4))])
    v.box(p["shade"], 0, 13, 7.6, 14, .8, 3.2, rot=(-28, 0, 0))
    for side in (-1, 1):
        v.box(p["light"], side * 8.4, -2, 6.2, 2.2, 22, 2.8, taper=(.6, .96))
        v.box(p["lamp"], side * 4.6, 14.6, 7.4, 1.5, .8, 1.0, bevel=0)
    v.box(p["team"], 0, -11, 9.3, 10, 3, .5)
    t.cyl(p["shade"], 0, -2, 9, 4.4, 1.8)
    t.wedge(p["hull"], mirrored([(3, -6), (3.4, 2), (2, 4.4)]), 10.8, mirrored([(2.4, -5.5), (2.4, 1), (1.4, 3)]), 16.4)
    for dz in (0, 2.3):
        t.rod(p["light"], (5.4, -4, 12 + dz), (5.4, 4, 12 + dz), 1.05)
        t.rod(p["dark"], (5.4, 4, 12 + dz), (5.4, 4.5, 12 + dz), .9)
    t.box(p["shade"], -4.4, -1.5, 12, 2.2, 5.6, 3.6)
    t.box(p["team"], 0, -3.6, 16.4, 4, 3.4, .5)
    t.cyl(p["dark"], -.8, -.5, 16.4, 1.3, 2.4)
    t.box(p["glass"], -.8, .8, 17, 1.6, .5, 1.3, bevel=0)
    gun(t, p, 4, 19, 13.4, .7, brake=True, sleeve=False)


@vehicle("pizarro", "desert", turret=True)
def pizarro(v, t, p):
    # Pizarro (ASCOD): seven small wheels, long low glacis, rounded two-man turret.
    tracks(v, p, 28, 17, 7, deck=5.8, skirt=1.8, segments=7)
    v.hull(p["hull"], [(x, y, z) for x in (-6.2, 6.2) for y, z in ((-14, 4), (10, 4), (15, 6), (3, 10), (-14, 10))])
    for side in (-1, 1):
        v.box(p["lamp"], side * 4.4, 13.6, 6.4, 1.5, .8, 1.0, bevel=0)
        v.box(p["shade"], side * 5.4, -12.5, 10, 2.4, 2.4, 1.6)
    v.box(p["team"], 0, -11, 10, 7, 2.6, .5)
    t.cyl(p["hull"], 0, -2.5, 10, 5.4, 3.6, r2=3.9, segments=10, smooth=False)
    t.box(p["shade"], 0, -7.6, 10.4, 7, 3.2, 2.6)
    t.box(p["team"], 0, -5, 13.6, 4.4, 2.6, .5)
    fittings(t, p, 13.6, x=2.2, y=-2, antenna=((-3, -7), (3, -7)))
    t.box(p["shade"], 0, 2.6, 10.6, 3.4, 2.6, 2.6)
    gun(t, p, 3, 20, 11.8, .65, sleeve=False, brake=True)


@vehicle("cv90", "nordic", turret=True)
def cv90(v, t, p):
    # CV90: stealthy wedge turret set far back-left and a fat 40 mm with a flared muzzle.
    tracks(v, p, 27, 18, 7, deck=5.8, skirt=3.6, segments=3)
    v.hull(p["hull"], [(x, y, z) for x in (-6.4, 6.4) for y, z in ((-13.5, 4), (10, 4), (14, 5.8), (2, 9.8), (-13.5, 10.2))])
    for side in (-1, 1):
        v.box(p["lamp"], side * 4.4, 13, 5.6, 1.5, .8, 1.0, bevel=0)
    v.box(p["team"], 0, -10.8, 10.2, 9, 3, .5)
    t.wedge(p["hull"], mirrored([(4, -8), (6.4, -3), (2, 6)]), 10, mirrored([(2.6, -7), (3.4, -3), (1.2, 2.4)]), 15.6)
    t.box(p["team"], 0, -5, 15.6, 4.6, 3.6, .5)
    fittings(t, p, 15.6, x=1.8, y=-4, antenna=((-2.4, -6.4),))
    smoke(t, p, 4.8, -6, 13)
    gun(t, p, 4, 18, 12.2, 1.0, sleeve=False)
    t.rod(p["dark"], (0, 18, 12.2), (0, 20.6, 12.2), 1.1, r2=2.0)


@vehicle("ugv", "olive", turret=True, elevation=13)
def ugv(v, t, p):
    # Small uncrewed tracked carrier: tall tracks, flat deck, sensor mast and remote weapon station.
    for side in (-1, 1):
        outline = [(-9, 4), (-6, 0), (6, 0), (9, 4), (6, 7), (-6, 7)]
        v.hull(p["track"], [(side * 5.4 + dx, y, z) for dx in (-1.8, 1.8) for y, z in outline], .8)
        for i in range(6):
            v.box(p["steel"], side * 5.4, -6 + i * 2.2 + v.b.step * 2.2 / 3, 6.8, 3.9, .7, .5, bevel=0)
        for y in (-5.6, 0, 5.6):
            v.rod(p["iron"], (side * 7, y, 3), (side * 7.6, y, 3), 2.3)
    v.box(p["hull"], 0, 0, 2.6, 8, 15, 4.4, taper=(.9, .85))
    v.box(p["light"], 0, -5, 7, 7, 4.6, 1.8)
    v.box(p["team"], 0, -5, 8.8, 6, 3.4, .5)
    v.box(p["lamp"], 0, 7.4, 4.6, 3.4, .8, 1.0, bevel=0)
    v.rod(p["dark"], (-3, -6, 7), (-3, -6, 16), .35)
    v.ball(p["glass"], -3, -6, 16.4, 1.2)
    t.cyl(p["shade"], 0, .5, 7, 2.4, 1.6)
    t.box(p["hull"], 0, .5, 8.6, 3.6, 4.6, 3)
    t.box(p["shade"], 2.6, .2, 9, 1.8, 3.6, 2.4)
    t.box(p["team"], 0, 0, 11.6, 3, 3, .5)
    t.box(p["glass"], -1.4, 2.9, 9.8, 1.2, .4, 1.2, bevel=0)
    gun(t, p, 2.5, 13, 9.8, .55, sleeve=False, brake=True)


@vehicle("skyranger", "nato", turret=True, elevation=12, turret_phases=4)
def skyranger(v, t, p):
    # Skyranger 30: 8x8 carrier, faceted round turret with radar panels and a steeply raised 30 mm.
    wheels_(v, p, (-10.6, -4.4, 3.2, 9.4), 9.2, radius=3.0)
    v.hull(p["hull"], [(x, y, z) for x in (-6, 6) for y, z in ((-14, 4), (11, 3.6), (15, 6.4), (8, 10.4), (-14, 10.4))])
    v.box(p["glass"], 0, 10.8, 8.6, 8, 1.6, 1.2, rot=(-40, 0, 0), bevel=0)
    v.box(p["team"], 0, -11.6, 10.4, 9, 3, .5)
    t.cyl(p["shade"], 0, -2, 10.4, 6, 1.4)
    t.cyl(p["hull"], 0, -2, 11.8, 6, 4.4, r2=4.2, segments=8, smooth=False)
    for side in (-1, 1):
        for y in (-4.6, 1.2):
            t.box(p["light"], side * 5.4, y, 12.6, 1.0, 3.6, 3.4, rot=(0, -side * 18, side * (y + 1.6) * 7))
    t.box(p["team"], 0, -4.4, 16.2, 4.6, 3.4, .5)
    t.rod(p["dark"], (0, -4.4, 16), (0, -4.4, 19), .5)
    # The search radar turns: four steps of half a turn.
    a = t.b.spin * pi / 4
    t.rod(p["white"], (-cos(a) * 3.5, -4.4 - sin(a) * 3.5, 20.3), (cos(a) * 3.5, -4.4 + sin(a) * 3.5, 20.3), 1.3)
    t.ball(p["red"] if t.b.spin % 2 else p["iron"], 0, -4.4, 21.8, .8)
    t.box(p["shade"], 0, 2, 12.6, 3.4, 3.8, 3.2)
    gun(t, p, 3, 16, 14.2, .75, rise=8, sleeve=False, brake=True)


@vehicle("ftrk", "grey", turret=True, elevation=13)
def flak_truck(v, t, p):
    # Flak truck: separate cab, open bed with drop sides and four raised barrels.
    wheels_(v, p, (-8.6, -2.6, 9), 8.6, radius=3.1)
    v.box(p["dark"], 0, 0, 3.6, 7, 27, 2)
    v.box(p["hull"], 0, 9.6, 5.4, 13, 7.4, 7.4, taper=(.9, .8), shift=-.7)
    v.box(p["glass"], 0, 12.7, 9, 9.6, .6, 2.8, rot=(8, 0, 0), bevel=0)
    for side in (-1, 1):
        v.box(p["glass"], side * 6.1, 9.4, 9, .4, 3.6, 2.6, bevel=0)
        v.box(p["lamp"], side * 4.4, 13.4, 5.8, 1.6, .7, 1.2, bevel=0)
        v.box(p["shade"], side * 7, -5.6, 5.6, .9, 15, 2.6)
    v.box(p["team"], 0, 9, 12.8, 9, 4.4, .6)
    v.box(p["hull"], 0, -5.6, 5.4, 13.6, 15.4, 1)
    t.cyl(p["shade"], 0, -3, 6.4, 3.4, 2.2)
    t.box(p["hull"], 0, -4, 8.6, 6, 5, 3.6)
    t.box(p["team"], 0, -1.4, 9.4, 11.4, 1.2, 4.6)
    t.box(p["team"], 0, -6, 12.2, 5, 2.6, .5)
    for x in (-4.4, -2.4, 2.4, 4.4):
        t.rod(p["dark"], (x, -2, 11), (x, 9.6, 17), .55)
        t.rod(p["iron"], (x, -2, 11), (x, 2, 13), .9)


@vehicle("hv_rail", "stealth", turret=True, rail=True, turret_phases=4)
def rail_tank(v, t, p):
    # Railgun tank: twin double-track pods and two long open rails wrapped in glowing coils.
    for side in (-1, 1):
        for y in (-8.4, 8.4):
            outline = [(-6.4, 2.6), (-4, 0), (4, 0), (6.4, 2.6), (4, 5), (-4, 5)]
            v.hull(p["track"], [(side * 8 + dx, y + dy, z) for dx in (-2.2, 2.2) for dy, z in outline], .7)
            v.box(p["hull"], side * 8.4, y, 4.2, 5.6, 11.6, 2.8, taper=(.7, .84))
            for i in range(5):
                v.box(p["steel"], side * 8.4, y - 5.2 + i * 2.3 + v.b.step * 2.3 / 3, 4.0, 6.8, .8, .7, bevel=0)
    v.hull(p["hull"], [(x, y, z) for x in (-6.4, 6.4) for y, z in ((-14, 4), (10, 4), (15, 5.6), (6, 9), (-14, 9))])
    for side in (-1, 1):
        v.box(p["lamp"], side * 6.6, -1, 6.4, .5, 14, .9, bevel=0)
    v.box(p["team"], 0, -11.4, 9, 9, 3, .5)
    t.wedge(p["hull"], mirrored([(5, -10), (7, -3), (3.4, 4)]), 9, mirrored([(3.4, -9), (4.4, -3), (2.4, 2)]), 13.6)
    t.box(p["team"], 0, -6, 13.6, 5.6, 3.6, .5)
    t.box(p["lamp"], 0, -9.8, 10.4, 7, .6, 1.4, bevel=0)
    for side in (-1, 1):
        t.box(p["light"], side * 2, 13, 10, 1.5, 22, 2.6)
        t.box(p["dark"], side * 2, 24.4, 9.8, 1.9, 1.6, 3)
    t.box(p["lamp"], 0, 13, 10.8, 1.2, 21, 1.0, bevel=0)
    for y in (7, 13, 19):
        t.box(p["iron"], 0, y, 9.4, 7, 2, 3.8)
    # A charge runs down the coils towards the muzzle.
    for k, y in enumerate((7, 13, 19)):
        lit = (t.b.spin - k) % 4 == 0
        t.box(p["lamp"] if lit else p["dark"], 0, y, 13.1, 7.4 if lit else 6, 1.2 if lit else .8, .8, bevel=0)
    spark = 7 + t.b.spin * 4.6
    t.ball(p["lamp"], 0, spark, 11.6, 1.2)
    fittings(t, p, 13.6, x=2.6, y=-3)


@vehicle("apc", "olive")
def apc(v, t, p):
    # Boxer-style 8x8 troop carrier: tall boxy body, rear door, small remote machine gun.
    wheels_(v, p, (-10.4, -4.2, 3.6, 9.8), 9.4, radius=3.1)
    v.hull(p["hull"], [(x, y, z) for x in (-6.4, 6.4) for y, z in ((-13.5, 4), (10, 3.6), (15, 6.8), (7, 12), (-13.5, 12))])
    for side in (-1, 1):
        v.box(p["shade"], side * 6.6, -4, 6.6, .8, 15, 4)
        v.box(p["lamp"], side * 4, 14.2, 6.4, 1.6, .8, 1.2, bevel=0)
        v.box(p["glass"], side * 2.8, 9.6, 10.6, 3.4, 2, 1.2, rot=(-35, 0, 0), bevel=0)
        for y in (-9, -4):
            v.cyl(p["shade"], side * 2.8, y, 12, 1.7, .7)
    v.box(p["dark"], 0, -13.7, 5, 7, .6, 6, bevel=0)
    v.box(p["team"], 0, -11.4, 12, 11, 3, .6)
    v.box(p["team"], 0, 2.4, 12, 6, 3, .6)
    v.box(p["shade"], 0, -1, 12.6, 3.4, 4, 2.6)
    v.rod(p["dark"], (0, 0, 14.2), (0, 9, 14.6), .55)


@vehicle("arty", "olive", turn=130, fires=True)
def artillery(v, t, p):
    # Self-propelled gun: open-rear casemate with a short fat barrel and a big muzzle brake.
    tracks(v, p, 26, 17, 6, skirt=1.6, segments=2)
    hull(v, p, 25, 10.5, nose=5)
    v.wedge(p["hull"], mirrored([(7, -12), (7, -1), (4, 3)]), 8.2, mirrored([(6, -11.4), (6, -3), (2.8, .5)]), 15.4)
    v.box(p["team"], 0, -8, 15.4, 8, 5, .5)
    fittings(v, p, 15.4, x=3, y=-4, antenna=((-4.6, -10),))
    for side in (-1, 1):
        v.box(p["dark"], side * 7, -13.6, 0, 1.4, 4, 4.4, rot=(30, 0, 0))
    gun(v, p, 2, 20, 12, 1.25, brake=True, rise=4, sleeve=False)


@vehicle("caesar", "nato", turn=115, elevation=11, fires=True)
def caesar(v, t, p):
    # CAESAR: six-wheeled truck, high cab, bare gun on the rear deck with a long barrel and recoil spade.
    wheels_(v, p, (-9.6, -3, 11), 8.8, radius=3.3)
    v.box(p["shade"], 0, -1, 4, 9, 28, 2.6)
    v.hull(p["hull"], [(x, y, z) for x in (-7, 7) for y, z in ((7, 5.4), (15.4, 5.4), (15.4, 9.4), (13, 14), (7, 14))])
    for side in (-1, 1):
        v.box(p["glass"], side * 3.3, 14.6, 10.2, 5, .7, 2.8, rot=(27, 0, 0), bevel=0)
        v.box(p["glass"], side * 7.1, 10.6, 10, .4, 4.4, 2.8, bevel=0)
        v.box(p["lamp"], side * 4.8, 15.6, 6.4, 1.6, .7, 1.2, bevel=0)
        v.box(p["hull"], side * 6.4, -7, 6.4, 1.6, 12, 2.4)
    v.box(p["team"], 0, 10, 14, 10, 4.6, .6)
    v.box(p["dark"], 0, -16, .2, 16, 1.4, 4.6, rot=(24, 0, 0))
    v.cyl(p["shade"], 0, -8, 6.6, 3.8, 2)
    v.box(p["hull"], 0, -8, 8.6, 5, 7, 4.4)
    v.box(p["team"], 0, -11, 13, 5, 3.2, .5)
    for side in (-1, 1):
        v.box(p["shade"], side * 3.6, -6.6, 9, 1.4, 4.4, 5)
    gun(v, p, -5, 23, 12.6, 1.0, brake=True, rise=7, sleeve=False)
    v.rod(p["iron"], (0, -5, 12.6), (0, 7, 15.6), 1.6)


@vehicle("krab", "polish", turn=125, fires=True)
def krab(v, t, p):
    # Krab: the huge AS90 turret with a very long 155 mm barrel and muzzle brake.
    tracks(v, p, 28, 18, 7, skirt=2.4, segments=4)
    hull(v, p, 27, 11, nose=5)
    v.wedge(p["hull"], mirrored([(7.6, -13), (7.8, 1), (5, 4.4)]), 8.4,
            mirrored([(6.8, -12.4), (6.8, -.5), (4, 2.4)]), 17)
    v.box(p["shade"], 0, -13.6, 9.4, 11, 2.6, 5.4)
    v.box(p["team"], 0, -9, 17, 10, 4.6, .5)
    fittings(v, p, 17, x=3.4, y=-4, antenna=((-5.4, -11), (5.4, -11)))
    for side in (-1, 1):
        v.box(p["shade"], side * 7.8, -5, 10.4, .8, 6, 4.4)
    gun(v, p, 3.4, 27, 12.8, 1.1, brake=True, rise=4)


@vehicle("tos", "soviet", turn=128, elevation=13, fires=True)
def tos(v, t, p):
    # TOS-1A: tank chassis carrying a huge raised box of 24 open rocket tubes.
    tracks(v, p, 28, 18, 6, skirt=2.6, segments=4)
    hull(v, p, 27, 11.5, nose=7)
    v.cyl(p["shade"], 0, -3, 8.2, 5, 2)
    for side in (-1, 1):
        v.box(p["hull"], side * 7.6, -3, 9.4, 1.8, 8, 7)
    tilt = .16
    at = lambda x, y, z: (x, y - 3, 14.4 + z + y * tilt)
    v.hull(p["hull"], [at(x, y, z) for x in (-6.8, 6.8) for y in (-10, 10) for z in (-4.6, 4.6)])
    for i in range(6):
        for j in range(3):
            x, z = -5.3 + i * 2.12, -2.9 + j * 2.9
            v.rod(p["dark"], at(x, 9.5, z), at(x, 10.5, z), 1.02)
            v.rod(p["iron"], at(x, -10.6, z), at(x, -9.8, z), .8)
            if v.b.fire == 0 or (v.b.fire == 2 and i < 3):
                v.rod(p["white"], at(x, 10.4, z), at(x, 11.4, z), .75, r2=.2)
    for y in (-7, 5):
        v.hull(p["team"], [at(x, y + dy, z) for x in (-7, 7) for dy in (0, 2) for z in (4.6, 5.2)], .1)


@vehicle("hv_mlrs", "desert", turn=125, elevation=13, fires=True)
def rocket_battery(v, t, p):
    # HIMARS-style: armoured cab-over truck with a six-tube pod raised on the back.
    wheels_(v, p, (-9.4, -3, 9.6), 8.8, radius=3.4)
    v.box(p["shade"], 0, -1, 4, 9, 26, 2.6)
    v.hull(p["hull"], [(x, y, z) for x in (-7, 7) for y, z in ((5, 5.6), (15, 5.6), (15, 10.4), (13, 15), (5, 15))])
    for side in (-1, 1):
        v.box(p["glass"], side * 3.3, 14.4, 10.8, 4.6, .7, 2.6, rot=(22, 0, 0), bevel=0)
        v.box(p["lamp"], side * 4.8, 15.2, 6.6, 1.6, .7, 1.2, bevel=0)
    v.box(p["team"], 0, 9, 15, 10, 5, .6)
    v.cyl(p["shade"], 0, -7, 6.6, 4, 2.4)
    at = lambda x, y, z: (x, y - 6, 13.6 + z + y * .34)
    v.hull(p["light"], [at(x, y, z) for x in (-6.2, 6.2) for y in (-9, 9) for z in (-3.8, 3.8)])
    for x in (-3.9, 0, 3.9):
        for z in (-1.7, 1.8):
            v.rod(p["dark"], at(x, 8.6, z), at(x, 9.5, z), 1.45)
            if v.b.fire == 0 or (v.b.fire == 2 and x < 0):
                v.rod(p["white"], at(x, 9.3, z), at(x, 10.8, z), 1.0, r2=.25)
    v.hull(p["team"], [at(x, y, z) for x in (-6.4, 6.4) for y in (-5, -2) for z in (3.8, 4.4)], .1)


def cab(v, p, y, width, z=4.6, height=8.4, length=8):
    front = y + length / 2
    v.hull(p["hull"], [(x, yy, zz) for x in (-width / 2, width / 2) for yy, zz in (
        (y - length / 2, z), (front, z), (front, z + height * .55), (front - 2.2, z + height), (y - length / 2, z + height))])
    for side in (-1, 1):
        v.box(p["glass"], side * width * .23, front - .9, z + height * .6, width * .38, .7, height * .34,
              rot=(40, 0, 0), bevel=0)
        v.box(p["glass"], side * (width / 2 + .1), y, z + height * .55, .4, length * .5, height * .32, bevel=0)
        v.box(p["lamp"], side * width * .34, front + .2, z + 1, 1.5, .7, 1.1, bevel=0)
    v.box(p["team"], 0, y - 1.4, z + height, width - 3, length * .45, .6)


def mini_drone(v, p, x, y, z, size=3.0, body="dark"):
    v.box(p[body], x, y, z, size * .55, size * .55, .9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            v.rod(p["dark"], (x, y, z + .5), (x + sx * size * .6, y + sy * size * .6, z + .7), .25, segments=6)
            v.cyl(p["iron"], x + sx * size * .6, y + sy * size * .6, z + .9, size * .34, .25, segments=10)


@vehicle("swarm", "grey", turn=130, elevation=20, fires=True)
def swarm_carrier(v, t, p):
    # Swarm carrier: long 8x8 with an open honeycomb of launch cells and drones lifting off.
    wheels_(v, p, (-10.8, -4.6, 2.8, 10), 9.2, radius=2.9)
    v.box(p["shade"], 0, -.5, 3.6, 10, 29, 2.4)
    cab(v, p, 11, 13, height=8, length=7)
    v.box(p["hull"], 0, -4.6, 5.6, 14.4, 21, 4.6)
    for i in range(3):
        for j in range(5):
            x, y = -4.4 + i * 4.4, -13 + j * 4.2
            v.box(p["dark"], x, y, 10.2, 3.6, 3.4, .35, bevel=0)
            if v.b.fire == 0 or (v.b.fire == 2 and j > 2):
                v.box(p["amber"], x, y, 10.5, 1.4, 1.4, .6, bevel=0)
    for side in (-1, 1):
        v.box(p["team"], side * 7.4, -4.6, 8.4, .6, 19, 1.8, bevel=0)
    hovering = ((-4, -9, 17), (3.6, -3, 20), (-1, 2, 24))[:(3, 0, 1)[v.b.fire]]
    for i, (x, y, z) in enumerate(hovering):
        mini_drone(v, p, x, y, z + ((v.b.step + i) % 3) * .7, 3.4, "white")


@vehicle("fpvtruck", "desert", turn=128, elevation=15, fires=True)
def fpv_truck(v, t, p):
    # FPV truck: light 4x4 pickup with a tubular rack of ready FPV drones and a video mast.
    wheels_(v, p, (-8, 8.4), 8.6, radius=3.3)
    v.box(p["shade"], 0, 0, 3.8, 9, 24, 2.2)
    v.box(p["hull"], 0, 11, 5, 12.4, 6, 3.8, taper=(.92, .86))
    cab(v, p, 4, 13, z=5, height=8, length=8)
    for side in (-1, 1):
        v.box(p["hull"], side * 6, -7, 5.6, 1.4, 13, 3.4)
    v.box(p["shade"], 0, -7, 5.4, 12, 13, .8)
    for side in (-1, 1):
        for y in (-13, -1.6):
            v.rod(p["dark"], (side * 6, y, 8), (side * 6, y, 15), .45)
        v.rod(p["dark"], (side * 6, -13, 15), (side * 6, -1.6, 15), .45)
    rack = [(x, y) for y in (-10.4, -4.4) for x in (-2.8, 3.2)]
    for x, y in rack[:(4, 0, 2)[v.b.fire]]:
        mini_drone(v, p, x, y, 14.6, 4.0)
    v.box(p["team"], 0, -13.4, 8.6, 12, .8, 2)
    v.rod(p["steel"], (-4.6, -1, 8), (-4.6, -1, 25), .35)
    v.box(p["white"], -4.6, -1, 23, 2.6, .8, 2.6)


@vehicle("lancet", "olive", turn=122, elevation=14, fires=True)
def lancet_truck(v, t, p):
    # Lancet launcher: truck with a long inclined catapult rail and the X-winged munition sitting on it.
    wheels_(v, p, (-9.6, -3.4, 9.6), 8.6, radius=3.1)
    v.box(p["shade"], 0, -1, 3.8, 9, 27, 2.4)
    cab(v, p, 10, 13, height=8.4, length=7.4)
    v.box(p["hull"], 0, -6, 6, 13, 18, 2.6)
    at = lambda y: 9.5 + (y + 15) * .46
    for side in (-1, 1):
        v.rod(p["iron"], (side * 2, -15, at(-15)), (side * 2, 8, at(8)), .7)
    for y in (-8, 2):
        v.rod(p["dark"], (0, y, 8), (0, y, at(y)), .9)
    if v.b.fire != 1:
        slide = -5 if v.b.fire == 2 else 0
        body = lambda y, dz=2.2: (0, y + slide, at(y + slide) + dz)
        v.rod(p["white"], body(-10), body(3), 1.5)
        v.ball(p["glass"], 0, 3.6 + slide, at(3.6 + slide) + 2.2, 1.5)
        for y, span in ((-8.6, 6.4), (-.6, 6.4)):
            for sx in (-1, 1):
                for sz in (-.6, 1):
                    v.rod(p["light"], body(y), (sx * span, y + slide - 1.6, at(y + slide) + 2.2 + sz * span * .55), .55, segments=4)
    v.box(p["team"], 0, -14.6, 6.4, 13.2, 1.2, 2)


@vehicle("autoharv", "harvest", turn=130, elevation=15)
def auto_harvester(v, t, p):
    # Uncrewed harvester: front intake drum with teeth, big open ore hopper, sensor pod instead of a cab.
    wheels_(v, p, (-9, 2), 10.4, radius=4.2)
    v.box(p["shade"], 0, -2, 4, 13, 24, 3)
    v.wedge(p["hull"], mirrored([(6.6, -13), (6.6, 4)]), 7, mirrored([(9, -15), (9, 6)]), 14.6)
    v.box(p["dark"], 0, -4.5, 14.2, 15, 17, .8, bevel=0)
    r = __import__("random").Random(4)
    for _ in range(40):
        v.ball(p["brass"], r.uniform(-6, 6), r.uniform(-11, 2), 14.6 + r.uniform(0, 1.8), r.uniform(1, 2))
    v.box(p["team"], 0, -15.4, 11.6, 14, .8, 2.6)
    v.box(p["hull"], 0, 9.6, 6, 11, 5, 6, taper=(.8, .6))
    v.box(p["glass"], 0, 12, 9, 7, .6, 1.8, bevel=0)
    v.cyl(p["iron"], -3, 9, 12, 1.0, 1.4)
    v.cyl(p["amber"], -3, 9, 13.4, .9, 1.0)
    v.rod(p["team"], (-10, 16.4, 4), (10, 16.4, 4), 3.0, segments=14)
    for x in range(-9, 10, 3):
        for a in range(0, 360, 60):
            turn = (a - v.b.step * 20) * pi / 180 + x
            dy, dz = cos(turn) * 4.1, sin(turn) * 4.1
            v.rod(p["steel"], (x, 16.4, 4), (x, 16.4 + dy, 4 + dz), .55, r2=.15, segments=6)
    for side in (-1, 1):
        v.box(p["hull"], side * 10.8, 14, 2.6, 1.4, 8, 5.4)


@vehicle("jammer", "olive", turn=130, elevation=13)
def jammer_truck(v, t, p):
    # Electronic warfare truck: shelter with a tall mast of flat antenna panels and whip aerials.
    wheels_(v, p, (-9.4, -3.2, 9.4), 8.6, radius=3.1)
    v.box(p["shade"], 0, -1, 3.8, 9, 26, 2.4)
    cab(v, p, 9.6, 13, height=8.4, length=7.4)
    v.box(p["hull"], 0, -6.4, 6, 13.6, 16.4, 8.4)
    v.box(p["shade"], 0, -6.4, 14.4, 12, 15, .6)
    v.box(p["team"], 0, -12, 15, 12, 4, .5)
    for side in (-1, 1):
        for y in (-10, -5):
            v.box(p["dark"], side * 6.9, y, 8, .4, 3.4, 4.4, bevel=0)
            v.box(p["lamp"], side * 7.1, y, 11, .3, 1, .6, bevel=0)
    v.rod(p["steel"], (0, -4, 14), (0, -4, 29), .8)
    # The turning antenna array on the mast is a game overlay (motion.py); the cameo has fixed panels.
    if v.b.portrait:
        for x in (-5.4, 0, 5.4):
            v.box(p["white"], x, -3.6, 23 if x == 0 else 21, 3.6, 1.2, 7.4)
        v.rod(p["steel"], (-5.4, -4, 24), (5.4, -4, 24), .4)
    v.ball(p["red"], 0, -4, 31.4, .9)
    for x in (-5.6, 5.6):
        v.rod(p["dark"], (x, -13.4, 14), (x * 1.2, -15.4, 27), .25, segments=6)
