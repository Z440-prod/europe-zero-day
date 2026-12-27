"""Cameo-only compositions for doctrines, support powers and cyber actions: one distinct scene each."""
from math import cos, pi, sin, tau
import random

from kit import Builder, Px, mirrored, paints
import models
from models import model


def scene(name, **spec):
    def add(build):
        defaults = dict(cameo_only=True, turn=0, elevation=6, backdrop="dusk", lens=70, fill=(1.0, .8))
        model(name, **dict(defaults, **spec))(lambda b, m: build(b, m, paints(m)))
        return build
    return add


def place(b, m, name, loc=(0, 0, 0), turn=0, scale=1.0, tilt=(0, 0), **pose):
    """Add another model to the scene, moved, turned and tilted as one piece."""
    other = Builder()
    models.MODELS[name]["build"](other, m, **pose)
    for key, empty in other.groups.items():
        empty.location = loc
        empty.rotation_euler = (tilt[0] * pi / 180, tilt[1] * pi / 180, turn * pi / 180)
        empty.scale = (scale,) * 3
        b.groups[f"{name}-{len(b.groups)}-{key}"] = empty


def glow(m, name, rgb, strength=2.2):
    return m(f"glow-{name}", rgb, glow=strength)


def smoke_trail(b, m, start, end, n=14, r=.09, seed=1, rgb=(224, 220, 212)):
    puff = m(f"puff-{rgb}", rgb, 1.0, vary=.15, scale=3)
    rng = random.Random(seed)
    for i in range(n):
        f = i / (n - 1)
        point = [a + (z - a) * f + rng.uniform(-.03, .03) * (1 + 3 * f) for a, z in zip(start, end)]
        b.ball(puff, r * (.5 + 1.5 * f), point, rough=.4, seed=i + seed)


def bolt(b, m, points, r=.018, rgb=(150, 215, 255)):
    rng = random.Random(len(points) + int(points[0][0] * 90))
    mat = glow(m, f"bolt{rgb}", rgb, 4)
    for a, z in zip(points, points[1:]):
        previous = a
        for i in range(1, 5):
            f = i / 4
            point = [p + (q - p) * f + (rng.uniform(-.07, .07) if i < 4 else 0) for p, q in zip(a, z)]
            b.rod(mat, previous, point, r)
            previous = point


def rack(b, p, x, y, w=.5, h=1.4, lamp="lamp", seed=0):
    rng = random.Random(seed)
    b.box(p["iron"], (w, .35, h), (x, y, h / 2), bevel=.02)
    for i in range(int(h / .11)):
        z = .09 + i * .11
        b.box(p["dark"], (w * .86, .03, .08), (x, y - .18, z), bevel=0)
        for k in range(3):
            if rng.random() < .65:
                b.box(p[lamp] if rng.random() < .8 else p["amber"], (.035, .02, .025),
                      (x - w * .34 + k * .07, y - .2, z), bevel=0)


def monitor(b, m, p, x, y, z, w, h, screen, turn=0, lines=True, seed=0):
    rng = random.Random(seed)
    c, s = cos(turn * pi / 180), sin(turn * pi / 180)
    at = lambda dx, dy, dz: (x + dx * c - dy * s, y + dx * s + dy * c, z + dz)
    b.box(p["dark"], (w + .08, .07, h + .08), at(0, 0, 0), rot=(0, 0, turn))
    b.box(screen, (w, .03, h), at(0, -.04, 0), rot=(0, 0, turn), bevel=0)
    if lines:
        ink = glow(m, "ink", (190, 250, 255), 1.6)
        for i in range(int(h / .09) - 1):
            length = rng.uniform(.25, .85) * w
            b.box(ink, (length, .012, .028), at(-w * .44 + length / 2, -.062, h * .4 - i * .09), rot=(0, 0, turn), bevel=0)
    b.rod(p["iron"], at(0, .03, -h / 2 - .18), at(0, .03, -h / 2), .045)
    b.box(p["iron"], (w * .5, .24, .04), at(0, 0, -h / 2 - .2), rot=(0, 0, turn))


def circuit(b, m, p, size=2.0, seed=2, trace=(196, 160, 70)):
    board = m("pcb", (26, 82, 58), 0.5, 0.2, vary=.2)
    gold = m(f"trace{trace}", trace, 0.3, 0.8)
    rng = random.Random(seed)
    b.box(board, (size, size, .08), (0, 0, -.04))
    for _ in range(46):
        x, y = rng.uniform(-.46, .46) * size, rng.uniform(-.46, .46) * size
        length = rng.uniform(.1, .5)
        horizontal = rng.random() < .5
        b.box(gold, (length, .022, .012) if horizontal else (.022, length, .012), (x, y, .005), bevel=0)
        b.cyl(gold, .03, .02, (x, y, .01))
    for _ in range(12):
        x, y = rng.uniform(-.45, .45) * size, rng.uniform(-.45, .45) * size
        if abs(x) + abs(y) > .55:
            b.box(p["dark"], (rng.uniform(.14, .3), rng.uniform(.14, .26), .08), (x, y, .04))


def padlock(b, m, at, s=1.0, body=(204, 158, 48), shut=True):
    x, y, z = at
    gold = m(f"lock{body}", body, 0.25, 0.9, vary=.08)
    steel = m("lock-steel", (178, 186, 196), 0.18, 1.0)
    dark = m("dark", (34, 36, 36), 0.55, 0.3)
    b.box(gold, (.8 * s, .3 * s, .66 * s), (x, y, z), bevel=.09 * s)
    lift = 0 if shut else .16
    b.torus(steel, .27 * s, .075 * s, (x, y, z + (.5 + lift) * s), rot=(90, 0, 0), arc=180)
    b.rod(steel, (x - .27 * s, y, z + (.28 + lift) * s), (x - .27 * s, y, z + (.52 + lift) * s), .075 * s)
    b.rod(steel, (x + .27 * s, y, z + .28 * s), (x + .27 * s, y, z + (.52 + lift) * s), .075 * s)
    b.cyl(dark, .09 * s, .04 * s, (x, y - .16 * s, z + .05 * s), rot=(90, 0, 0))
    b.box(dark, (.06 * s, .04 * s, .2 * s), (x, y - .16 * s, z - .1 * s), bevel=0)


