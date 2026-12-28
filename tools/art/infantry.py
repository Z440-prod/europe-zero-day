#!/usr/bin/env python3
"""Soldier sprites and their sequences, drawn with pixel.py. Usage: infantry.py [NAME...]

Sheets hold, in this order, every entry of ANIMS: directional ones as 8 facings (north, then anticlockwise)
of consecutive frames, the others as one run of frames. sequences() writes the matching yaml.
"""
import math
import random
import sys
from math import cos, pi, sin

from PIL import Image

from build import BITS, ROOT, nearest, save_sheet
from pixel import TEAM, TEAM_CLOTH, Scene, ramp

SIZE = 40
GROUND = (20, 25)

# name: (frames, directional, tick in ms)
ANIMS = {
    "stand": (1, True, 0), "run": (6, True, 80), "shoot": (6, True, 70),
    "prone-stand": (1, True, 0), "prone-run": (4, True, 130), "prone-shoot": (4, True, 80),
    "liedown": (2, True, 80), "standup": (2, True, 80), "parachute": (1, False, 0),
    "idle1": (10, False, 160), "idle2": (12, False, 140),
    "die1": (9, False, 90), "die2": (9, False, 90), "die3": (9, False, 90), "die4": (11, False, 80),
    "die5": (14, False, 90),
    # The medic only; appended, so that the other sheets keep their layout.
    "heal": (10, True, 120), "prone-heal": (8, True, 120),
}

# image: (vest, helmet, weapon, squad positions). The uniform is the player's colour, and so is a None.
SOLDIERS = {
    "e1": ((92, 92, 62), None, "rifle", ((0, 6.4), (-6.8, -2.6), (7.0, -3.0))),
    "e3": (None, None, "launcher", ((0, 0),)),
    "e6": (None, (242, 200, 40), "tools", ((0, 0),)),
    "ezsniper": ((84, 96, 50), None, "sniper", ((0, 0),)),
    "ezoperator": ((62, 70, 84), None, "tablet", ((0, 0),)),
    "medi": (None, (224, 224, 214), "medkit", ((0, 0),)),
}


def mix(a, b, f):
    return tuple(u + (v - u) * f for u, v in zip(a, b))


def add(a, b):
    return tuple(u + v for u, v in zip(a, b))


def standing():
    """Joints of a soldier at the ready, facing +y. Keys ending in l/r are the left and right side."""
    return {
        "hip": (0, 0, 5.6), "chest": (0, 0.2, 9.0), "head": (0, 0.4, 12.6),
        "footl": (-1.8, 0.5, 0.6), "footr": (1.8, -0.5, 0.6), "kneel": (-1.6, 0.5, 3.0), "kneer": (1.6, 0.0, 3.0),
        "shl": (-2.4, 0.2, 9.8), "shr": (2.4, 0.2, 9.8), "ell": (-3.0, 1.4, 7.4), "elr": (3.2, -0.2, 7.4),
        "handl": (-0.6, 3.2, 8.0), "handr": (2.0, 1.2, 7.4),
        "stock": (2.4, -0.2, 8.0), "muzzle": (-2.4, 5.0, 9.0),
    }


def running(t):
    """t in [0, 1): one full stride."""
    j = standing()
    a = t * 2 * pi
    bob = 0.8 * abs(cos(a))
    for side, name in ((-1, "l"), (1, "r")):
        swing = sin(a) * side
        lift = max(0.0, cos(a) * side)
        j["foot" + name] = (side * 1.6, 4.2 * swing, 0.6 + 3.0 * lift)
        j["knee" + name] = (side * 1.6, 2.4 * swing + 1.0 * lift, 3.0 + 1.2 * lift)
    for k in ("hip", "chest", "head", "shl", "shr", "ell", "elr", "handl", "handr", "stock", "muzzle"):
        x, y, z = j[k]
        j[k] = (x, y + (z - 5.0) * 0.16, z + bob)
    return j


