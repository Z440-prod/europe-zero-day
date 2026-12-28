"""Fixed-wing aircraft, helicopters, missiles, drones and boats, each with its own planform."""
from math import cos, pi, sin

from kit import Px, mirrored, paints
from models import model


SPIN = [(0, 0), (1, 0)]
# One loop of a jet's lights and nozzles, or of a swell under a boat.
FOUR = [(0, 0), (1, 0), (2, 0), (3, 0)]


def jet_life(v, p, span, y, z, tail, engines=(0,), r=1.4):
    """Blinking navigation lights and tail beacon, and an exhaust that pulses."""
    step = v.b.step
    for x, colour in ((-span, "red"), (span, "green")):
        v.box(p[colour] if step < 2 else p["dark"], x, y, z, 1.6, 1.8, 1.0, bevel=0)
    if step == 2:
        v.ball(p["white"], 0, tail + 3, z + 3, 1.1)
    for x in engines:
        reach = (1.6, 2.8, 2.0, 3.4)[step]
        v.rod(p["amber"], (x, tail, z), (x, tail - reach, z), r * .8, r2=.2)


def craft(name, **spec):
    def add(build):
        def run(b, m):
            p = paints(m)
            build(Px(b), p, m)
        defaults = dict(frame=64, layers={"body": ["body", "spin"]}, turn=132, elevation=8, backdrop="air", fill=(1.0, .8))
        model(name, **dict(defaults, **spec))(run)
        return build
    return add


def skin(m, name, rgb, coat=.45):
    """Paint of aircraft and ships: whatever faces up wears the player's colour, coat=None keeps rgb all over."""
    paint = m(f"skin-{name}", rgb, 0.45, 0.25, vary=0.1, scale=3, coat=coat)
    if coat is not None:
        paint["bare"] = m(f"skin-{name}-bare", rgb, 0.45, 0.25, vary=0.1, scale=3)
    return paint


def fuselage(v, mat, stations, squash=1.0, z=0.0, x=0.0, coated=False):
    """Smooth body through (y, radius) stations, in the service paint of mat unless coated."""
    if not coated:
        mat = mat.get("bare") or mat
    for (y0, r0), (y1, r1) in zip(stations, stations[1:]):
        obj = v.rod(mat, (x, y0, z), (x, y1, z), r0, r2=r1, segments=16)
    for y, r in stations[1:-1]:
        v.ball(mat, x, y, z, r, scale=(1, .5, 1))


def wing(v, mat, right, z, h=1.0):
    """right: outline of the right-hand wing from the root; mirrored to the left."""
    for side in (-1, 1):
        v.plate(mat, [(side * x, y) for x, y in right], z, h)


def fin(v, mat, x, outline, lean=0.0, thick=.7, z=0.0):
    """A vertical surface from (y, height) points, leaning outwards by lean per unit height."""
    v.hull(mat, [(x + h * lean + dx, y, z + h) for dx in (-thick / 2, thick / 2) for y, h in outline], .15)


def canopy(v, p, y, z, r, stretch=2.6):
    v.ball(p["glass"], 0, y, z, r, scale=(1, stretch, .85))


def nozzle(v, p, x, y, z, r):
    v.rod(p["iron"], (x, y, z), (x, y - 2, z), r)
    v.rod(p["amber"], (x, y - 1.9, z), (x, y - 2.2, z), r * .72)


def store(v, p, x, y, z=-1.6, length=9, r=.8, body="white"):
    v.rod(p[body], (x, y, z), (x, y + length, z), r)
    v.rod(p["red"], (x, y + length - 2, z), (x, y + length - 1.2, z), r * 1.06)
    v.ball(p["iron"], x, y + length, z, r)
    v.plate(p[body], [(x - r * 2, y), (x + r * 2, y), (x + r, y + 2), (x - r, y + 2)], z, .4)