@scene("cyber", backdrop="night-blue", turn=0, elevation=8, fill=(1.05, .84))
def cyber(b, m, p):
    # A hooded operator seen over the shoulder, facing a wall of screens.
    screen = glow(m, "screen", (24, 84, 160), 1.0)
    monitor(b, m, p, 0, .55, .72, .9, .58, screen, seed=1)
    monitor(b, m, p, -.86, .34, .66, .66, .46, screen, turn=28, seed=2)
    monitor(b, m, p, .86, .34, .66, .66, .46, screen, turn=-28, seed=3)
    hood = m("hoodie", (66, 74, 90), 0.9, vary=.2, scale=12)
    skin = m("skin", (182, 126, 92), 0.6)
    b.ball(hood, .17, (-.1, -.36, .72), scale=(1, 1.05, 1.1))
    b.ball(skin, .1, (-.03, -.25, .7))
    b.ball(hood, .25, (-.12, -.38, .38), scale=(1.55, .8, .95))
    b.limb(hood, [(-.12, -.38, .0), (-.12, -.38, .34)], [.27, .29])
    for side in (-1, 1):
        x = -.12 + side * .36
        b.limb(hood, [(x, -.36, .4), (x + side * .12, -.18, .18), (-.04 + side * .2, .06, .2)], [.1, .08, .055])
        b.ball(skin, .055, (-.04 + side * .2, .09, .2))
    b.torus(p["dark"], .17, .028, (-.1, -.36, .77), rot=(90, 0, 24), arc=180)
    b.ball(p["red"], .06, (-.27, -.43, .73))
    b.box(p["dark"], (.7, .26, .05), (0, .1, .14), rot=(6, 0, 0))
    b.box(p["lamp"], (.6, .16, .012), (0, .1, .17), rot=(6, 0, 0), bevel=0)


@scene("cy_air", backdrop="night-teal", elevation=8, fill=(1.02, .72))
def air_gap(b, m, p):
    # A network cable physically pulled out of its socket, a spark left in the gap.
    jack = m("jack", (206, 210, 214), 0.25, 0.3)
    sheath = m("cable-blue", (38, 96, 190), 0.4)
    b.box(p["iron"], (.55, .7, .7), (.82, 0, .35), bevel=.05)
    b.box(p["dark"], (.05, .36, .3), (.55, 0, .35), bevel=0)
    for i in range(3):
        b.box(p["green" if i < 1 else "dark"], (.03, .03, .05), (.53, -.26, .2 + i * .14), bevel=0)
    b.box(jack, (.34, .24, .2), (-.34, 0, .35))
    b.box(p["brass"], (.06, .18, .05), (-.16, 0, .44), bevel=0)
    b.box(p["dark"], (.2, .28, .24), (-.6, 0, .35), bevel=.05)
    b.limb(sheath, [(-.68, 0, .35), (-.95, .02, .2), (-1.25, .1, .06), (-1.6, .3, .06)], [.085] * 4)
    bolt(b, m, [(-.12, -.05, .36), (.16, -.08, .52), (.5, -.05, .36)])
    bolt(b, m, [(.1, -.1, .46), (.2, -.14, .12)], .012)


@scene("cy_backdoor", backdrop="night-red", turn=0, elevation=4, fill=(.8, .84))
def backdoor(b, m, p):
    # A steel door left ajar in a server wall, red light and a shadowy intruder behind it.
    wall = m("door-wall", (66, 72, 82), 0.7, 0.3, vary=.2)
    for x in (-.86, .86):
        b.box(wall, (.8, .3, 1.9), (x, 0, .95))
    b.box(wall, (.96, .3, .34), (0, 0, 1.73))
    b.box(glow(m, "doorlight", (255, 70, 40), 2.6), (.94, .03, 1.56), (0, .2, .78), bevel=0)
    intruder = m("shadow", (16, 12, 14), 1.0)
    b.ball(intruder, .14, (.14, .06, 1.12), scale=(1, .5, 1.1))
    b.ball(intruder, .25, (.14, .06, .74), scale=(1.1, .4, 1.3))
    door = m("door", (116, 122, 130), 0.4, 0.7, vary=.12)
    b.box(door, (.86, .1, 1.52), (-.27, -.34, .77), rot=(0, 0, 52))
    for z in (.4, 1.2):
        b.box(p["dark"], (.6, .02, .04), (-.24, -.41, z), rot=(0, 0, 52), bevel=0)
    b.ball(p["brass"], .06, (-.06, -.64, .74))
    for x in (-.86, .86):
        for i in range(7):
            b.box(p["lamp" if i % 3 else "green"], (.3, .02, .03), (x, -.16, .2 + i * .22), bevel=0)


@scene("cy_bak", backdrop="night-teal", elevation=14, fill=(.98, .8))
def backups(b, m, p):
    # A stack of hard drives with one drawn out to show its platter.
    case = m("drive", (130, 138, 148), 0.3, 0.8)
    for i in range(4):
        b.box(case, (1.0, .72, .17), (.12 * (i % 2), 0, .1 + i * .2), bevel=.03)
        b.box(p["dark"], (.7, .02, .07), (.12 * (i % 2), -.36, .1 + i * .2), bevel=0)
        b.box(p["green"], (.06, .03, .05), (.12 * (i % 2) + .4, -.37, .1 + i * .2), bevel=0)
    platter = m("platter", (200, 210, 222), 0.08, 1.0)
    b.box(case, (1.0, .9, .09), (-.3, -.62, .05), rot=(0, 0, -12))
    b.cyl(platter, .37, .03, (-.36, -.62, .11), segments=48)
    b.cyl(p["iron"], .09, .05, (-.36, -.62, .12))
    b.rod(p["brass"], (.04, -.9, .14), (-.3, -.62, .16), .03)
    padlock(b, m, (.62, -.5, .26), .46)


@scene("cy_ddos", backdrop="night-red", elevation=10, fill=(1.08, .86))
def ddos(b, m, p):
    # One server buried under a storm of red request arrows from every side.
    rack(b, p, 0, 0, .66, 1.5, seed=3)
    red = glow(m, "arrow", (255, 62, 34), 1.8)
    rng = random.Random(9)
    for i, (dx, dz) in enumerate(((-1, .1), (1, .2), (-.9, .7), (.95, .75), (-1, -.45), (1, -.4), (-.5, .95),
                                  (.55, 1.0), (-1.35, .4), (1.35, -.05))):
        start = (dx * 1.15, -.4 - rng.uniform(0, .3), .72 + dz * .8)
        end = (dx * .44, -.28, .72 + dz * .34)
        head = [s + (e - s) * .68 for s, e in zip(start, end)]
        b.rod(red, start, head, .045)
        b.rod(red, head, end, .13, radius2=0)
    for i in range(16):
        b.ball(glow(m, "spark", (255, 200, 90), 3), .025, (rng.uniform(-.5, .5), -.3, rng.uniform(.3, 1.4)))