def aiming(kick):
    j = standing()
    j.update(footl=(-2.2, 2.0, 0.6), footr=(2.2, -2.0, 0.6), kneel=(-2.0, 1.6, 2.8), kneer=(2.0, -0.6, 3.0),
             head=(0.5, 1.2, 12.2), chest=(0, 0.9, 8.9), stock=(1.6, 1.0 - kick, 10.4),
             muzzle=(0.4, 8.0 - kick, 10.7), handr=(1.4, 2.4 - kick, 9.8), handl=(0.2, 5.0 - kick, 10.0),
             ell=(-2.0, 2.8, 8.4), elr=(3.6, 0.6 - kick, 9.0))
    return j


def prone(crawl=None, kick=0.0):
    """Lying on the front, propped on the elbows. crawl in [0, 1) moves the limbs."""
    s = 0 if crawl is None else sin(crawl * 2 * pi)
    j = {
        "hip": (0, -2.0, 1.6), "chest": (0.4 * s, 1.6, 2.2), "head": (0.6 * s, 4.4, 4.2),
        "shl": (-2.2, 2.4, 2.6), "shr": (2.2, 2.4, 2.6),
        "kneel": (-2.0 - max(0, s), -4.6 + 2.2 * max(0, s), 0.9), "footl": (-1.8, -7.4 + 2.2 * max(0, s), 0.7),
        "kneer": (2.0 + max(0, -s), -4.6 + 2.2 * max(0, -s), 0.9), "footr": (1.8, -7.4 + 2.2 * max(0, -s), 0.7),
        "ell": (-2.6, 3.8 + 1.6 * s, 0.9), "elr": (2.8, 3.0 - 1.6 * s, 0.9),
        "handl": (-0.4, 6.0 + 1.6 * s, 2.6), "handr": (1.4, 3.6 - 1.6 * s, 2.6),
        "stock": (1.6, 2.4 - kick - s, 3.0), "muzzle": (0.2, 9.0 - kick - s, 3.2),
    }
    return j


def blend(a, b, f):
    return {k: mix(a[k], b[k], f) for k in a}


def lying(back):
    """A body on the ground: on its back (head behind) or face down (head in front)."""
    s = -1 if back else 1
    return {
        "hip": (0, -0.5 * s, 1.2), "chest": (0.3, 2.6 * s, 1.3), "head": (0.6, 6.2 * s, 1.4),
        "shl": (-2.3, 3.4 * s, 1.0), "shr": (2.3, 3.4 * s, 1.0),
        "kneel": (-2.2, -3.6 * s, 0.9), "footl": (-3.0, -6.6 * s, 0.6),
        "kneer": (2.4, -2.8 * s, 2.0), "footr": (1.6, -6.2 * s, 0.6),
        "ell": (-4.6, 2.2 * s, 0.6), "elr": (4.4, 4.2 * s, 0.6),
        "handl": (-5.8, 0.2 * s, 0.6), "handr": (5.6, 6.4 * s, 0.6),
        "stock": (4.0, -2.0, 0.5), "muzzle": (7.6, 2.4, 0.5),
    }


def tumble(j, angle, pivot_z, lift, slide, drop_gun=True):
    """Rotate the body about a sideways axis through (y=0, z=pivot_z); positive angles fall backwards."""
    c, s = cos(angle), sin(angle)
    out = {}
    for k, (x, y, z) in j.items():
        if drop_gun and k in ("stock", "muzzle"):
            out[k] = (x, y, z)
            continue
        dz = z - pivot_z
        out[k] = (x, y * c - dz * s + slide, max(0.5, y * s + dz * c + pivot_z + lift))
    return out