@craft("rafale", states=FOUR)
def rafale(v, p, m):
    # Rafale: cranked delta, close-coupled canards, twin engines, single tall fin.
    paint = skin(m, "rafale", (128, 134, 140))
    fuselage(v, paint, [(-18, 2.6), (-8, 3.6), (6, 2.8), (17, 1.6), (25, .15)])
    for side in (-1, 1):
        v.box(p["dark"], side * 3, 3, -2.6, 2.2, 7, 3)
        nozzle(v, p, side * 1.8, -17.6, 0, 1.6)
        v.plate(paint, [(side * 2, 12), (side * 9, 5.6), (side * 9, 4.4), (side * 2.4, 6)], 1, .7)
        store(v, p, side * 9.4, -10, length=13)
        store(v, p, side * 17.6, -13.6, z=.4, length=10, r=.55)
    wing(v, paint, [(2, 6), (17.6, -10), (17.6, -13.4), (3, -13)], -.3)
    wing(v, p["team"], [(10, -7), (15, -9.4), (15, -11.8), (10, -11.4)], .7, .3)
    fin(v, paint, 0, [(-6, 2), (-14, 13), (-18, 13), (-17, 2)])
    fin(v, p["team"], 0, [(-13.4, 10), (-15.2, 13.2), (-17.8, 13.2), (-17.4, 10)], thick=1.0)
    canopy(v, p, 9, 2.4, 2.0)
    jet_life(v, p, 17.6, -12, .2, -18, (-1.8, 1.8))


@craft("gripen", states=FOUR)
def gripen(v, p, m):
    # Gripen: compact single-engine delta with large canards set high on the intakes.
    paint = skin(m, "gripen", (112, 136, 152))
    fuselage(v, paint, [(-16, 2.6), (-8, 3.2), (6, 2.6), (15, 1.5), (22, .15)])
    nozzle(v, p, 0, -15.6, 0, 2.2)
    for side in (-1, 1):
        v.box(paint, side * 3.2, 3, -1.8, 2.6, 8, 3.4)
        v.box(p["dark"], side * 3.2, 7.2, -1.6, 2, .5, 2.8, bevel=0)
        v.plate(paint, [(side * 3, 9), (side * 11.4, 2), (side * 11.4, -.2), (side * 3.6, 2)], 1.4, .8)
        v.plate(p["team"], [(side * 8.4, 3.8), (side * 11.2, 1.6), (side * 11.2, .2), (side * 8.4, 1.2)], 2.2, .3)
        store(v, p, side * 8, -9, length=12)
        store(v, p, side * 15.4, -12.6, z=.2, length=9, r=.55)
    wing(v, paint, [(3, 1), (15.6, -9.4), (15.6, -12.4), (2.6, -11.6)], -.3)
    fin(v, paint, 0, [(-4, 2), (-13, 12), (-16.4, 12), (-15, 2)])
    fin(v, p["team"], 0, [(-12, 9.4), (-13.6, 12.2), (-16.2, 12.2), (-15.8, 9.4)], thick=1.0)
    canopy(v, p, 8.4, 2.2, 1.9)
    jet_life(v, p, 15.6, -11, .2, -17.4, (0,), 1.9)


@craft("hv_fighter", states=FOUR)
def stealth_fighter(v, p, m):
    # Fifth generation jet: flat faceted body, trapezoid wings, twin canted fins.
    paint = skin(m, "stealth", (84, 100, 118))
    v.hull(paint, [(0, 25, 0), (-4.6, 8, 0), (4.6, 8, 0), (-7, -14, 0), (7, -14, 0), (-3.4, 4, 2.6), (3.4, 4, 2.6),
                   (-4, -13, 2), (4, -13, 2), (0, 5, -2), (0, -13, -1.6)])
    wing(v, paint, [(4, 6), (18.6, -6), (18.6, -10), (6, -13)], -.2, .9)
    wing(v, paint, [(5, -12), (12, -17.6), (12, -21), (3.6, -18)], -.2, .8)
    wing(v, p["team"], [(12, -4), (17, -7), (17, -9.4), (12, -9.8)], .7, .3)
    for side in (-1, 1):
        fin(v, paint, side * 4.6, [(-7, 1), (-14, 10.4), (-18, 10.4), (-16, 1)], lean=side * .42)
        v.box(p["team"], side * 8.8, -15.6, 8.6, .9, 3, 1.6, rot=(0, side * 23, 0))
        nozzle(v, p, side * 2.2, -15, .4, 1.6)
    canopy(v, p, 11, 2.2, 2.0, 2.9)
    jet_life(v, p, 18.6, -8, .3, -17, (-2.2, 2.2))


