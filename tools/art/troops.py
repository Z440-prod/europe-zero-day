"""Jointed soldiers. One skeleton drives the small sprites (stockier, to read at 15 pixels) and the cameo portraits."""
from math import cos, pi, sin

from mathutils import Vector

from kit import paints
from models import model

# Uniform, plate carrier, helmet.
KITS = {
    "e1": ((96, 100, 64), (68, 70, 46), (82, 88, 56)),
    "e3": ((124, 108, 76), (90, 76, 52), (108, 98, 68)),
    "e6": ((82, 88, 92), (176, 108, 40), (214, 166, 46)),
    "operator": ((88, 96, 106), (48, 54, 60), (64, 72, 78)),
    "sniper": ((86, 92, 54), (60, 68, 40), (80, 86, 50)),
    "elite": ((74, 78, 62), (40, 42, 36), (52, 56, 42)),
}


def cloth(m, name, rgb, mottled=True):
    dark = tuple(int(v * .62) for v in rgb)
    light = tuple(min(255, int(v * 1.25)) for v in rgb)
    return m(f"cloth-{name}-{rgb}", rgb, 0.9, camo=(dark, light) if mottled else (), scale=16)


def soldier(b, m, kind, at=(0, 0), pose="stand", phase=0.0, chunk=1.0, height=1.0, face=0.0, tag=True):
    """Build a soldier facing +Y at (x, y). pose: stand, run, aim, kneel, work, control. Units are cells."""
    p = paints(m)
    uniform_rgb, vest_rgb, helmet_rgb = KITS[kind]
    uniform = cloth(m, "u", uniform_rgb)
    vest = cloth(m, "v", vest_rgb, kind not in ("e6",))
    helmet = cloth(m, "h", helmet_rgb, kind in ("e1", "e3"))
    skin = m("skin", (182, 126, 92), 0.6, vary=0.1)
    boot = m("boot", (44, 36, 28), 0.8)
    gun = m("gunmetal", (30, 31, 32), 0.4, 0.6)
    team = p["team"]
    c, s = cos(face), sin(face)

    def w(x, y, z):
        return (at[0] + x * c - y * s, at[1] + x * s + y * c, z * height)

    def limb(mat, points, radii):
        b.limb(mat, [w(*q) for q in points], [r * chunk for r in radii])

    def ball(mat, point, radius, scale=(1, 1, 1)):
        b.ball(mat, radius * chunk, w(*point), scale=scale, rot=(0, 0, face * 180 / pi))

    def box(mat, size, point, rot=(0, 0, 0), bevel=.012, taper=(1, 1)):
        b.box(mat, size, w(*point), rot=(rot[0], rot[1], rot[2] + face * 180 / pi), bevel=bevel, taper=taper)

    bob = .025 * abs(sin(phase)) if pose == "run" else 0
    hip = .40 + bob
    lean = .09 if pose == "run" else .04 if pose == "aim" else 0
    if pose == "kneel":
        hip = .25
    chest = (0, lean, hip + .24)
    neck = (0, lean * 1.5, hip + .32)
    head = (0, lean * 1.7 + (.015 if pose == "aim" else 0), hip + .43)

    # Legs.
    for side in (-1, 1):
        top = (side * .065, 0, hip)
        if pose == "run":
            swing = sin(phase) * side
            lift = max(0, cos(phase) * side)
            knee = (side * .07, .14 * swing + .03, .22 + .05 * lift)
            foot = (side * .075, .24 * swing - .10 * lift, .045 + .14 * lift)
        elif pose == "kneel":
            knee, foot = ((-.09, .19, .26), (-.09, .17, .045)) if side < 0 else ((.08, -.02, .05), (.08, -.22, .05))
        elif pose == "aim":
            knee = (side * .10, .07 * -side, .22)
            foot = (side * .12, .13 * -side, .045)
        else:
            knee = (side * .085, .015, .22)
            foot = (side * .095, 0, .045)
        limb(uniform, [top, knee, (foot[0], foot[1], foot[2] + .02)], [.062, .047, .036])
        ball(boot, (foot[0], foot[1] + .03, foot[2]), .045, (1, 1.6, .9))
        box(vest, (.075 * chunk, .07 * chunk, .06), (knee[0], knee[1] + .035 * chunk, knee[2]))

    # Torso, plate carrier, pouches.
    limb(uniform, [(0, 0, hip + .01), (0, lean * .5, hip + .13), chest], [.085, .095, .11])
    ball(vest, (0, lean * .7, hip + .18), .112 if kind == "e6" else .125, (1.04, .82, 1.18))
    for x in (-.075, 0, .075):
        box(helmet, (.062, .05, .082), (x * chunk, lean + .10 * chunk, hip + .12), bevel=.012)
    box(boot, (.21 * chunk, .15 * chunk, .035), (0, 0, hip + .02))
    if kind in ("operator", "e6", "sniper"):
        box(vest if kind != "e6" else p["iron"], (.17 * chunk, .10 * chunk, .22), (0, -.13 * chunk, hip + .2),
            bevel=.04)

    # Head: face, goggles or glasses, helmet with rails and ear protection.
    limb(skin, [neck, (head[0], head[1], head[2] - .04)], [.038, .038])
    ball(skin, head, .072, (.92, .95, 1.12))
    ball(skin, (head[0], head[1] + .068 * chunk, head[2] - .012), .016, (1, 1, 1.5))
    box(skin, (.075 * chunk, .03, .04), (head[0], head[1] + .035 * chunk, head[2] - .06), bevel=.014)
    box(gun, (.118 * chunk, .025, .03), (head[0], head[1] + .064 * chunk, head[2] + .012))
    for side in (-1, 1):
        ball(gun, (side * .074 * chunk, head[1] - .01, head[2] - .008), .034, (.6, 1, 1.25))
    if kind == "sniper":
        b.ball(helmet, .115 * chunk, w(head[0], head[1] - .03, head[2] + .025), scale=(1, 1.05, .9), rough=.45, seed=3)
        b.ball(vest, .14 * chunk, w(0, -.04, hip + .27), scale=(1.15, .8, .9), rough=.55, seed=8)
    else:
        ball(helmet, (head[0], head[1] - .012, head[2] + .037), .091, (1, 1.08, .78))
        b.torus(helmet, .08 * chunk, .016 * chunk, w(head[0], head[1] - .012, head[2] + .038))
        if kind != "e6":
            box(gun, (.035, .025, .045), (head[0], head[1] + .086 * chunk, head[2] + .07))
    if tag:
        ball(team, (head[0], head[1] - .02, head[2] + .085), .05 if chunk > 1.2 else .026, (1.2, 1.2, .6))

    # Arms and whatever they hold.
    shoulder = lambda side: (side * .135 * (1 + (chunk - 1) * .6), lean, hip + .26)
    for side in (-1, 1):
        ball(team, shoulder(side), .057 if chunk > 1.2 else .048)

    def arm(side, elbow, hand):
        limb(uniform, [shoulder(side), elbow, hand], [.047, .036, .028])
        ball(boot, hand, .034)

    weapon = {"e1": "rifle", "elite": "rifle", "e3": "launcher", "sniper": "sniper"}.get(kind)
    if weapon == "launcher":
        z, y = hip + .37, lean
        b.rod(helmet, w(.105, y - .28, z), w(.105, y + .36, z + .012), .048 * chunk, smooth=True)
        b.rod(gun, w(.105, y + .34, z + .012), w(.105, y + .43, z + .013), .068 * chunk, smooth=True)
        b.rod(gun, w(.105, y - .34, z - .001), w(.105, y - .27, z), .062 * chunk, smooth=True)
        box(gun, (.05, .11, .09), (.175 * chunk, y + .12, z + .02))
        arm(1, (.22, y + .02, hip + .16), (.11, y + .12, z - .075))
        arm(-1, (-.12, y + .17, hip + .14), (.07, y + .26, z - .055))
    elif weapon:
        aiming = pose in ("aim", "kneel")
        if aiming:
            stock, muzzle = Vector((.085, lean + .05, hip + .325)), Vector((.02, lean + .53, hip + .35))
        else:
            stock, muzzle = Vector((.14, -.02, hip + .14)), Vector((-.13, .33, hip + .23))
        along = lambda f, dz=0: tuple(stock.lerp(muzzle, f) + Vector((0, 0, dz)))
        long = 1.28 if weapon == "sniper" else 1.0
        b.rod(gun, w(*along(0)), w(*along(.22)), .034 * chunk, radius2=.022 * chunk)
        b.rod(gun, w(*along(.2)), w(*along(.64)), .033 * chunk)
        b.rod(gun, w(*along(.64)), w(*along(long)), .014 * chunk)
        b.rod(gun, w(*along(long - .09)), w(*along(long + .02)), .022 * chunk)
        b.rod(gun, w(*along(.42, -.02)), w(*along(.45, -.14)), .024 * chunk)
        b.rod(gun, w(*along(.24, .065)), w(*along(.5 if weapon == "rifle" else .62, .065)), .026 * chunk)
        arm(1, (.21, lean - .02, hip + .13), along(.3, -.06))
        arm(-1, (-.14, lean + .14, hip + .12), along(.62, -.045))
    elif kind == "operator":
        for side in (-1, 1):
            arm(side, (side * .19, lean + .02, hip + .08), (side * .09, lean + .17, hip + .13))
        box(gun, (.26, .08, .11), (0, lean + .2, hip + .14), rot=(35, 0, 0))
        box(p["lamp"], (.11, .012, .07), (0, lean + .17, hip + .175), rot=(-55, 0, 0), bevel=0)
        for side in (-1, 1):
            b.rod(gun, w(side * .1, lean + .2, hip + .18), w(side * .14, lean + .24, hip + .34), .008)
    else:  # engineer: tool case and wrench
        arm(1, (.2, lean, hip + .08), (.19, lean + .03, hip - .1))
        box(p["red"], (.11 * chunk, .22, .15), (.21 * chunk, lean + .04, hip - .2))
        box(p["steel"], (.03, .14, .03), (.21 * chunk, lean + .04, hip - .1))
        arm(-1, (-.2, lean + .08, hip + .1), (-.13, lean + .2, hip + .2))
        b.rod(p["steel"], w(-.13, lean + .2, hip + .14), w(-.13, lean + .24, hip + .38), .02 * chunk)
        b.torus(p["steel"], .04, .016, w(-.13, lean + .245, hip + .41), rot=(90, 0, 0), arc=280)