@scene("cy_enc", backdrop="night-blue", elevation=5, fill=(.86, .82))
def encryption(b, m, p):
    # A gold padlock snapped shut around a stream of binary.
    padlock(b, m, (0, 0, .5), 1.15)
    ink = glow(m, "binary", (80, 220, 255), 2.0)
    rng = random.Random(5)
    for row in range(8):
        for col in range(11):
            x, z = -1.35 + col * .27, .02 + row * .2
            if rng.random() < .5:
                b.box(ink, (.03, .02, .12), (x, .5, z), bevel=0)
            else:
                for dx in (-.04, .04):
                    b.box(ink, (.026, .02, .12), (x + dx, .5, z), bevel=0)
                for dz in (-.055, .055):
                    b.box(ink, (.09, .02, .026), (x, .5, z + dz), bevel=0)


@scene("cy_fw", backdrop="night-blue", elevation=10, fill=(1.04, .82))
def firewall(b, m, p):
    # A brick wall holding back a blaze.
    brick = m("fw-brick", (158, 66, 40), 0.85, vary=.35, scale=9)
    mortar = m("mortar", (150, 140, 124), 0.9)
    b.box(mortar, (2.0, .2, .86), (0, 0, .43), bevel=0)
    for row in range(6):
        for col in range(-1, 6):
            x = -.82 + col * .36 + (row % 2) * .18
            if -1 < x < 1:
                b.box(brick, (.33, .26, .12), (x, -.01, .07 + row * .145), bevel=.015)
    rng = random.Random(3)
    colours = [glow(m, "fire1", (255, 76, 12), 2.2), glow(m, "fire2", (255, 156, 22), 2.6),
               glow(m, "fire3", (255, 232, 120), 3.0)]
    for i in range(46):
        x = rng.uniform(-.92, .92)
        level = rng.choice((0, 0, 1, 1, 2))
        h = rng.uniform(.35, .85) * (1 - level * .24)
        b.cyl(colours[level], .15 - level * .035, h, (x, .34 - level * .04, .8 + h / 2), radius2=0,
              rot=(0, rng.uniform(-20, 20), 0))
    shield = m("shield", (70, 120, 200), 0.2, 0.8)
    b.plate(shield, [(0, -.34), (.3, -.08), (.3, .26), (0, .2), (-.3, .26), (-.3, -.08)], .08, (0, -.24, .46), rot=(90, 0, 0))
    b.plate(p["white"], [(0, -.2), (.16, -.04), (.16, .13), (0, .1), (-.16, .13), (-.16, -.04)], .1, (0, -.26, .46), rot=(90, 0, 0))


def pylon(b, p, x, y, h=1.6, s=1.0):
    iron = p["steel"]
    for dx in (-1, 1):
        for dy in (-1, 1):
            b.rod(iron, (x + dx * .34 * s, y + dy * .2 * s, 0), (x + dx * .08 * s, y + dy * .05 * s, h), .022 * s)
    for i in range(5):
        z0, z1 = h * i / 5, h * (i + 1) / 5
        w0, w1 = .34 - .052 * i, .34 - .052 * (i + 1)
        b.rod(iron, (x - w0 * s, y - .14 * s, z0), (x + w1 * s, y - .12 * s, z1), .012 * s)
        b.rod(iron, (x + w0 * s, y - .14 * s, z0), (x - w1 * s, y - .12 * s, z1), .012 * s)
    for z, w in ((h, .55), (h * .82, .46)):
        b.rod(iron, (x - w * s, y, z), (x + w * s, y, z), .02 * s)
        for dx in (-w, w):
            b.rod(p["white"], (x + dx * s, y, z), (x + dx * s, y, z - .12), .025 * s)


@scene("cy_grid", backdrop="night-blue", turn=0, elevation=3, fill=(1.05, .86))
def grid_hack(b, m, p):
    # Power pylons short-circuiting under a huge lightning strike.
    pylon(b, p, -.34, 0, 1.7)
    pylon(b, p, .86, .8, 1.5, .85)
    bolt(b, m, [(.28, -.1, 2.25), (-.02, -.1, 1.82), (.2, -.1, 1.5), (-.34, -.1, 1.2)], .035, (255, 226, 90))
    bolt(b, m, [(-.89, 0, 1.58), (-1.5, 0, 1.38)], .014)
    bolt(b, m, [(.21, 0, 1.58), (.86, .7, 1.4)], .016)
    for x, z in ((-.89, 1.58), (.21, 1.58)):
        b.ball(glow(m, "arc", (190, 225, 255), 5), .06, (x, -.04, z), rough=.7, seed=4)