@craft("hv_bomber", states=FOUR, turn=152, elevation=30, bank=(0, -14))
def stealth_bomber(v, p, m):
    # Flying wing with the sawtooth trailing edge.
    paint = skin(m, "bomber", (72, 78, 92))
    right = [(0, 14), (29.5, -5), (29.5, -8), (21, -4.6), (14, -11), (8, -6.6), (0, -13)]
    v.plate(paint, right + [(-x, y) for x, y in right[-2:0:-1]], -.4, 1.4, bevel=.5)
    v.hull(paint, [(0, 13, .6), (-6, -1, .6), (6, -1, .6), (0, -10, .6), (0, 4, 4), (-3, -2, 3), (3, -2, 3)])
    for side in (-1, 1):
        v.box(p["dark"], side * 6.4, 0, .9, 3, 3.4, 1.4, taper=(.7, .7))
        v.box(p["glass"], side * 1.2, 7.4, 2.4, 1.8, 2.6, .9, rot=(14, 0, side * 14))
        v.plate(p["team"], [(side * 22, -.2), (side * 29.4, -4.8), (side * 29.4, -6.4), (side * 22, -3.4)], 1.0, .3)
    jet_life(v, p, 29.5, -6.5, .8, -12, ())


@craft("tb2", states=SPIN)
def tb2(v, p, m):
    # TB2: straight high wing, twin tail booms joined by an inverted V, pusher propeller.
    paint = skin(m, "tb2", (170, 168, 156))
    fuselage(v, paint, [(-7, 1.4), (-2, 2.8), (9, 2.6), (14, 1.6), (15.6, .4)])
    wing(v, paint, [(1, 3.6), (28, 1.8), (28, -.6), (1, -2.4)], 1.6, .9)
    wing(v, p["team"], [(21, 2), (27, 1.6), (27, -.2), (21, -.8)], 2.6, .3)
    for side in (-1, 1):
        v.rod(paint, (side * 6, 1, 1.4), (side * 6, -19, 1.4), .7)
        v.plate(paint, [(side * 6, -15), (side * 6, -19.4), (0, -19.4), (0, -16.4)], 0, .1, bevel=0)
        v.hull(paint, [(side * 6, -15, 1.4), (side * 6, -19, 1.4), (0, -16.6, 7.4), (0, -19.4, 7.4)], .15)
        store(v, p, side * 10, -2, z=0, length=7, r=.65)
        store(v, p, side * 16, -1.6, z=.2, length=6, r=.55)
    v.box(p["team"], 0, -18, 6.8, 2.4, 2.6, .8)
    v.ball(p["iron"], 0, 11, -2.6, 2.0)
    v.ball(p["glass"], 0, 12.4, -2.8, 1.1)
    swing = v.b.step * pi / 2
    v.rod(p["dark"], (-cos(swing) * 5.5, -8, -sin(swing) * 5.5), (cos(swing) * 5.5, -8, sin(swing) * 5.5), .45)


@craft("strike", states=SPIN)
def reaper(v, p, m):
    # MQ-9: bulbous nose, very long slim wing, upright V tail plus a ventral fin, heavy stores.
    paint = skin(m, "reaper", (128, 138, 148))
    fuselage(v, paint, [(-17, 1.0), (-8, 1.9), (5, 1.8), (10, 3.0), (15, 2.8), (18.4, .5)])
    wing(v, paint, [(1, 2), (29, -1.6), (29, -3.2), (1, -3.4)], 0, .8)
    wing(v, p["team"], [(22, -1), (28, -1.9), (28, -3), (22, -3.1)], .9, .3)
    for side in (-1, 1):
        v.hull(paint, [(side * .8, -12, .6), (side * .8, -16.6, .6), (side * 9.6, -17, 8), (side * 9.6, -19.4, 8)], .15)
        v.hull(p["team"], [(side * 7, -15.8, 5.8), (side * 7, -18.2, 5.8), (side * 9.8, -17, 8.2), (side * 9.8, -19.6, 8.2)], .1)
        store(v, p, side * 7, -5, length=8, r=.9, body="white")
        store(v, p, side * 13, -5, length=7, r=.7, body="iron")
    fin(v, paint, 0, [(-12, -1), (-15, -5.4), (-17, -5.4), (-16.4, -1)])
    nozzle(v, p, 0, -16.6, 0, .8)
    for a in (0, 120, 240):
        a += v.b.step * 60
        v.rod(p["dark"], (0, -18.6, 0), (cos(a * pi / 180) * 5.6, -18.6, sin(a * pi / 180) * 5.6), .4)
    v.ball(p["glass"], 0, 12, -3, 1.5)