def death(kind, i, count):
    t = i / (count - 1)
    base = standing()
    if kind == 1:  # shot: thrown back onto the ground
        f = min(1.0, t * 1.7)
        j = blend(base, lying(True), f * f)
        for k in ("head", "chest", "shl", "shr"):
            j[k] = add(j[k], (0, -2.0 * sin(f * pi), 1.2 * sin(f * pi)))
        for side, name in ((-1, "l"), (1, "r")):
            j["hand" + name] = add(j["hand" + name], (side * 2.5 * sin(f * pi), 0, 5 * sin(f * pi)))
    elif kind == 2:  # to the knees, then face down
        knees = {k: (v[0], v[1], max(0.6, v[2] - 2.8)) for k, v in base.items()}
        knees.update(footl=(-1.8, -3.0, 0.6), footr=(1.8, -3.0, 0.6), kneel=(-1.8, 0.8, 0.8), kneer=(1.8, 0.8, 0.8),
                     head=(0, 1.8, 8.6), handl=(-3.4, 1.0, 3.0), handr=(3.4, 1.0, 3.0), muzzle=(3, 5, 0.5),
                     stock=(3, 1, 0.5))
        j = blend(base, knees, min(1.0, t * 2.4)) if t < 0.45 else blend(knees, lying(False), min(1.0, (t - 0.45) * 2.4))
    elif kind == 3:  # spun around and down
        a = min(1.0, t * 1.5)
        j = blend(base, lying(True), a)
        turn = a * pi * 1.25
        j = {k: (x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn), z) for k, (x, y, z) in j.items()}
        for name, side in (("handl", -1), ("handr", 1)):
            j[name] = add(j[name], (side * 3 * sin(a * pi), 0, 6 * sin(a * pi)))
    else:  # blown off the feet: a full somersault
        f = min(1.0, t * 1.35)
        j = tumble(base, f * 2.5 * pi, 7.0, 9.0 * sin(f * pi) - 5.5 * f * f, -7.0 * f)
        if f >= 1.0:
            j = {k: add(v, (0, -7.0, 0)) for k, v in lying(True).items()}
        else:
            j["muzzle"], j["stock"] = add(j["muzzle"], (6 * f, 0, 6 * sin(f * pi))), add(j["stock"], (6 * f, 0, 6 * sin(f * pi)))
    return j


def burning(i, count):
    if i < 9:
        j = running((i % 6) / 6)
        for name, side in (("l", -1), ("r", 1)):
            wave = sin(i * 2.4 + side)
            j["el" + name] = (side * 4.2, 0, 10.5 + wave)
            j["hand" + name] = (side * 3.6, 1.2 * wave, 14.0 + 1.5 * wave)
        j["muzzle"], j["stock"] = (5, 4, 0.5), (4, 0, 0.5)
        return j
    return blend(standing(), lying(False), min(1.0, (i - 8) / 4))


def treating(i):
    """Down on one knee, both hands busy with a casualty in front."""
    j = standing()
    reach = (0.0, 0.6, 1.2, 0.6)[i % 4]
    j.update(hip=(0, -0.4, 3.4), chest=(0, 1.0 + reach * 0.3, 6.6), head=(0, 2.0 + reach * 0.5, 9.8),
             footl=(-1.9, 2.8, 0.6), kneel=(-2.0, 2.6, 3.4), footr=(1.8, -3.8, 0.8), kneer=(1.8, -0.2, 0.7),
             shl=(-2.4, 1.0, 7.4), shr=(2.4, 1.0, 7.4), ell=(-3.0, 2.8, 5.2), elr=(3.0, 2.8, 5.2),
             handl=(-1.1, 4.6 + reach, 3.2 + (i % 2)), handr=(1.1, 4.8 - reach * 0.5, 4.2 - (i % 2)),
             muzzle=(5.0, 1.5, 0.8), stock=(5.0, 1.5, 0.8))
    return j