@scene("cy_hijack", backdrop="night-red", elevation=12, fill=(1.06, .84))
def hijack(b, m, p):
    # A captured drone inside a red lock-on frame, steered from a stolen controller.
    place(b, m, "scout", (.3, .1, .86), turn=165, scale=2.0, tilt=(-12, 14))
    red = glow(m, "lock", (255, 56, 40), 2.2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = .3 + sx * .66, .86 + sz * .44
            b.rod(red, (x, -.1, z), (x - sx * .22, -.1, z), .022)
            b.rod(red, (x, -.1, z), (x, -.1, z - sz * .18), .022)
    b.box(p["dark"], (.8, .36, .14), (-.55, -.7, .18), rot=(28, 0, 12), bevel=.07)
    b.box(glow(m, "pad", (90, 220, 120), 1.4), (.28, .2, .02), (-.55, -.72, .27), rot=(28, 0, 12), bevel=0)
    for dx in (-.27, .27):
        b.rod(p["grey"], (-.55 + dx, -.68 + dx * .2, .2), (-.55 + dx, -.64 + dx * .2, .4), .028)
        b.ball(p["red"], .05, (-.55 + dx, -.64 + dx * .2, .4))
    b.rod(p["dark"], (-.82, -.6, .2), (-1.02, -.5, .62), .02)
    for i in range(3):
        b.torus(red, .14 + i * .11, .012, (-1.02, -.5, .62), rot=(90, -40, 0), arc=100)


@scene("cy_honey", backdrop="night-amber", elevation=13, fill=(.9, .84))
def honeypot(b, m, p):
    # A honey jar brimming over, with a bug crawling towards the bait.
    honey = m("honey", (232, 150, 16), 0.08, 0.35, glow=.22)
    pot = m("pot", (158, 92, 48), 0.3, 0.1, vary=.2)
    b.ball(pot, .5, (0, 0, .5), scale=(1, 1, .95))
    b.cyl(pot, .32, .2, (0, 0, .95), segments=32, smooth=True)
    b.torus(pot, .35, .07, (0, 0, 1.06))
    b.ball(honey, .31, (0, 0, 1.04), scale=(1, 1, .4))
    for x, y, length in ((-.24, -.26, .44), (.05, -.35, .26), (.27, -.22, .58)):
        b.limb(honey, [(x, y, 1.06), (x * 1.3, y * 1.34, 1.02 - length * .4), (x * 1.34, y * 1.4, 1.0 - length)],
               [.07, .04, .055])
    b.box(p["sand"], (.46, .05, .3), (0, -.49, .5), bevel=.02)
    b.ball(p["dark"], .07, (0, -.53, .5), scale=(1.5, .5, .8))
    for x in (-.09, .09):
        b.ball(p["white"], .07, (x, -.53, .55), scale=(1.2, .3, .7))
    bug = m("bug", (120, 30, 24), 0.25, 0.4)
    b.ball(bug, .17, (.82, -.42, .18), scale=(1, 1.3, .8))
    b.ball(p["dark"], .09, (.69, -.58, .2))
    for side in (-1, 1):
        for i in range(3):
            y = -.55 + i * .15
            b.limb(p["dark"], [(.82 + side * .12, y, .18), (.82 + side * .26, y - .04, .24), (.82 + side * .32, y - .08, .02)],
                   [.022, .018, .012])
        b.rod(p["dark"], (.69 + side * .03, -.64, .24), (.6 + side * .12, -.82, .4), .012)


@scene("cy_ins", backdrop="night-teal", elevation=12, fill=(.82, .84))
def inertial(b, m, p):
    # A brass gyroscope: the self-contained heart of inertial navigation.
    brass = m("gyro-brass", (214, 164, 62), 0.22, 0.95)
    steel = m("gyro-steel", (178, 188, 200), 0.16, 1.0)
    c = (0, 0, .92)
    b.torus(brass, .72, .05, c, rot=(90, 0, 18))
    b.torus(steel, .6, .045, c, rot=(62, 0, -38))
    b.torus(brass, .48, .04, c, rot=(8, 20, 0))
    b.cyl(steel, .34, .11, c, rot=(8, 20, 0), segments=40)
    b.cyl(p["red"], .12, .14, c, rot=(8, 20, 0))
    b.rod(steel, (-.19, .02, .4), (.19, -.02, 1.44), .035)
    b.cyl(brass, .38, .1, (0, 0, .05), segments=32)
    b.cyl(brass, .09, .2, (0, 0, .18))


@scene("cy_lockdown", backdrop="night-red", turn=0, elevation=5, fill=(.86, .86))
def lockdown(b, m, p):
    # A bank-vault door swung shut and barred, warning beacon flashing.
    frame = m("vault-frame", (70, 76, 86), 0.4, 0.8, vary=.1)
    door = m("vault-door", (160, 170, 182), 0.22, 0.9, vary=.08)
    b.box(frame, (2.0, .2, 1.8), (0, .2, .86))
    b.cyl(frame, .84, .14, (0, .05, .86), rot=(90, 0, 0), segments=48)
    b.cyl(door, .72, .2, (0, -.05, .86), rot=(90, 0, 0), segments=48, bevel=.03)
    b.torus(frame, .55, .03, (0, -.16, .86), rot=(90, 0, 0))
    for i in range(12):
        a = tau * i / 12
        b.ball(p["iron"], .05, (cos(a) * .64, -.16, .86 + sin(a) * .64))
    b.torus(p["brass"], .3, .04, (0, -.34, .86), rot=(90, 0, 0))
    for i in range(3):
        a = tau * i / 3 + .5
        b.rod(p["brass"], (0, -.28, .86), (cos(a) * .36, -.34, .86 + sin(a) * .36), .035)
    b.ball(p["brass"], .11, (0, -.3, .86))
    for z in (.5, 1.22):
        b.box(p["iron"], (.5, .14, .13), (.82, -.1, z))
    b.ball(glow(m, "beacon", (255, 40, 30), 3.5), .14, (-.74, -.02, 1.68))
    b.cyl(p["iron"], .16, .08, (-.74, -.02, 1.56))


@scene("cy_pay", backdrop="night-amber", elevation=17, fill=(1.02, .8))
def pay_ransom(b, m, p):
    # An open briefcase full of bundled notes and a spill of coins.
    leather = m("leather", (96, 58, 32), 0.45, vary=.2)
    note = m("note", (108, 156, 96), 0.7, vary=.25, scale=20)
    gold = m("coin", (228, 176, 52), 0.25, 0.9)
    b.box(leather, (1.6, .9, .24), (0, 0, .12), bevel=.05)
    b.box(leather, (1.6, .14, .9), (0, .5, .66), rot=(-14, 0, 0), bevel=.05)
    b.box(p["dark"], (1.42, .04, .72), (0, .43, .66), rot=(-14, 0, 0), bevel=0)
    for i in range(4):
        for j in range(2):
            x, y = -.54 + i * .36, -.18 + j * .38
            h = .3 + .06 * ((i + j) % 3)
            b.box(note, (.31, .33, h - .2), (x, y, .24 + (h - .2) / 2), bevel=.012)
            b.box(p["white"], (.09, .34, h - .19), (x, y, .24 + (h - .2) / 2), bevel=.006)
    rng = random.Random(8)
    for i in range(34):
        b.cyl(gold, .09, .03, (rng.uniform(.2, 1.15), rng.uniform(-.85, -.5), rng.uniform(.01, .1)),
              rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), 0))


@scene("cy_ransom", backdrop="night-red", turn=0, elevation=6, fill=(.98, .84))
def ransomware(b, m, p):
    # A screen taken over: skull on blood red, chained with a padlock.
    screen = glow(m, "ransom-screen", (150, 12, 8), 1.0)
    monitor(b, m, p, 0, 0, .98, 1.5, 1.02, screen, lines=False)
    bone = m("bone", (238, 230, 204), 0.6, glow=.35)
    hole = m("hole", (24, 4, 4), 1.0)
    b.ball(bone, .3, (0, -.08, 1.13), scale=(1, .22, .95))
    b.box(bone, (.28, .08, .2), (0, -.09, .84), taper=(1.2, 1), bevel=.04)
    for x in (-.12, .12):
        b.ball(hole, .095, (x, -.16, 1.11), scale=(1, .3, 1.05))
    b.cyl(hole, .05, .03, (0, -.165, .98), rot=(90, 0, 0), segments=3)
    for x in (-.08, 0, .08):
        b.box(hole, (.022, .03, .13), (x, -.14, .81), bevel=0)
    padlock(b, m, (.64, -.34, .34), .62)
    chain = m("chain", (170, 176, 184), 0.25, 1.0)
    for i in range(9):
        b.torus(chain, .09, .026, (-.82 + i * .13, -.14 - i * .02, .7 - i * .045), rot=(90 if i % 2 else 20, 0, -12))