@craft("loiter", states=SPIN)
def loiter(v, p, m):
    # One-way attack delta: triangular wing with end plates, blunt warhead nose, pusher prop.
    paint = skin(m, "loiter", (84, 92, 80))
    wing(v, paint, [(1.4, 9), (14.6, -9), (14.6, -11.6), (1.4, -10)], -.3, 1.2)
    fuselage(v, paint, [(-12, 1.4), (-6, 2.2), (9, 2.2), (13, 1.7), (15, .7)])
    v.rod(p["red"], (0, 8.4, 0), (0, 9.8, 0), 2.3)
    for side in (-1, 1):
        fin(v, paint, side * 14.6, [(-7.4, -3), (-9.4, 4), (-12.4, 4), (-12.4, -3)])
        v.plate(p["team"], [(side * 7, -.6), (side * 12, -7.6), (side * 12, -9.6), (side * 7, -8.6)], 1, .3)
    v.rod(p["iron"], (0, -12, 0), (0, -13.6, 0), .8)
    swing = v.b.step * pi / 2
    v.rod(p["dark"], (-cos(swing) * 4.4, -13.6, -sin(swing) * 4.4), (cos(swing) * 4.4, -13.6, sin(swing) * 4.4), .45)


@craft("intercept", states=SPIN)
def interceptor(v, p, m):
    # Interceptor drone: a finned bullet standing on four small motors in an X.
    paint = skin(m, "interceptor", (188, 190, 184))
    fuselage(v, paint, [(-10, 2.0), (-4, 2.8), (6, 2.6), (12, 1.5), (15, .3)])
    v.ball(p["glass"], 0, 12.6, .4, 1.5, scale=(1, 1.5, 1))
    v.rod(p["team"], (0, -3, 0), (0, .6, 0), 2.95)
    for sx in (-1, 1):
        for sz in (-1, 1):
            v.hull(paint, [(sx, -5, sz), (sx, -10, sz), (sx * 8, -10, sz * 5.6), (sx * 8, -12.4, sz * 5.6)], .15)
            v.rod(p["iron"], (sx * 8, -13, sz * 5.6), (sx * 8, -8, sz * 5.6), 1.2)
            dx, dz = v.b.step * 3.4, (1 - v.b.step) * 3.4
            v.rod(p["dark"], (sx * 8 - dx, -13.4, sz * 5.6 - dz), (sx * 8 + dx, -13.4, sz * 5.6 + dz), .3)
    nozzle(v, p, 0, -9.6, 0, 1.6)


@craft("hv_cruise", states=FOUR, turn=118, elevation=12)
def cruise_missile(v, p, m):
    # Stealth cruise missile: angular box body, pop-out wings, tail surfaces.
    paint = skin(m, "cruise", (132, 140, 126))
    v.hull(paint, [(0, 19, 0), (-2, 13, 1.8), (2, 13, 1.8), (-2.8, 12, -.6), (2.8, 12, -.6), (-2.8, -15, -.6),
                   (2.8, -15, -.6), (-2, -15, 2), (2, -15, 2), (-1.6, 12, -2), (1.6, 12, -2), (-1.6, -15, -2), (1.6, -15, -2)])
    wing(v, paint, [(2, 3), (14, -3), (14, -5.4), (2, -3.4)], .2, .7)
    wing(v, paint, [(2, -10), (7.4, -14.4), (7.4, -16.4), (2, -15)], .2, .6)
    fin(v, paint, 0, [(-10, 2), (-13.6, 7), (-16, 7), (-15, 2)])
    wing(v, p["team"], [(9, -.6), (13, -2.6), (13, -4.6), (9, -4.4)], 1, .3)
    v.box(p["dark"], 0, -1, -3.4, 3, 6, 1.6, taper=(.8, .8))
    v.rod(p["red"], (0, 9, 0), (0, 10.4, 0), 2.9)
    nozzle(v, p, 0, -15, 0, 1.6)
    jet_life(v, p, 14, -4.4, .4, -17, (0,), 1.5)