def muzzle_flash(b, m, at):
    glow = m("flash", (255, 190, 70), glow=4.0)
    b.ball(glow, .05, at, scale=(.8, 2.2, .8), rough=.6, seed=2)


def troop(name, spots, **spec):
    def build(b, m, pose="stand", phase=0.0, chunk=1.42, height=1.2, fire=0):
        for i, (x, y) in enumerate(spots):
            stance = "aim" if pose == "shoot" else pose
            soldier(b, m, name, (x, y), stance, phase + i * 2.1, chunk, height)
            if pose == "shoot" and fire % 2 == i % 2 and name not in ("e6", "operator"):
                muzzle_flash(b, m, (x + .02 * chunk, y + (.66 if name != "e3" else .5), (.72 if name != "e3" else .80) * height))

    def portrait(b, m):
        if name == "e1":
            soldier(b, m, "e1", (0, 0), "aim", chunk=1.05, tag=False)
            soldier(b, m, "e1", (-.42, .5), "aim", chunk=1.05, tag=False)
        elif name == "e3":
            soldier(b, m, "e3", (0, 0), "aim", chunk=1.08, tag=False)
        elif name == "sniper":
            soldier(b, m, "sniper", (0, 0), "kneel", chunk=1.05, tag=False)
        else:
            soldier(b, m, name, (0, 0), "stand", chunk=1.08, tag=False)

    defaults = dict(frame=40, shadow=True, infantry=True, layers={"body": ["body"]}, turn=108, elevation=2, lens=85,
                    backdrop="forest", crop=(.38, 1.0), portrait=portrait)
    model(name, **dict(defaults, **spec))(build)


troop("e1", ((.01, .19), (-.25, -.13), (.25, -.1)))
troop("e3", ((0, 0),), crop=(.42, 1.0), turn=112)
troop("e6", ((0, 0),), turn=155, crop=(.40, 1.0), backdrop="city")
troop("operator", ((0, 0),), turn=152, crop=(.42, 1.0))
troop("sniper", ((0, 0),), turn=112, crop=(.2, 1.0))