class Soldier:
    def __init__(self, name):
        vest, helmet, self.weapon, self.squad = SOLDIERS[name]
        self.name = name
        self.uniform, self.vest, self.helmet = TEAM_CLOTH, ramp(vest) if vest else TEAM_CLOTH, ramp(helmet) if helmet else TEAM
        self.skin, self.gun, self.boot = ramp((206, 148, 108)), ramp((44, 44, 46)), ramp((62, 50, 38))
        self.flash = [nearest(c) for c in ((214, 92, 20), (250, 170, 40), (255, 226, 110), (255, 250, 214))]

    def draw(self, s, j, flash=False, charred=0.0, alive=True, busy=0):
        uniform, vest, helmet, skin, team = self.uniform, self.vest, self.helmet, self.skin, TEAM
        if charred:
            black = ramp((40, 32, 28))
            uniform = vest = helmet = skin = black
            if charred < 1:
                team = black
        for side in "lr":
            s.capsule(uniform, j["hip"], j["knee" + side], 1.45, 1.2)
            s.capsule(uniform, j["knee" + side], j["foot" + side], 1.2, 1.0)
            s.ball(self.boot, j["foot" + side], 1.25)
        s.capsule(uniform, j["hip"], j["chest"], 1.9, 2.2)
        s.capsule(vest, mix(j["hip"], j["chest"], 0.45), j["chest"], 2.3, 2.4)
        belt = uniform if self.weapon == "medkit" else self.boot
        s.capsule(belt, mix(j["hip"], j["chest"], 0.12), mix(j["hip"], j["chest"], 0.2), 2.15, shadow=False)
        back = add(mix(j["hip"], j["chest"], 0.85), (0, -1.9, 0))
        if self.weapon == "medkit":
            pass
        elif self.weapon in ("tablet", "tools", "sniper"):
            s.capsule(vest if self.weapon != "sniper" else helmet, add(back, (0, -0.4, -1.4)), add(back, (0, -0.4, 1.2)), 1.7)
        else:
            s.ball(team, back, 1.35)
        for side in "lr":
            s.ball(team, j["sh" + side], 1.55)
            s.capsule(uniform, j["sh" + side], j["el" + side], 1.15, 0.95)
            s.capsule(uniform, j["el" + side], j["hand" + side], 0.95, 0.8)
            s.ball(skin, j["hand" + side], 0.85)
        head = j["head"]
        s.ball(skin, add(head, (0, 0.95, -0.85)), 1.65)
        s.ball(helmet, add(head, (0, -0.2, 0.65)), 2.05)
        s.ball(TEAM_CLOTH if helmet is TEAM else team, add(head, (0, -0.3, 2.35)), 0.95, shadow=False)
        if self.weapon == "sniper":
            s.ball(helmet, add(head, (0, -1.2, -0.2)), 2.0)
            s.capsule(helmet, add(j["chest"], (0, -1.2, 1)), add(j["hip"], (0, -2.0, 0.4)), 2.6, 2.0)

        stock, muzzle = j["stock"], j["muzzle"]
        if self.weapon == "rifle":
            s.capsule(self.gun, stock, muzzle, 0.75, 0.55)
            s.capsule(self.gun, mix(stock, muzzle, 0.45), add(mix(stock, muzzle, 0.45), (0, 0, -2.0)), 0.6)
            tip = muzzle
        elif self.weapon == "sniper":
            far = mix(stock, muzzle, 1.4)
            s.capsule(self.gun, stock, far, 0.8, 0.45)
            s.capsule(self.gun, add(mix(stock, muzzle, 0.25), (0, 0, 1.2)), add(mix(stock, muzzle, 0.65), (0, 0, 1.2)), 0.65)
            tip = far
        elif self.weapon == "launcher":
            if alive:
                # The tube rests on the right shoulder and follows the head.
                a, b = add(head, (2.6, -5.0, -1.6)), add(head, (2.6, 5.2, -1.2))
            else:
                a, b = add(stock, (-1, -1, 0)), add(muzzle, (1, 1, 0))
            tube = ramp((96, 110, 66))
            s.capsule(tube, a, b, 1.35)
            s.ball(self.gun, a, 1.7)
            s.ball(self.gun, b, 1.55)
            tip = b
        elif self.weapon == "tablet":
            if alive:
                p = mix(j["handl"], j["handr"], 0.5)
                s.capsule(self.gun, add(p, (-1.4, 0.4, 0.3)), add(p, (1.4, 0.4, 0.3)), 1.3)
                glow = [nearest((90, 220, 245))] * 4
                s.capsule(glow, add(p, (-0.8, 0.0, 1.4)), add(p, (0.8, 0.0, 1.4)), 0.7, shadow=False)
                s.capsule(self.gun, add(j["chest"], (-1.6, -2.2, 1)), add(j["chest"], (-2.4, -2.6, 7)), 0.45)
            tip = None
        elif self.weapon == "medkit":
            white, cross = ramp((232, 232, 224)), [nearest((214, 34, 30))] * 4
            # The aid bag on the back and the helmet carry red crosses.
            bag = add(mix(j["hip"], j["chest"], 0.75), (0, -2.6, 0.2))
            for centre, size in ((bag, 1.3), (add(head, (0, 0.2, 2.6)), 0.9)):
                if centre is bag:
                    s.ball(white, centre, 1.3)
                    centre = add(centre, (0, -1.8, 0.8))
                s.capsule(cross, add(centre, (-size, 0, 0)), add(centre, (size, 0, 0)), 0.55, shadow=False, flat=True)
                s.capsule(cross, add(centre, (0, -size, 0)), add(centre, (0, size, 0)), 0.55, shadow=False, flat=True)
            case = add(j["handr"], (0.6, 0, -1.8)) if alive else muzzle
            if busy:
                case = (3.6, 4.0, 0.9)
                s.capsule(white, j["handl"], add(j["handl"], (1.6, 0.4, -0.6)), 0.7, shadow=False)
                green = [nearest((120, 240, 110))] * 4
                glint = (0.0, 4.4, 6.0 + busy % 4)
                if busy % 2:
                    s.capsule(green, add(glint, (-0.9, 0, 0)), add(glint, (0.9, 0, 0)), 0.45, shadow=False)
                    s.capsule(green, add(glint, (0, 0, -0.9)), add(glint, (0, 0, 0.9)), 0.45, shadow=False)
            s.capsule(white, add(case, (0, -1.1, 0)), add(case, (0, 1.1, 0)), 1.1)
            s.capsule(cross, add(case, (-0.8, 0, 1.5)), add(case, (0.8, 0, 1.5)), 0.5, shadow=False, flat=True)
            s.capsule(cross, add(case, (0, -0.8, 1.5)), add(case, (0, 0.8, 1.5)), 0.5, shadow=False, flat=True)
            tip = None
        else:  # engineer: red tool case and a wrench
            case = ramp((206, 44, 32))
            p = add(j["handr"], (0.6, 0, -1.8)) if alive else muzzle
            s.capsule(case, add(p, (0, -1.3, 0)), add(p, (0, 1.3, 0)), 1.5)
            s.capsule(ramp((170, 176, 184)), j["handl"], add(j["handl"], (-0.6, 1.0, 3.4)), 0.65)
            tip = None
        if flash and tip:
            aim = mix(stock, tip, 1.0 + 2.2 / max(1.0, math.dist(stock, tip)))
            s.ball([self.flash[1]] * 4, aim, 1.7, shadow=False)
            s.ball([self.flash[3]] * 4, add(aim, (0, -0.4, 0.3)), 0.9, shadow=False)
            s.capsule([self.flash[0]] * 4, aim, mix(stock, tip, 1.0 + 6.0 / max(1.0, math.dist(stock, tip))), 0.8, shadow=False)

    def pose(self, anim, i):
        """(joints, draw options) of one man in frame i."""
        count = ANIMS[anim][0]
        options = {}
        if anim == "stand":
            j = standing()
        elif anim == "run":
            j = running(i / count)
        elif anim == "shoot":
            kick = (1.0, 0.4, 0.0)[i % 3]
            j, options = aiming(kick), {"flash": i % 3 == 0}
            if self.weapon == "launcher" and i:
                options["flash"] = i == 1
            if self.weapon == "sniper":
                options["flash"] = i == 0
                j = aiming(1.6 if i == 0 else max(0.0, 1.0 - i * 0.25))
        elif anim == "prone-stand":
            j = prone()
        elif anim == "prone-run":
            j = prone(i / count)
        elif anim == "prone-shoot":
            j, options = prone(kick=(1.0, 0.0)[i % 2]), {"flash": i % 2 == 0}
        elif anim in ("liedown", "standup"):
            f = (i + 1) / 3
            j = blend(standing(), prone(), f if anim == "liedown" else 1 - f)
        elif anim == "parachute":
            j = standing()
            j.update(ell=(-3.8, 0, 12.0), elr=(3.8, 0, 12.0), handl=(-3.2, 0, 15.0), handr=(3.2, 0, 15.0),
                     footl=(-1.2, 0.8, 1.0), footr=(1.4, -0.8, 1.6), stock=(3.2, -1, 5), muzzle=(2.4, 2.5, 11))
        elif anim == "idle1":  # a look to the left, then to the right
            j = standing()
            turn = (0, -1, -1.6, -1.6, -0.6, 0, 1, 1.6, 1.6, 0.6)[i]
            j["head"] = add(j["head"], (turn, -abs(turn) * 0.3, 0))
            j["chest"] = add(j["chest"], (turn * 0.3, 0, 0))
        elif anim == "idle2":  # shoulders the weapon, shifts weight and settles again
            up = (0, .3, .7, 1, 1, 1, 1, 1, .7, .4, .15, 0)[i]
            rest = standing()
            rest.update(stock=(2.6, 0.2, 7.0), muzzle=(2.0, 0.6, 14.4), handr=(2.6, 0.6, 8.0),
                        elr=(3.4, 0.2, 6.8), handl=(-2.8, 0.6, 5.4), ell=(-3.2, 0.2, 7.2))
            j = blend(standing(), rest, up)
            j["head"] = add(j["head"], (0.5 * sin(i), 0, 0))
        elif anim == "heal":
            f = min(1.0, (i + 1) / 2) if i < count - 1 else 0.5
            j, options = blend(standing(), treating(i), f), {"busy": i + 1}
        elif anim == "prone-heal":
            j, options = prone(i / count), {"busy": i + 1}
            j.update(footl=(-1.8, -7.4, 0.7), footr=(1.8, -7.4, 0.7), kneel=(-2.0, -4.6, 0.9), kneer=(2.0, -4.6, 0.9))
        elif anim == "die5":
            j, options = burning(i, count), {"charred": min(1.0, i / 7), "alive": i < 2}
        else:
            j, options = death(int(anim[3]), i, count), {"alive": i < 2}
        if self.weapon == "tablet" and anim in ("shoot", "prone-shoot"):
            # The operator has no gun to flash: the thumbs work the sticks instead.
            j["handl"], j["handr"] = add(j["handl"], (0, 0, 1.2 * (i % 2))), add(j["handr"], (0, 0, 1.2 * (1 - i % 2)))
            j["head"] = add(j["head"], (0.8 * (i % 2), 0, 0.6 * (i % 2)))
        return j, options

    def frame(self, anim, facing, i):
        directional = ANIMS[anim][1]
        squad = len(self.squad)
        s = Scene(facing * 45 if directional else 180, scale=0.86 if squad > 1 else 1.14)
        flames = []
        for man, (x, y) in enumerate(self.squad):
            # The men of a squad neither step, shoot nor fall in unison.
            count, at = ANIMS[anim][0], i
            if anim in ("run", "shoot", "prone-run", "prone-shoot"):
                at = (i + man * 2) % count
            elif anim.startswith(("die", "idle")):
                at = max(0, min(count - 1, i - man if anim.startswith("die") else (i + man * 4) % count))
            j, options = self.pose(anim, at)
            if anim in ("die1", "die2") and man == 1:
                j, options = death(3 - int(anim[3]), at, count), {"alive": at < 2}
            elif anim == "die4" and man:
                j = {k: add(v, (-((-1) ** man) * 5 * min(1, at / 6), 0, 0)) for k, v in j.items()}
            # Positions are relative to the squad, not turned with each man's own offset.
            man_scene = Scene(facing * 45 if directional else 180, scale=s.scale, offset=(x, y))
            self.draw(man_scene, j, **options)
            s.shapes += man_scene.shapes
            if anim == "die5" and i < count - 2:
                flames.append((man_scene, j, at))
        for man_scene, j, at in flames:
            rng = random.Random(at * 7 + len(s.shapes))
            before = len(man_scene.shapes)
            for k in ("hip", "chest", "head", "shr", "shl"):
                if rng.random() < 0.85:
                    base = add(j[k], (rng.uniform(-1.5, 1.5), 1.0, rng.uniform(-0.5, 1.0)))
                    man_scene.capsule([self.flash[0]] * 4, base, add(base, (rng.uniform(-1, 1), 0, rng.uniform(2, 5))), 1.3, 0.4, shadow=False)
                    man_scene.ball([self.flash[2]] * 4, add(base, (0, 0.8, 0)), 0.8, shadow=False)
            s.shapes += man_scene.shapes[before:]
        image = Image.new("P", (SIZE, SIZE), 0)
        image.putdata(s.render(SIZE, GROUND))
        return image