@scene("cy_scan", backdrop="night-teal", elevation=38, fill=(.98, .82))
def soc_scan(b, m, p):
    # A magnifying glass sweeping a circuit board and picking out one bad chip.
    circuit(b, m, p, 2.0, seed=12)
    b.box(glow(m, "bad", (255, 50, 36), 2.5), (.2, .2, .1), (-.06, .04, .06))
    steel = m("glass-rim", (190, 194, 200), 0.2, 1.0)
    b.torus(steel, .44, .065, (-.06, .04, .5), rot=(16, -8, 0))
    b.rod(p["dark"], (.28, -.3, .44), (.82, -.82, .28), .08)
    ring = glow(m, "scanline", (90, 240, 230), 1.6)
    for r in (.62, .8):
        b.torus(ring, r, .008, (-.06, .04, .04))
    b.rod(ring, (-.06, .04, .05), (.62, .5, .05), .012)


@scene("cy_spoof", backdrop="space", elevation=4, fill=(1.04, .84))
def gps_spoof(b, m, p):
    # A navigation satellite over the globe, a false red signal beamed back at it.
    sea = m("globe-sea", (30, 88, 160), 0.35, vary=.25, scale=2)
    land = m("globe-land", (86, 130, 66), 0.8, vary=.3, scale=4)
    c = (-.5, .5, .1)
    b.ball(sea, .82, c)
    rng = random.Random(21)
    for _ in range(16):
        a, e = rng.uniform(-1.3, 1.3), rng.uniform(-.2, 1.3)
        point = (c[0] + .79 * sin(a) * cos(e), c[1] - .79 * cos(a) * cos(e), c[2] + .79 * sin(e))
        b.ball(land, rng.uniform(.08, .2), point, rough=.5, seed=rng.randrange(99), scale=(1, .55, 1))
    foil = m("foil", (214, 164, 60), 0.3, 0.9, vary=.25, scale=14)
    panel = m("solar", (26, 48, 110), 0.15, 0.7)
    s = (.62, -.2, 1.02)
    b.box(foil, (.34, .34, .42), s, rot=(10, 24, 30))
    for side in (-1, 1):
        x, z = s[0] + side * .52, s[2] - side * .22
        b.box(panel, (.54, .04, .3), (x, s[1], z), rot=(0, 24, 0), bevel=0)
        for i in range(3):
            b.box(p["steel"], (.014, .045, .3), (x - .14 + i * .14, s[1] - .01, z + .06 - i * .06), rot=(0, 24, 0), bevel=0)
        b.rod(p["steel"], s, (x, s[1], z), .02)
    dish_at = (.5, -.1, .2)
    b.rod(p["white"], dish_at, (.54, -.14, .34), .05, radius2=.22)
    b.rod(p["iron"], (.46, -.06, 0), dish_at, .04)
    red = glow(m, "spoof", (255, 52, 36), 2.6)
    for i in range(4):
        b.torus(red, .09 + i * .045, .014, (.55 + i * .012, -.16, .42 + i * .13), rot=(-12, 8, 0))


@scene("cy_worm", backdrop="night-teal", elevation=30, fill=(1.02, .8))
def worm(b, m, p):
    # A segmented worm chewing its way across a circuit board.
    circuit(b, m, p, 2.2, seed=33)
    body = m("worm", (150, 214, 50), 0.3, vary=.25, scale=8, glow=.15)
    ring = m("worm-ring", (72, 110, 20), 0.4)
    for i in range(22):
        f = i / 21
        x = -.9 + 1.5 * f
        y = .42 * sin(f * 7.4) - .05
        z = .12 + .06 * f + (max(0, f - .72) * 1.5)
        r = .075 + .09 * f
        b.ball(body if i % 2 else ring, r, (x, y, z))
    head = (.66, .42 * sin(7.4) - .05 - .05, .12 + .06 + .42 + .04)
    b.ball(body, .22, head)
    for dx in (-.09, .09):
        b.ball(glow(m, "eye", (255, 60, 30), 3), .055, (head[0] + dx + .02, head[1] - .18, head[2] + .08))
    b.ball(p["dark"], .1, (head[0] + .03, head[1] - .19, head[2] - .06), scale=(1.2, .6, .8))
    for dx in (-.06, .01, .08):
        b.cyl(p["white"], .022, .08, (head[0] + dx, head[1] - .25, head[2] - .03), rot=(180, 0, 0), radius2=0)


def missile_flight(b, m, name, loc, turn, tilt, scale=1.0, trail=1.6):
    place(b, m, name, loc, turn, scale, tilt)
    a = turn * pi / 180
    back = (sin(a), -cos(a))
    start = (loc[0] + back[0] * .66, loc[1] + back[1] * .66, loc[2] - sin(tilt[0] * pi / 180) * .66)
    end = (start[0] + back[0] * trail, start[1] + back[1] * trail, start[2] - sin(tilt[0] * pi / 180) * trail)
    smoke_trail(b, m, start, end, seed=4)
    b.ball(glow(m, "exhaust", (255, 180, 60), 4), .1, start, rough=.5)


@scene("storm", backdrop="air", elevation=14, fill=(1.12, .86))
def storm_shadow(b, m, p):
    missile_flight(b, m, "hv_cruise", (0, 0, .8), 112, (-9, 10), 1.25, 1.1)


@scene("frenchcruise", backdrop="air-dusk", elevation=6, fill=(1.1, .86))
def french_cruise(b, m, p):
    # A Rafale releasing its cruise missile.
    place(b, m, "rafale", (.15, .3, 1.1), 122, 1.0, (8, -24))
    missile_flight(b, m, "hv_cruise", (-.55, -.5, .42), 118, (-6, 0), .66, .9)


def tank_column(b, m, names, spots, turn=146):
    for name, loc in zip(names, spots):
        place(b, m, name, loc, turn)