def hyper(v, p, m, up):
    paint = skin(m, "hyper", (210, 206, 196))
    sign = 1 if up else -1
    v.hull(paint, [(0, sign * 17, 0), (-2.6, sign * 4, 0), (2.6, sign * 4, 0), (0, sign * 4, 2.6), (0, sign * 4, -1.4),
                   (-4.4, -sign * 6, 0), (4.4, -sign * 6, 0), (0, -sign * 6, 2.4), (0, -sign * 6, -1.4)])
    fuselage(v, p["iron"], [(-sign * 17, 2.3), (-sign * 6, 2.3), (-sign * 5, 1.6)])
    v.rod(p["red"], (0, -sign * 9, 0), (0, -sign * 7.4, 0), 2.5)
    wing(v, p["iron"], [(1.6, -sign * 11), (6, -sign * 16), (6, -sign * 18), (1.6, -sign * 16)], -.2, .6)
    v.rod(p["amber"], (0, -sign * 17, 0), (0, -sign * 18.6, 0), 1.6, r2=.6)


model("hv_hyper", frame=40, directions=("up", "down"), layers={"body": ["body"]}, turn=118, elevation=12,
      backdrop="space")(lambda b, m: hyper(Px(b), paints(m), m, True))


def rotor(v, p, y, z):
    """The mast and hub; the turning blades are a game overlay (motion.py)."""
    v.cyl(p["iron"], 0, y, z - 2.4, 1.0, 2.8)
    v.cyl(p["steel"], 0, y, z + .2, 1.3, .9)


def tail_rotor(v, p, x, y, z, r=4.4):
    for a in (20, 110, 200, 290):
        a += v.b.step * 45
        v.rod(p["dark"], (x, y, z), (x, y + cos(a * pi / 180) * r, z + sin(a * pi / 180) * r), .45, segments=6)


def pods(v, p, x, y, z, r=1.5, length=6):
    v.rod(p["iron"], (x, y, z), (x, y + length, z), r)
    v.rod(p["dark"], (x, y + length, z), (x, y + length + .4, z), r * .8)


def attack_heli(v, p, m, paint, nose_gun=True, mast=False, width=2.6, span=10.5):
    fuselage(v, paint, [(-23, .8), (-9, 1.5), (-5, width + .6), (3, width + .4), (11, width * .7), (16, .7)], coated=True)
    for y, z in ((3.4, 3.0), (9, 1.8)):
        v.ball(p["glass"], 0, y, z, width * .82, scale=(.9, 1.45, .9))
    fin(v, paint, 0, [(-18, 0), (-23, 9), (-25.4, 9), (-23.4, -.5)])
    fin(v, p["team"], 0, [(-21.6, 6.4), (-23, 9.2), (-25.6, 9.2), (-24.8, 6.4)], thick=1.1)
    v.plate(paint, [(-6, -20), (6, -20), (6, -22.4), (-6, -22.4)], .2, .6)
    tail_rotor(v, p, 1.2, -23.4, 6.4)
    for side in (-1, 1):
        v.box(paint, side * (width + 1), -3, 1.2, 3.4, 8, 3, taper=(.8, .7))
        nozzle(v, p, side * (width + 1.4), -6.8, 2.8, 1.1)
        v.plate(paint, [(side * 2, 2), (side * span, 1), (side * span, -1.8), (side * 2, -2.6)], -.8, .9)
        v.box(p["team"], side * (span - 1), -.4, 0, 2, 2.6, .4)
        pods(v, p, side * (span - 3.6), -3, -2.4)
        for dx in (-.8, .8):
            v.rod(p["iron"], (side * span + dx, -3, -2.4), (side * span + dx, 2.4, -2.4), .65)
        v.rod(p["dark"], (side * 3.6, -3, -6), (side * 3.6, 9, -6), .45)
        for y in (-1, 7):
            v.rod(p["dark"], (side * 1.6, y, -2), (side * 3.6, y, -6), .4)
    if nose_gun:
        v.ball(p["iron"], 0, 11.6, -2.6, 1.4)
        v.rod(p["dark"], (0, 11.6, -2.8), (0, 19, -3.2), .5)
    if mast:
        v.ball(p["shade"] if "shade" in p else paint, 0, -1, 10.4, 2.3, scale=(1, 1, .6))
    rotor(v, p, -1, 7.6)