def layout(name):
    """{animation: (first frame, frames per facing, facings)} for the animations this soldier has."""
    result, start = {}, 0
    for anim, (count, directional, _) in ANIMS.items():
        if name == "e6" and anim in ("shoot", "prone-shoot"):
            continue
        if name == "medi":
            if anim in ("shoot", "prone-shoot", "idle2"):
                continue
        elif anim in ("heal", "prone-heal"):
            continue
        facings = 8 if directional else 1
        result[anim] = (start, count, facings)
        start += count * facings
    return result


def build(name):
    soldier = Soldier(name)
    frames = []
    for anim, (start, count, facings) in layout(name).items():
        assert start == len(frames)
        frames += [soldier.frame(anim, f, i) for f in range(facings) for i in range(count)]
    assert all(f.getbbox() for f in frames), name
    save_sheet(BITS / f"ez{name.removeprefix('ez')}.png", SIZE, frames)
    print(f"built {name}: {len(frames)} frames")


def sequences():
    lines = ["# Written by tools/art/infantry.py: eight headings; see ANIMS there.", ""]
    for name in SOLDIERS:
        if name == "medi":  # written to sequences/stock.yaml by stock.py
            continue
        stem = f"ez{name.removeprefix('ez')}"
        lines.append(f"{name}:")
        if name in ("ezsniper", "ezoperator"):
            lines.append("\tInherits: e1")
        table = layout(name)
        aliases = {"stand2": "stand", "prone-stand2": "prone-stand"}
        for key, anim in [(a, a) for a in table] + [(a, b) for a, b in aliases.items()]:
            start, count, facings = table[anim]
            entry = [f"\t{key}:", f"\t\tFilename: {stem}.png", f"\t\tStart: {start}", f"\t\tLength: {count}",
                     f"\t\tStride: {count}", f"\t\tFacings: {facings}"]
            if ANIMS[anim][2]:
                entry.append(f"\t\tTick: {ANIMS[anim][2]}")
            lines += entry
        lines += ["\ticon:", f"\t\tFilename: {stem}icon.png", ""]
    (ROOT / "mods" / "ezd" / "sequences" / "infantry.yaml").write_text("\n".join(lines))


if __name__ == "__main__":
    for name in sys.argv[1:] or SOLDIERS:
        build(name)
    sequences()