@scene("armour", backdrop="dusk", elevation=8, fill=(1.12, .84))
def armour(b, m, p):
    tank_column(b, m, ("leopard", "challenger", "leopard"), ((0, 0, 0), (.95, .95, 0), (-1.05, 1.4, 0)))


@scene("composite", backdrop="dusk", elevation=10, fill=(1.02, .84))
def composite(b, m, p):
    # Layered armour cut open, a shot shattering on its face.
    layers = [(112, 118, 76), (190, 192, 196), (196, 112, 58), (60, 62, 66), (150, 154, 160)]
    for i, rgb in enumerate(layers):
        mat = m(f"layer{i}", rgb, 0.4, 0.5, vary=.12)
        b.box(mat, (.2, .9, 1.35 - i * .1), (-.1 + i * .23, 0, (1.35 - i * .1) / 2), rot=(0, 0, 0))
    for z in (.2, 1.1):
        b.ball(p["iron"], .07, (-.22, -.3, z))
    b.rod(p["brass"], (-1.35, -.2, 1.0), (-.6, -.1, .76), .09)
    b.rod(p["red"], (-.6, -.1, .76), (-.42, -.08, .7), .09, radius2=0)
    rng = random.Random(6)
    for i in range(26):
        a = rng.uniform(.3, 6)
        d = rng.uniform(.14, .55)
        b.rod(glow(m, "shard", (255, 176, 50), 3.5), (-.24, -.4, .68),
              (-.24 - abs(cos(a)) * d, -.45, .68 + sin(a) * d), .014, radius2=0)
    b.ball(glow(m, "impact", (255, 240, 180), 4), .13, (-.24, -.34, .68), rough=.8)


@scene("optics", backdrop="night-teal", elevation=6, fill=(.96, .84))
def optics(b, m, p):
    # A stabilised sight head with a big coated lens and thermal window.
    paint = m("sight", (104, 112, 76), 0.55, 0.3, vary=.18)
    b.box(paint, (1.3, .7, 1.0), (0, .1, .62), bevel=.09, taper=(.9, .9))
    b.cyl(p["dark"], .38, .4, (-.22, -.36, .66), rot=(90, 0, 0), segments=40)
    b.torus(p["iron"], .38, .06, (-.22, -.56, .66), rot=(90, 0, 0))
    lens = m("coated", (110, 50, 150), 0.03, 0.9)
    b.ball(lens, .33, (-.22, -.5, .66), scale=(1, .4, 1))
    b.ball(glow(m, "glint", (190, 240, 255), 3), .06, (-.33, -.64, .77))
    b.box(p["dark"], (.34, .08, .34), (.38, -.27, .8))
    b.box(glow(m, "thermal", (255, 126, 30), 1.4), (.24, .03, .24), (.38, -.32, .8), bevel=0)
    b.cyl(p["glass"], .1, .06, (.38, -.28, .36), rot=(90, 0, 0))
    b.box(paint, (1.45, .84, .09), (0, .06, 1.16), bevel=.02)
    b.cyl(p["iron"], .34, .2, (0, .1, .06), segments=32)


@scene("precision", backdrop="field", elevation=26, fill=(1.02, .84))
def precision(b, m, p):
    # A guided bomb diving onto a painted target reticle.
    red = glow(m, "reticle", (255, 50, 34), 1.6)
    for r in (.34, .62):
        b.torus(red, r, .028, (-.34, -.1, .04))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.rod(red, (-.34 + dx * .2, -.1 + dy * .2, .04), (-.34 + dx * .86, -.1 + dy * .86, .04), .026)
    body = m("bomb", (86, 96, 70), 0.45, 0.4)
    a, z = (.72, .2, 1.3), (-.08, -.06, .48)
    mid = [x + (y - x) * .78 for x, y in zip(a, z)]
    b.rod(body, a, mid, .17, smooth=True)
    b.rod(p["iron"], mid, z, .17, radius2=.03, smooth=True)
    b.rod(p["amber"], [x + (y - x) * .6 for x, y in zip(a, z)], [x + (y - x) * .68 for x, y in zip(a, z)], .178)
    for dx, dz in ((.3, .14), (-.14, .28), (-.3, -.14), (.14, -.28)):
        b.hull(p["grey"], [(a[0] - .02, a[1], a[2]), (a[0] - .26, a[1] - .08, a[2] - .26),
                           (a[0] + .1 + dx, a[1] + .03, a[2] + .1 + dz), (a[0] - .06 + dx, a[1] - .02, a[2] - .06 + dz),
                           (a[0], a[1] + .02, a[2])])


@scene("surge", backdrop="dusk", elevation=8, fill=(1.04, .86))
def surge(b, m, p):
    # A war factory at full tilt: saw-tooth roof, smoking stacks and a tank rolling off the line.
    brick = m("works", (130, 70, 48), 0.85, vary=.25, scale=7)
    b.box(brick, (2.0, .9, .8), (0, .5, .4))
    for i in range(4):
        x = -.75 + i * .5
        b.hull(p["grey"], [(x + dx, .5 + dy, z) for dy in (-.45, .45) for dx, z in ((-.25, .8), (.25, .8), (.25, 1.12))])
        b.box(p["amber"], (.03, .8, .2), (x + .26, .5, .94), bevel=0)
    for x, h in ((-.82, 1.9), (-.45, 1.6)):
        b.cyl(brick, .14, h, (x, 1.1, h / 2), radius2=.1)
        b.cyl(p["white"], .11, .1, (x, 1.1, h))
        smoke_trail(b, m, (x, 1.1, h + .15), (x + .8, 1.0, h + .65), 9, .12, seed=int(h * 9), rgb=(170, 160, 158))
    b.box(p["amber"], (.66, .04, .5), (.34, .04, .28), bevel=0)
    place(b, m, "challenger", (.42, -.44, 0), 158, .68)


@scene("landing", backdrop="sea", elevation=14, fill=(1.1, .84))
def landing(b, m, p):
    # A landing craft ramp down, a carrier driving off into the surf.
    paint = m("lcu", (100, 112, 122), 0.6, 0.3, vary=.14)
    at = .75
    b.box(paint, (1.1, 1.5, .24), (at, .5, .12))
    for side in (-1, 1):
        b.box(paint, (.12, 1.5, .34), (at + side * .55, .5, .4))
    b.box(paint, (.4, .3, .5), (at + .4, 1.0, .7))
    b.box(p["glass"], (.32, .03, .12), (at + .4, .84, .82), bevel=0)
    b.box(p["iron"], (.96, .62, .06), (at - .08, -.5, .1), rot=(-12, 0, -6))
    place(b, m, "apc", (-.12, -.82, .08), 155, .95)
    foam = m("foam", (224, 232, 232), 0.9)
    rng = random.Random(14)
    for _ in range(70):
        b.ball(foam, rng.uniform(.025, .08), (rng.uniform(-.9, 1.5), rng.uniform(-1.3, -.2), .01), rough=.5, scale=(1.6, 1, .5))