@craft("heli", elevation=6, states=SPIN)
def heli(v, p, m):
    # AH-64: broad tandem cockpit, heavy weapon wings and the mast radar dome.
    attack_heli(v, p, m, skin(m, "apache", (84, 96, 68)), mast=True, width=2.8, span=11.6)


@craft("mangusta", elevation=6, states=SPIN)
def mangusta(v, p, m):
    # A129: very slim body, pointed sensor nose, mast sight, narrow stub wings.
    paint = skin(m, "mangusta", (128, 118, 80))
    attack_heli(v, p, m, paint, nose_gun=False, width=2.0, span=9)
    v.hull(paint, [(-1.4, 13, -1), (1.4, 13, -1), (0, 19.6, -.6), (0, 13, 1.2), (0, 13, -2.4)])
    v.ball(p["glass"], 0, 19, -.8, 1.0)
    v.cyl(p["iron"], 0, -1, 8.6, .7, 3)
    v.box(p["iron"], 0, -1, 11, 2.4, 2.4, 2)


@craft("atak", elevation=6, states=SPIN)
def atak(v, p, m):
    # T129: the Mangusta layout enlarged, long upturned nose, chin turret, desert paint.
    paint = skin(m, "atak", (164, 142, 98))
    attack_heli(v, p, m, paint, width=2.4, span=10.4)
    v.hull(paint, [(-2, 12, -1.4), (2, 12, -1.4), (0, 21, .2), (-1.4, 12, 1.4), (1.4, 12, 1.4)])
    v.rod(p["dark"], (0, 20, .2), (0, 24, .4), .3)


@craft("hv_gunship", elevation=6, states=SPIN)
def gunship(v, p, m):
    # Hind-style flying tank: fat troop body, two bubble canopies, drooped wings, five-blade rotor.
    paint = skin(m, "hind", (86, 100, 78))
    fuselage(v, paint, [(-23, 1.0), (-10, 2.2), (-6, 4.6), (5, 4.6), (12, 3.2), (17, 1.0)], coated=True)
    for y, z, r in ((9.4, 3.8, 2.7), (14.6, 1.6, 2.5)):
        v.ball(p["glass"], 0, y, z, r, scale=(1, 1.15, 1))
    fin(v, paint, 0, [(-17, 0), (-23, 11), (-26, 11), (-23.6, -1)])
    fin(v, p["team"], 0, [(-21.4, 8), (-23, 11.2), (-26.2, 11.2), (-25.2, 8)], thick=1.2)
    tail_rotor(v, p, -1.4, -23.6, 8, 5)
    v.plate(paint, [(-7, -18), (7, -18), (7, -21), (-7, -21)], .4, .7)
    for side in (-1, 1):
        v.hull(paint, [(side * 3, 3, 1), (side * 3, -4, 1), (side * 15, 0, -3), (side * 15, -3.6, -3),
                       (side * 3, 3, 2.2), (side * 15, 0, -2.2)], .2)
        v.box(p["team"], side * 11, -1.6, -.6, 3, 3, .5, rot=(0, side * 18, 0))
        pods(v, p, side * 8, -5, -3.6, 1.9, 7)
        pods(v, p, side * 12.6, -5, -4.8, 1.7, 7)
        v.box(paint, side * 3.6, -1, 3, 3.4, 10, 3.6, taper=(.7, .8))
        nozzle(v, p, side * 4, -5.6, 5, 1.2)
        v.rod(p["dark"], (side * 4.6, 2, -7.6), (side * 3, 1, -3), .5)
        v.rod(p["rubber"], (side * 3.8, 2.4, -7.8), (side * 5.6, 2.4, -7.8), 1.7)
    v.rod(p["dark"], (0, 17, -2), (0, 22, -2.6), .9)
    rotor(v, p, 0, 10.4)


@craft("tran", elevation=6)
def transport(v, p, m):
    # Chinook: long box fuselage between two tall rotor pylons with tandem rotors.
    paint = skin(m, "chinook", (90, 104, 82))
    v.hull(paint, [(x, y, z) for x in (-4.6, 4.6) for y, z in ((-17, -2), (-19, 3), (-15, 5), (14, 5), (18, 1), (16, -3), (-12, -3.6))])
    for side in (-1, 1):
        v.box(paint, side * 5.4, -4, -3.4, 2.4, 20, 3.4, taper=(.7, .9))
        for y in (-7, -1, 5):
            v.box(p["glass"], side * 4.7, y, 1.4, .3, 2.2, 2, bevel=0)
        v.box(p["team"], side * 4.8, -13, .4, .4, 4, 3, bevel=0)
        nozzle(v, p, side * 4.6, -15, 7, 1.7)
        for y in (-13, 11):
            v.rod(p["rubber"], (side * 4.6, y, -5.2), (side * 6.4, y, -5.2), 1.7)
    v.box(p["glass"], 0, 16.4, .6, 7.4, 1.8, 2.8, rot=(38, 0, 0), bevel=.6)
    v.hull(paint, [(x, y, z) for x in (-2, 2) for y, z in ((-19, 3), (-17, 13), (-13, 13), (-9, 4))])
    v.hull(paint, [(x, y, z) for x in (-2, 2) for y, z in ((15, 4), (13, 8), (10, 8), (8, 4))])
    v.box(p["team"], 0, 0, 5, 6, 8, .5)
    rotor(v, p, 11.5, 9.8)
    rotor(v, p, -15, 15)