@scene("airlift", backdrop="air", elevation=5, fill=(1.08, .9))
def airlift(b, m, p):
    # A Chinook carrying a vehicle on long slings.
    place(b, m, "tran", (0, .2, 1.55), 126, 1.0, (4, -5))
    place(b, m, "apc", (-.04, .12, 0), 126, .62)
    for dx, dy in ((-.24, -.2), (.24, -.2), (-.24, .2), (.24, .2)):
        b.rod(p["dark"], (-.04 + dx, .12 + dy, .32), (-.04, .18, 1.4), .013)


@scene("mobilise", backdrop="dusk", elevation=3, lens=85, fill=(1.02, .84), crop=(.46, 1.0))
def mobilise(b, m, p):
    # A file of riflemen marching past.
    from troops import soldier
    for x, y in ((-.34, -.1), (.1, .3), (.54, .75)):
        soldier(b, m, "e1", (x, y), "stand", chunk=1.12, face=-.75, tag=False)


@scene("raid", backdrop="dusk", elevation=10, fill=(1.1, .86))
def drone_raid(b, m, p):
    for loc, scale in (((-.3, -.3, .7), 1.0), ((.6, .5, 1.25), .8), ((-.9, 1.0, 1.4), .7), ((.75, -.1, .35), .7)):
        place(b, m, "loiter", loc, 148, scale, (-10, 14))


@scene("blackout", backdrop="night-blue", elevation=5, fill=(1.06, .86))
def blackout(b, m, p):
    # A jamming truck pulsing, the city's lights dying behind it.
    place(b, m, "jammer", (0, 0, 0), 138)
    ring = glow(m, "pulse", (120, 190, 255), 1.6)
    for i, r in enumerate((.3, .5, .7)):
        b.torus(ring, r, .014, (.06, .1, 1.3), rot=(90, 0, 30))


@scene("control", backdrop="air", elevation=17, fill=(1.1, .86))
def drone_patrol(b, m, p):
    # A patrol drone banking above its ground-station screen.
    place(b, m, "tb2", (0, 0, 1.0), 146, 1.0, (16, -24))
    screen = glow(m, "map", (30, 100, 70), 1.0)
    monitor(b, m, p, -.62, -.7, .3, .46, .32, screen, turn=14, lines=False)
    for i in range(3):
        b.torus(p["green"], .06 + i * .065, .008, (-.6 + .014 * i, -.77, .42), rot=(90, 0, 14))
    b.ball(p["red"], .03, (-.5, -.78, .5))


@scene("refining", backdrop="dusk", elevation=8, fill=(1.0, .86))
def refining(b, m, p):
    # A refinery: distillation columns, storage tank, pipework and a burning flare.
    steel = m("refinery", (170, 172, 176), 0.25, 0.85, vary=.1)
    for x, h, r in ((-.55, 1.6, .17), (-.1, 1.25, .21), (.3, 1.85, .11)):
        b.cyl(steel, r, h, (x, .1, h / 2), segments=28, smooth=True)
        b.ball(steel, r, (x, .1, h), scale=(1, 1, .6))
        for z in (.35, .8, 1.2):
            if z < h:
                b.torus(p["iron"], r + .025, .025, (x, .1, z))
    b.cyl(p["white"], .42, .5, (.86, -.1, .25), segments=40, smooth=True)
    b.ball(p["white"], .42, (.86, -.1, .5), scale=(1, 1, .3))
    b.torus(p["red"], .43, .025, (.86, -.1, .36))
    for z, mat in ((.2, "brass"), (.42, "iron")):
        b.rod(p[mat], (-.9, -.3, z), (.9, -.42, z), .045)
    b.rod(p["iron"], (-.9, .2, 0), (-.9, .2, 1.75), .05)
    for i, rgb in enumerate(((255, 90, 16), (255, 170, 30), (255, 235, 140))):
        b.ball(glow(m, f"flare{i}", rgb, 3), .17 - i * .04, (-.9 + i * .02, .2 - i * .06, 1.95 - i * .04),
               scale=(.8, .8, 1.7), rough=.6, seed=i)


@scene("air", backdrop="air", elevation=12, fill=(1.1, .86))
def air_and_drones(b, m, p):
    place(b, m, "gripen", (-.1, -.1, .8), 140, 1.0, (6, -20))
    place(b, m, "loiter", (.95, .5, 1.45), 140, .62, (4, -20))
    place(b, m, "loiter", (-1.0, .9, .25), 140, .62, (4, -20))


@scene("scan", backdrop="night-teal", elevation=10, fill=(1.02, .86))
def recon_sweep(b, m, p):
    # A search radar turning its mesh reflector, with a sweep display.
    paint = m("radar", (110, 120, 82), 0.6, 0.3, vary=.18)
    b.box(paint, (.9, .9, .3), (-.3, .2, .15))
    b.cyl(p["iron"], .1, .6, (-.3, .2, .6))
    for i in range(9):
        a = (i - 4) * .16
        x, y = -.3 + sin(a) * .9, .2 - (cos(a) - 1) * .9 - .06
        b.box(paint if i % 4 == 0 else p["steel"], (.035, .035, .78), (x, y, 1.12), bevel=0)
    for z in (.76, .95, 1.14, 1.33, 1.5):
        b.limb(p["steel"], [(-.3 + sin(a) * .9, .2 - (cos(a) - 1) * .9 - .06, z) for a in
                            [(i - 4) * .16 for i in range(9)]], [.016] * 9)
    screen = glow(m, "sweep-screen", (10, 60, 34), 1.0)
    b.cyl(screen, .42, .05, (.62, -.4, .5), rot=(90, 0, -14), segments=40)
    for r in (.14, .27, .42):
        b.torus(p["green"], r, .01, (.62, -.45, .5), rot=(90, 0, -14))
    b.rod(p["green"], (.62, -.46, .5), (.9, -.53, .78), .018)
    for x, z in ((.5, .62), (.74, .36)):
        b.ball(p["green"], .035, (x, -.47, z))


@scene("gunrun", backdrop="dusk", elevation=2, fill=(1.12, .86))
def gun_run(b, m, p):
    # A gunship nose down, cannon blazing with tracers.
    place(b, m, "hv_gunship", (0, 0, 1.0), 132, 1.0, (-12, -8))
    a = 132 * pi / 180
    fx, fy = -sin(a), cos(a)
    muzzle = (fx * .92, fy * .92, .66)
    b.ball(glow(m, "flash", (255, 190, 60), 4), .13, muzzle, rough=.9, scale=(1.3, 1.3, .8))
    tracer = glow(m, "tracer", (255, 214, 90), 3)
    for i in range(1, 5):
        for off in (-.07, .09):
            d, e = .92 + i * .24, .92 + i * .24 + .14
            b.rod(tracer, (fx * d, fy * d + off, .66 - (d - .92) * .42), (fx * e, fy * e + off, .66 - (e - .92) * .42), .016)


@scene("emp", backdrop="night-blue", elevation=8, fill=(1.02, .86))
def emp(b, m, p):
    # A pulse generator discharging from its copper coil.
    copper = m("copper", (200, 112, 52), 0.25, 0.95)
    b.cyl(p["iron"], .62, .2, (0, 0, .1), segments=32)
    b.cyl(p["white"], .16, 1.1, (0, 0, .75))
    for i in range(9):
        b.torus(copper, .3 - i * .006, .045, (0, 0, .3 + i * .11))
    steel = m("toroid", (196, 204, 214), 0.12, 1.0)
    b.torus(steel, .36, .15, (0, 0, 1.42))
    for i, (x, z) in enumerate(((-1.15, 1.55), (1.15, 1.35), (-1.05, .4), (1.1, .3), (-.3, 2.05), (.55, 2.0))):
        bolt(b, m, [(x * .34, -.25, 1.42), (x * .7, -.3, (z + 1.42) / 2 + .15), (x, -.3, z)], .02)


@scene("elite", backdrop="air-dusk", elevation=4, lens=75, fill=(.98, .92))
def elite_drop(b, m, p):
    # A paratrooper under an open canopy with two more behind.
    from troops import soldier
    silk = m("silk", (112, 122, 82), 0.8, vary=.2)
    for (x, y, z, s) in ((-.15, 0, 0, 1.0), (.95, 1.6, .5, .7), (-1.15, 2.2, .8, .6)):
        other = Builder()
        soldier(other, m, "elite", pose="stand", chunk=1.12, face=-.6, tag=False)
        for i in range(8):
            a, a2 = pi * i / 8, pi * (i + 1) / 8
            other.hull(silk if i % 2 else p["sand"], [(cos(q) * .55, dy, 1.5 + sin(q) * .28 + dz)
                                                      for q in (a, a2) for dy in (-.3, .3) for dz in (0, .035)], bevel=0)
        for dx in (-.55, -.2, .2, .55):
            other.rod(p["dark"], (dx, 0, 1.5 + (.02 if abs(dx) > .4 else .24)), (.14 * (1 if dx > 0 else -1), 0, .68), .007)
        for key, empty in other.groups.items():
            empty.location = (x, y, z)
            empty.scale = (s,) * 3
            b.groups[f"para{len(b.groups)}"] = empty


@scene("afld", backdrop="air-dusk", elevation=15, fill=(1.06, .86))
def air_base(b, m, p):
    # A jet parked on the apron beside the control tower and a hardened shelter.
    b.box(p["asphalt"], (3.4, 2.2, .04), (0, .1, -.02), bevel=0)
    for i in range(7):
        b.box(p["amber"], (.22, .035, .012), (-1.2 + i * .4, -.72, .006), bevel=0)
    place(b, m, "gripen", (-.2, -.25, .2), 128, .95)
    for x, y in ((-.34, -.3), (-.02, -.08), (.02, -.44)):
        b.rod(p["dark"], (x, y, 0), (x, y, .16), .022)
        b.ball(p["rubber"], .05, (x, y, .04))
    b.box(p["concrete"], (.3, .3, 1.1), (.92, .45, .55))
    b.cyl(p["glass"], .24, .24, (.92, .45, 1.22), radius2=.31, segments=10)
    b.cyl(p["iron"], .33, .07, (.92, .45, 1.38), segments=10)
    b.rod(p["iron"], (.92, .45, 1.4), (.92, .45, 1.72), .016)
    b.ball(p["red"], .045, (.92, .45, 1.74))
    shelter = m("shelter", (110, 116, 92), 0.7, vary=.2)
    for i in range(10):
        a, a2 = pi * i / 10, pi * (i + 1) / 10
        b.hull(shelter, [(-.82 + cos(q) * .62, y, sin(q) * .5 + dz) for q in (a, a2) for y in (.6, 1.3)
                         for dz in (0, .05)], bevel=0)
    b.box(p["dark"], (.96, .04, .36), (-.82, .9, .18), bevel=0)


@scene("atek", backdrop="night-blue", elevation=14, fill=(1.02, .86))
def tech_centre(b, m, p):
    # A research block with lit laboratory floors and a tracking dish on the roof.
    wall = m("lab", (150, 156, 164), 0.55, 0.2, vary=.1)
    lit = glow(m, "lab-window", (255, 214, 130), 1.3)
    b.box(wall, (1.7, .9, .72), (0, 0, .36), bevel=.03)
    b.box(p["iron"], (1.76, .96, .07), (0, 0, .755))
    for row in range(3):
        for i in range(9):
            b.box(lit if (i * 5 + row * 3) % 7 else p["glass"], (.12, .02, .11),
                  (-.68 + i * .17, -.46, .15 + row * .2), bevel=0)
    b.box(wall, (.5, .6, .42), (.5, .05, 1.0), bevel=.03)
    b.ball(p["white"], .24, (.5, .05, 1.28), scale=(1, 1, .8))
    b.rod(p["iron"], (-.38, 0, .76), (-.38, 0, 1.12), .07)
    b.rod(p["white"], (-.38, 0, 1.12), (-.5, -.2, 1.34), .12, radius2=.5)
    b.rod(p["grey"], (-.5, -.2, 1.34), (-.52, -.23, 1.37), .42)
    b.rod(p["dark"], (-.5, -.2, 1.34), (-.66, -.47, 1.66), .016)
    b.ball(p["red"], .05, (-.66, -.47, 1.66))
    for x in (-.95, .98):
        b.rod(p["steel"], (x, -.1, 0), (x, -.1, 1.25), .02)
        b.ball(p["lamp"], .045, (x, -.1, 1.27))