@craft("scout", frame=40, phases=3, elevation=24, turn=150, backdrop="field", lift=.5)
def scout(v, p, m):
    # Folding reconnaissance quadcopter with a gimbal camera.
    paint = skin(m, "scout", (182, 186, 188))
    v.hull(paint, [(x, y, z) for x in (-2.6, 2.6) for y, z in ((-5, 0), (4, 0), (6, 1), (3, 3), (-5, 3))])
    v.box(p["team"], 0, -1.4, 3, 3.6, 4.6, .8)
    v.ball(p["iron"], 0, 5.6, -1.4, 1.7)
    v.ball(p["glass"], 0, 6.8, -1.5, 1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tip = (sx * 8.4, sy * 7.4, 2.4)
            v.rod(paint, (sx * 2, sy * 3, 1.6), tip, .8)
            v.cyl(p["dark"], tip[0], tip[1], 1.6, 1.2, 2.2)
            for blade in (0, 90):
                obj = v.on("spin").box(p["grey"], tip[0], tip[1], 4.0 + blade * .0004, 8.6, .9, .25,
                                      rot=(0, 0, blade), bevel=0)
                v.b.spinners.append((obj, blade, 30 * (sx * sy)))
        v.rod(p["dark"], (sx * 3, -1, 0), (sx * 4.6, -1, -3), .35)


def hull_boat(v, mat, length, beam, z, depth):
    half = length / 2
    v.hull(mat, [(0, half, z + depth), (0, half - 5, z), (-beam, half - 12, z + depth), (beam, half - 12, z + depth),
                 (-beam, -half, z + depth), (beam, -half, z + depth), (-beam * .7, -half, z), (beam * .7, -half, z),
                 (-beam * .7, half - 12, z), (beam * .7, half - 12, z)])


def boat(name, **spec):
    return craft(name, **dict(dict(backdrop="sea", elevation=17, turn=125), **spec))


@boat("sea", states=FOUR, rock=(3.0, 5.0))
def sea_drone(v, p, m):
    # Small one-way boat: short wide planing hull loaded with explosives and contact fuses.
    paint = skin(m, "usv", (108, 116, 122))
    hull_boat(v, paint, 26, 6, 0, 3.4)
    v.box(p["team"], 0, -6, 3.4, 9, 8, 1)
    for x in (-2.4, 2.4):
        v.rod(p["sand"], (x, -2, 5), (x, 4, 5), 1.9)
        v.rod(p["red"], (x, 4, 5), (x, 5.2, 5), 1.2)
    for x in (-1.4, 1.4):
        v.rod(p["dark"], (x, 8, 4), (x * 2.4, 15, 6), .35)
    v.rod(p["dark"], (0, -7, 4), (0, -7, 12), .5)
    v.ball(p["glass"], 0, -7, 12.4, 1.3)
    for side in (-1, 1):
        v.box(p["rubber"], side * 5.8, -5, 2.6, .9, 14, 1.2)


@boat("magura", states=FOUR, rock=(2.0, 4.5))
def magura(v, p, m):
    # Magura: long low dagger hull, satellite dome, camera mast and two missile tubes.
    paint = skin(m, "magura", (66, 74, 82))
    hull_boat(v, paint, 38, 5, 0, 3)
    v.wedge(paint, mirrored([(3.6, -12), (3.6, 0), (1.6, 7)]), 3, mirrored([(2.6, -11), (2.6, -1), (.8, 4)]), 5.4)
    v.ball(p["white"], 0, -8, 6, 2.6, scale=(1, 1, .7))
    v.rod(p["dark"], (0, -3, 5), (0, -3, 12), .5)
    v.box(p["iron"], 0, -3, 12, 2.4, 2.4, 2)
    v.box(p["glass"], 0, -1.7, 12.4, 1.6, .3, 1.2, bevel=0)
    for side in (-1, 1):
        v.rod(p["iron"], (side * 3.2, -15, 5), (side * 3.2, -4, 7.4), 1.4)
        v.rod(p["red"], (side * 3.2, -4, 7.4), (side * 3.2, -3.2, 7.6), 1.1)
    v.box(p["team"], 0, -16, 3, 8, 3.4, .6)
    v.box(p["team"], 0, 4, 4.4, 3, 4, .5)


@boat("s80", states=FOUR, rock=(1.0, 3.0), turn=118, elevation=10)
def submarine(v, p, m):
    # S-80: smooth teardrop hull, tall fin with dive planes, periscopes and X rudder.
    paint = m("skin-sub", (58, 66, 76), 0.35, 0.45, vary=0.12, coat=.45)
    fuselage(v, paint, [(-28, .6), (-20, 3), (-8, 5.2), (14, 5.2), (21, 4.2), (24.6, 1.6)], z=2)
    v.box(p["dark"], 0, 1, 6.6, 6, 30, .8, taper=(.6, .96))
    v.hull(paint, [(x, y, z) for x, y, z in ((-1.8, 0, 6), (1.8, 0, 6), (0, 11.6, 6), (-1.6, -.4, 14), (1.6, -.4, 14), (0, 9.6, 14))])
    v.plate(paint, [(-7, 4), (7, 4), (7, 6.4), (-7, 6.4)], 10, .7)
    v.box(p["team"], 0, 3.6, 14, 2.8, 5, .7)
    for x, y, h in ((0, 6, 6), (0, 3, 4.4)):
        v.rod(p["steel"], (x, y, 14), (x, y, 14 + h), .45)
    for a in (45, 135, 225, 315):
        c, s = cos(a * pi / 180), sin(a * pi / 180)
        v.hull(paint, [(c * 1.6, -20, 2 + s * 1.6), (c * 1.6, -25, 2 + s * 1.6), (c * 8, -23, 2 + s * 8),
                       (c * 8, -26, 2 + s * 8)], .1)
    v.rod(p["brass"], (0, -28, 2), (0, -30, 2), 1.2)
