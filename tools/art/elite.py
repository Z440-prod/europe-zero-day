#!/usr/bin/env python3
"""National soldiers, defences and elite units. Usage: elite.py soldiers | models [NAME...] | icons | sequences | sheet OUT

soldiers draws the ten soldiers with pixel.py; models renders the defences and elite units with Blender (their
models are in elite_models.py; EZD_NO_CAMEOS=1 skips the cameos, EZD_CAMEOS_ONLY=1 the sprites); icons writes
the cameos; sequences writes mods/ezd/sequences/elite.yaml; sheet makes contact sheets and lists each sprite's
share of player colour.
"""
import sys
from math import cos, pi, sin

import infantry
from build import BITS, ROOT, nearest, save_sheet
from infantry import ANIMS, add, blend, mix, standing
from pixel import OUTLINE, TEAM, ramp

LABELS = {
    "ezmarine": "Royal Marine", "ezlegion": "Legionnaire", "ezpzgren": "Panzergren.", "ezbersag": "Bersagliere",
    "ezmortar": "Mortar Team", "ezgrom": "GROM", "ezstugna": "Stugna Team", "ezflamer": "Flame Rocket",
    "ezberet": "Maroon Beret", "ezranger": "Arctic Ranger",
    "ezskysabre": "Sky Sabre", "ezfortgun": "Fortress Gun", "ezrailgun": "Railgun", "ezrapid76": "76mm Rapid Gun",
    "ezmortarbunker": "Mortar Bunker", "ezpilica": "Pilica", "ezfpvnest": "FPV Nest", "ezpantsir": "Pantsir",
    "ezkorkut": "Korkut", "ezrbs15": "RBS 15",
    "ezapache": "Apache", "ezleclerc": "Leclerc XLR", "ezpanther": "KF51 Panther", "ezariete": "Ariete C2",
    "ezleo2e": "Leopard 2E", "ezk2": "K2 Tank", "ezneptune": "Neptune", "ezarmata": "T-14 Armata",
    "ezkizilelma": "Kizilelma", "ezstrv122": "Strv 122",
}

# image: (vest, headgear, weapon, positions of the men). Uniforms are in the player's colour.
SOLDIERS = {
    "ezmarine": ((74, 84, 52), (40, 116, 62), "satchel", ((0, 0),)),
    "ezlegion": ((150, 122, 78), (240, 238, 228), "rifle", ((0, 0),)),
    "ezpzgren": ((88, 96, 72), (84, 98, 76), "fausts", ((0, 0),)),
    "ezbersag": ((128, 112, 74), (112, 108, 72), "carbine", ((0, 0),)),
    "ezmortar": ((150, 126, 82), (128, 116, 76), "mortar", ((-2.6, 0), (5.2, -2.6))),
    "ezgrom": ((58, 60, 54), (52, 54, 50), "manpad", ((0, 0),)),
    "ezstugna": ((96, 108, 62), (106, 114, 70), "stugna", ((-2.4, 0), (5.4, -3.0))),
    "ezflamer": ((70, 66, 58), (56, 54, 50), "flame", ((0, 0),)),
    "ezberet": ((44, 46, 50), (134, 24, 40), "smg", ((0, 0),)),
    "ezranger": ((226, 232, 236), (236, 240, 244), "sniper", ((0, 0),)),
}


def pair(point, dx):
    return add(point, (-dx, 0, 0)), add(point, (dx, 0, 0))


class Elite(infantry.Soldier):
    def __init__(self, name):
        vest, hat, self.weapon, self.squad = SOLDIERS[name]
        self.name = name
        self.vest, self.hat = ramp(vest), ramp(hat)
        self.skin, self.gun, self.boot = ramp((206, 148, 108)), ramp((44, 44, 46)), ramp((62, 50, 38))
        self.flash = [nearest(c) for c in ((214, 92, 20), (250, 170, 40), (255, 226, 110), (255, 250, 214))]

    def pose(self, anim, i):
        crew = self.weapon in ("mortar", "stugna")
        if crew and anim in ("shoot", "prone-shoot"):
            # A crewed weapon is served from the knee, also under fire.
            j = infantry.treating(0)
            nod = (0.9, 0.5, 0.2, 0, 0, 0)[i]
            j["head"] = add(j["head"], (0, -nod * 0.5, -nod))
            return j, {"flash": i < 2, "deployed": i + 1}
        saved, self.weapon = self.weapon, {"manpad": "launcher", "flame": "launcher"}.get(self.weapon, self.weapon)
        j, options = super().pose(anim, i)
        self.weapon = saved
        if saved == "manpad" and anim == "shoot":
            j["head"] = add(j["head"], (0, -0.6, 0.3))
            options["up"] = True
        return j, options

    def hat_on(self, s, j, team):
        """Headgear tells the countries apart, so it is drawn a little large."""
        head, hat = j["head"], self.hat
        name = self.name
        black = ramp((34, 34, 38))
        s.ball(self.skin, add(head, (0, 0.95, -0.85)), 1.65)
        if name in ("ezmarine", "ezberet"):
            s.ball(ramp((78, 52, 34)), add(head, (0, -0.4, 0.1)), 1.75)
            s.capsule(hat, add(head, (-0.7, 0, 1.4)), add(head, (1.5, -0.1, 1.0)), 1.75, 1.45)
            s.ball([nearest((232, 206, 110))] * 4, add(head, (-0.9, 1.5, 1.6)), 0.5, shadow=False)
        elif name == "ezlegion":
            s.capsule(hat, add(head, (0, -0.2, 0.7)), add(head, (0, -0.2, 2.9)), 1.75, 1.85)
            s.capsule(black, *pair(add(head, (0, 1.7, 0.3)), 0.8), 0.6)
            s.ball(ramp((70, 46, 30)), add(head, (0, 1.4, -2.0)), 1.15)
        elif name == "ezranger":
            s.ball(hat, add(head, (0, -0.4, 0.6)), 2.2)
            s.capsule(hat, add(head, (0, -1.0, -1.0)), add(j["chest"], (0, -0.8, 1.2)), 1.8, 1.9)
            s.capsule(black, *pair(add(head, (0, 2.0, -0.1)), 0.8), 0.55, shadow=False)
        else:
            s.ball(hat, add(head, (0, -0.2, 0.65)), 2.05)
            if name != "ezflamer":
                s.capsule(team, add(head, (0, -1.5, 1.6)), add(head, (0, 0.8, 2.2)), 0.8, shadow=False)
        if name == "ezbersag":
            # The plume of cockerel feathers falls to the right.
            for dy, dz, r in ((0.8, 1.9, 1.0), (-0.6, 1.0, 1.35), (-1.8, -0.4, 1.3), (-2.8, -1.6, 0.9)):
                s.ball(ramp((26, 44, 44)), add(head, (2.3, dy, dz)), r)
        elif name == "ezflamer":
            s.ball(black, add(head, (0, 1.7, -0.9)), 1.35)
            s.ball(ramp((120, 128, 116)), add(head, (0.9, 2.6, -1.6)), 0.75)
            for p in pair(add(head, (0, 2.4, 0.1)), 0.8):
                s.ball([nearest((236, 190, 80))] * 4, p, 0.5, shadow=False)
        elif name in ("ezgrom", "ezpzgren"):
            s.capsule(black, *pair(add(head, (0, 1.8, 0.7)), 1.0), 0.6)

    def tube(self, s, colour, a, b, r, ends=1.25):
        s.capsule(colour, a, b, r)
        for p in (a, b):
            s.ball(self.gun, p, r * ends)

    def draw(self, s, j, flash=False, charred=0.0, alive=True, busy=0, deployed=0, up=False):
        uniform, vest, team, hat, skin = TEAM, self.vest, TEAM, self.hat, self.skin
        role = self.squad.index(s.offset)
        if charred:
            black = ramp((40, 32, 28))
            uniform = vest = self.hat = self.skin = black
            team = black if charred < 1 else TEAM
        for side in "lr":
            s.capsule(uniform, j["hip"], j["knee" + side], 1.5, 1.25)
            s.capsule(uniform, j["knee" + side], j["foot" + side], 1.35, 1.1)
            s.ball(self.boot, add(j["foot" + side], (0, 0.3, -0.2)), 1.05)
        s.capsule(uniform, j["hip"], j["chest"], 2.0, 2.2)
        waist, breast = mix(j["hip"], j["chest"], 0.5), mix(j["hip"], j["chest"], 0.95)
        # The plate carrier covers the chest only: seen from behind the man is in the player's colour.
        s.capsule(vest, add(waist, (0, 0.75, 0)), add(breast, (0, 0.75, -0.4)), 1.75, 1.8)
        if self.name == "ezranger":
            s.capsule(vest, add(breast, (0, -0.5, 0.6)), add(breast, (0, -0.7, -1.0)), 2.3, 2.1)
        for side in "lr":
            s.ball(team, j["sh" + side], 1.7)
            s.capsule(uniform, j["sh" + side], j["el" + side], 1.25, 1.05)
            s.capsule(uniform, j["el" + side], j["hand" + side], 1.0, 0.85)
            s.ball(self.skin, j["hand" + side], 0.75)
        self.hat_on(s, j, team)
        tip = self.arm(s, j, role, alive, deployed, up)
        self.hat, self.skin = hat, skin
        if flash and tip:
            a, b = tip
            big = {"flame": 1.7, "mortar": 1.25, "stugna": 1.4, "manpad": 1.3}.get(self.weapon, 0.85 if self.weapon == "smg" else 1.0)
            length = max(0.1, sum((v - u) ** 2 for u, v in zip(a, b)) ** 0.5)
            at = lambda d: tuple(v + (v - u) * d / length for u, v in zip(a, b))
            s.capsule([self.flash[0]] * 4, at(1.5), at(5.5 * big), 1.1 * big, 0.5, shadow=False)
            s.ball([self.flash[1]] * 4, at(1.8), 1.6 * big, shadow=False)
            s.ball([self.flash[3]] * 4, add(at(1.6), (0, -0.4, 0.4)), 0.9 * big, shadow=False)
            if self.weapon in ("manpad", "flame", "stugna"):
                # Back-blast.
                back = lambda d: tuple(u - (v - u) * d / length for u, v in zip(a, b))
                s.capsule(ramp((196, 190, 180)), back(1.5), back(5), 1.0, 1.7, shadow=False)

    def arm(self, s, j, role, alive, deployed, up):
        """The weapon and load. Returns two points along the barrel, the second at the muzzle, or None."""
        stock, muzzle, head, gun = j["stock"], j["muzzle"], j["head"], self.gun
        back = add(mix(j["hip"], j["chest"], 0.8), (0, -2.3, 0))
        kind = self.weapon
        if kind in ("satchel", "rifle", "fausts", "carbine", "smg"):
            reach = {"carbine": 0.85, "satchel": 0.85, "smg": 0.75}.get(kind, 1.05)
            tip = mix(stock, muzzle, reach)
            s.capsule(gun, stock, tip, 0.8, 0.55)
            grip = mix(stock, muzzle, 0.45)
            s.capsule(gun, grip, add(grip, (0, 0, -2.0)), 0.6)
            if kind == "rifle":
                s.capsule(ramp((112, 84, 50)), stock, mix(stock, muzzle, 0.3), 0.85)
                s.capsule(ramp((158, 132, 88)), add(back, (-1.5, 0, 1.6)), add(back, (1.5, 0, 1.6)), 1.0)
            if kind == "smg":
                # A fat suppressor.
                s.capsule(ramp((74, 76, 82)), tip, mix(stock, muzzle, 1.15), 0.95)
                tip = mix(stock, muzzle, 1.15)
            if kind == "satchel":
                block = ramp((172, 138, 78))
                s.capsule(block, add(back, (-1.0, -0.5, -0.6)), add(back, (1.0, -0.5, -0.6)), 1.7)
                s.capsule(gun, add(back, (-1.4, -1.6, 0.2)), add(back, (1.4, -1.6, 0.2)), 0.6, shadow=False)
                s.ball([nearest((255, 60, 40))] * 4, add(back, (0.2, -1.6, 1.4)), 0.7, shadow=False)
            if kind == "fausts":
                # A Panzerfaust 3 slung across the back, its warhead over the left shoulder.
                a, b = add(back, (2.6, -0.4, -2.4)), add(back, (-2.6, -0.2, 3.4))
                s.capsule(ramp((96, 112, 70)), a, b, 0.85)
                s.capsule(ramp((190, 164, 74)), b, add(b, (-1.2, 0, 1.6)), 1.45, 0.6)
            return stock, tip
        if kind == "sniper":
            white = ramp((214, 222, 226))
            far = mix(stock, muzzle, 1.5)
            s.capsule(white, stock, mix(stock, muzzle, 0.95), 0.85, 0.7)
            s.capsule(gun, mix(stock, muzzle, 0.95), far, 0.5)
            s.capsule(gun, add(mix(stock, muzzle, 0.25), (0, 0, 1.3)), add(mix(stock, muzzle, 0.65), (0, 0, 1.3)), 0.65)
            return stock, far
        if kind in ("manpad", "flame"):
            if not alive:
                a, b = add(stock, (-1, -1, 0)), add(muzzle, (1, 1, 0))
            elif up:
                a, b = add(head, (2.6, -4.2, -4.2)), add(head, (2.6, 4.6, 3.6))
            else:
                a, b = add(head, (2.6, -4.4, -1.6)), add(head, (2.6, 4.8, -0.8))
            if kind == "manpad":
                self.tube(s, ramp((112, 122, 78)), a, b, 0.85, 1.35)
                s.capsule(gun, mix(a, b, 0.62), add(mix(a, b, 0.62), (0, 0.6, -2.0)), 0.8)
            else:
                self.tube(s, ramp((88, 92, 62)), a, b, 1.3, 1.1)
                s.capsule([nearest((224, 120, 32))] * 4, mix(a, b, 0.7), mix(a, b, 0.76), 1.45, shadow=False)
                # A second round on the back.
                self.tube(s, ramp((186, 96, 34)), add(back, (-1.2, 0.2, -1.6)), add(back, (-1.2, 0.2, 2.0)), 0.95, 1.0)
            return a, b
        if kind == "mortar":
            steel, bomb = ramp((104, 110, 104)), ramp((140, 146, 78))
            if deployed and not role:
                foot, mouth = (0.0, 4.2, 0.6), (0.0, 7.0, 9.4)
                s.capsule(gun, add(foot, (-1.4, 0, 0)), add(foot, (1.4, 0, 0)), 1.0)
                for x in (-2.4, 2.4):
                    s.capsule(gun, mix(foot, mouth, 0.7), (x, 9.6, 0.5), 0.5)
                s.capsule(steel, foot, mouth, 1.15)
                return foot, mouth
            if role:
                hand = add(j["handr"], (0, 0.6, 0.8 + (deployed > 3)))
                s.capsule(bomb, add(hand, (-0.4, 0, -1)), add(hand, (0.4, 0, 1.4)), 1.05, 0.6)
                s.capsule(ramp((112, 96, 60)), add(back, (0, -0.4, -1.4)), add(back, (0, -0.4, 0.8)), 1.3)
            else:
                a, b = (add(head, (2.6, -4.4, -3.0)), add(head, (2.6, 4.0, 0.2))) if alive else (stock, muzzle)
                s.capsule(steel, a, b, 1.15)
                s.ball(gun, a, 1.4)
            return None
        # Stugna: the launcher on its tripod, and a second man with the next missile.
        tube = ramp((92, 108, 62))
        if deployed and not role:
            a, b = (0.4, 1.8, 7.0), (0.4, 10.6, 7.6)
            for foot in ((-2.8, 4.0, 0.5), (3.4, 4.0, 0.5), (0.4, 9.4, 0.5)):
                s.capsule(gun, (0.4, 6.0, 5.8), foot, 0.55)
            self.tube(s, tube, a, b, 1.35, 1.12)
            s.capsule(gun, (-1.6, 4.4, 6.6), (-1.6, 5.8, 6.6), 0.95)
            return a, b
        if alive:
            a, b = add(head, (2.7, -5.0, -2.4)), add(head, (2.7, 4.6, -1.4))
            if role and not deployed:
                a, b = add(back, (-3.0, -0.6, -1.2)), add(back, (3.0, -0.6, 2.2))
            elif role:
                a, b = add(j["handl"], (-1.2, 0.4, 0.2)), add(j["handr"], (3.6, 0.4, 0.2))
        else:
            a, b = add(stock, (-1, -1, 0)), add(muzzle, (1, 1, 0))
        self.tube(s, tube, a, b, 1.2, 1.12)
        return None


def rim(frame):
    """The outline takes a dark shade of the player's colour wherever it borders on it."""
    ink, size = nearest(OUTLINE), frame.width
    data = list(frame.getdata())
    result = data[:]
    for i, v in enumerate(data):
        if v == ink:
            x = i % size
            around = [data[k] for k, ok in ((i - 1, x), (i + 1, x < size - 1), (i - size, i >= size),
                                            (i + size, i < size * (size - 1))) if ok]
            own = sum(80 <= n < 96 for n in around)
            if own and own >= sum(n > 4 and n != ink and not 80 <= n < 96 for n in around):
                result[i] = 93
    frame.putdata(result)
    return frame


def soldiers():
    for name in SOLDIERS:
        man = Elite(name)
        frames = [rim(man.frame(anim, f, i)) for anim, (_, count, facings) in infantry.layout(name).items()
                  for f in range(facings) for i in range(count)]
        assert all(f.getbbox() for f in frames), name
        save_sheet(BITS / f"{name}.png", infantry.SIZE, frames)
        print(f"built {name}: {len(frames)} frames", flush=True)


def soldier_sequences(name):
    table = infantry.layout(name)
    lines = [f"{name}:", "\tInherits: e1"]
    for key, anim in [(a, a) for a in table] + [("stand2", "stand"), ("prone-stand2", "prone-stand")]:
        start, count, facings = table[anim]
        lines += [f"\t{key}:", f"\t\tFilename: {name}.png", f"\t\tStart: {start}", f"\t\tLength: {count}",
                  f"\t\tStride: {count}", f"\t\tFacings: {facings}"]
        if ANIMS[anim][2]:
            lines.append(f"\t\tTick: {ANIMS[anim][2]}")
    return lines


def share(cells):
    """Least and mean share of player colour among the opaque pixels of the frames, shadow left out."""
    shares = []
    for cell in cells:
        data = [v for v in cell.getdata() if v and v != 4]
        shares.append(sum(80 <= v < 96 for v in data) / max(1, len(data)))
    return min(shares), sum(shares) / len(shares)


def soldier_sheet(out):
    from PIL import Image, ImageDraw

    import preview
    picks = []
    for anim, frame in (("stand", None), ("run", 1), ("shoot", 0), ("prone-shoot", 0), ("die1", 8), ("die2", 4),
                        ("die4", 4), ("die5", 5)):
        start, count, facings = infantry.layout("ezmarine")[anim]
        picks += [start + count * f + (frame or 0) for f in ((0, 1, 2, 3, 4, 5, 6, 7) if frame is None else (1, 4, 6) if facings > 1 else (0,))]
    from stock import cells
    sheet = Image.new("RGB", (len(picks) * 40, len(SOLDIERS) * 40), preview.GROUND)
    draw = ImageDraw.Draw(sheet)
    for y, name in enumerate(SOLDIERS):
        colours, raw = preview.frames(name), cells(name)
        for x, i in enumerate(picks):
            sheet.paste(colours[i], (x * 40, y * 40))
        start = infantry.layout(name)["prone-stand"][0]
        print(name, "player colour least %.2f mean %.2f (standing, running, shooting)" % share(raw[:start]),
              "least %.2f (whole sheet)" % share(raw)[0])
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out)



TANKS = ("ezleclerc", "ezpanther", "ezariete", "ezleo2e", "ezk2", "ezarmata", "ezstrv122")
UNITS = (*TANKS, "ezneptune", "ezapache", "ezkizilelma")
# Defences and their flash; the last two have no turret.
DEFENCES = {"ezskysabre": "launch", "ezfortgun": "gun", "ezrailgun": "rail", "ezrapid76": "gun", "ezpilica": "quick",
            "ezpantsir": "launch", "ezkorkut": "quick", "ezrbs15": "launch", "ezmortarbunker": "gun", "ezfpvnest": None}
MUZZLES = {
    "gun": dict(Filename="gunfire2.shp", Length=5), "quick": dict(Filename="minigun.shp", Length=6, Facings=8),
    "launch": dict(Filename="ezfx_launch.png", Length=6, Facings=8, Tick=80),
    "rail": dict(Filename="ezfx_laserglow.png", Length=4),
}


def sequences(names):
    """Write the sequence file for the images in names."""
    from sequences import entry, facing, specs, wreck_entry
    specs()  # makes the Blender modules importable
    from buildanim import IDLE, MAKE
    blocks = []
    for name in names:
        sheet = f"{name}.png"
        if name in SOLDIERS:
            lines = soldier_sequences(name)
        elif name in DEFENCES:
            lines = [f"{name}:"] + entry("make", Filename=sheet, Start=2 * IDLE, Length=MAKE, Tick=70)
            lines += entry("idle", Filename=sheet, Length=IDLE, Tick=120)
            lines += entry("damaged-idle", Filename=sheet, Start=IDLE, Length=IDLE, Tick=120)
            if name not in ("ezmortarbunker", "ezfpvnest"):
                lines += entry("turret", Filename=sheet, Start=2 * IDLE + MAKE, Facings=32, UseClassicFacings=False)
            if DEFENCES[name]:
                lines += entry("muzzle", **MUZZLES[DEFENCES[name]])
        elif name == "ezapache":
            lines = [f"{name}:"] + entry("idle", **facing(sheet, 0, 2, 2, 40))
            lines += entry("rotor", Filename="ezrotor.png", Start=0, Length=4)
            lines += entry("slow-rotor", Filename="ezrotor.png", Start=4, Length=8)
            lines += entry("muzzle", **MUZZLES["quick"])
        elif name == "ezkizilelma":
            lines = [f"{name}:"] + entry("idle", **facing(sheet, 0, 4, 4, 90)) + entry("muzzle", **MUZZLES["quick"])
        else:
            states = 3 if name in TANKS else 5
            lines = [f"{name}:"] + entry("idle", **facing(sheet, 0, 1, states)) + entry("move", **facing(sheet, 0, 3, states, 70))
            if name in TANKS:
                lines += entry("turret", **facing(f"{name}-turret.png", 0, 1, 1)) + entry("muzzle", **MUZZLES["gun"])
            else:
                lines += entry("fire", **facing(sheet, 3, 2, states, 4000)) + entry("muzzle", **MUZZLES["launch"])
            lines += wreck_entry()
        blocks.append("\n".join(lines + entry("icon", Filename=f"{name}icon.png")))
    path = ROOT / "mods" / "ezd" / "sequences" / "elite.yaml"
    path.write_text("# Written by tools/art/elite.py.\n\n" + "\n\n".join(blocks) + "\n")


def models(names):
    """Render the named defences and units (four Blender threads) and write their sheets."""
    import shutil
    import subprocess
    import types

    import build
    build.LABELS.update(LABELS)
    for name in names:
        shutil.rmtree(build.WORK / name, ignore_errors=True)
    build.WORK.mkdir(parents=True, exist_ok=True)
    runs = []
    for i in range(4):
        if names[i::4]:
            log = open(build.WORK / f"elite-{i}.log", "w")
            runs.append(subprocess.Popen(
                [build.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-t", "1", "--python-expr",
                 f"import sys; sys.path.insert(0, {str(build.HERE)!r}); import elite_models", "-P",
                 build.HERE / "scene.py", "--", build.WORK, *names[i::4]], stdout=log, stderr=subprocess.STDOUT))
    if any([run.wait() for run in runs]):
        sys.exit(f"Blender failed, see {build.WORK}/elite-*.log")
    for module in ("bpy", "bmesh", "mathutils"):
        stub = types.ModuleType(module)
        stub.Vector, stub.noise = object, None
        sys.modules.setdefault(module, stub)
    import elite_models  # noqa: F401
    from models import MODELS
    for name in names:
        build.assemble(name, {k: v for k, v in MODELS[name].items() if k != "build"})
        print(f"built {name}", flush=True)


def icons(names):
    """Cameos from the paintings icons/NAME.jpg; units without one keep the render that models made."""
    from PIL import Image

    from build import ICONS, write_icon
    for name in names:
        if (ICONS / f"{name}.jpg").exists():
            write_icon(name, LABELS[name], Image.open(ICONS / f"{name}.jpg"), painted=True)


def drawn():
    """The images whose sheet exists, in the order of LABELS."""
    return [name for name in LABELS if (BITS / f"{name}.png").exists()]


def model_sheet(out, names):
    """Contact sheet: turret on hull at eight headings, then the animation states."""
    from PIL import Image, ImageDraw

    import preview
    from stock import cells
    rows = []
    for name in names:
        colours, raw = preview.frames(name), cells(name)
        clear = [Image.frombytes("L", f.size, bytes(255 if v else 0 for v in f.getdata())) for f in raw]
        pick = lambda c, m, i: (c[i], m[i])
        if name in DEFENCES:
            turret = len(raw) > 28
            row = [[pick(colours, clear, k)] + ([pick(colours, clear, 28 + k * 4)] if turret else []) for k in range(8)]
            row += [[pick(colours, clear, 8 + k)] + ([pick(colours, clear, 40)] if turret else []) for k in (0, 3)]
            row += [[pick(colours, clear, k)] for k in (17, 20, 23, 26)]
            shares = share(raw[:8]), share(raw[28:]) if turret else None
        else:
            states = len(raw) // 32
            row = [[pick(colours, clear, k * 4 * states)] for k in range(8)] + [[pick(colours, clear, 10 * states + k)] for k in range(states)]
            shares = share(raw), None
            if name in TANKS:
                c, r = preview.frames(f"{name}-turret"), cells(f"{name}-turret")
                m = [Image.frombytes("L", f.size, bytes(255 if v else 0 for v in f.getdata())) for f in r]
                for k, parts in enumerate(row):
                    parts.append(pick(c, m, k * 4 if k < 8 else 10))
                shares = share(raw), share(r)
        print(name, "player colour (least, mean): body %.2f %.2f" % shares[0], "turret %.2f %.2f" % shares[1] if shares[1] else "")
        rows.append((name, row))
    sheet = Image.new("RGB", (14 * 64, len(rows) * 64), preview.GROUND)
    draw = ImageDraw.Draw(sheet)
    for y, (name, row) in enumerate(rows):
        for x, parts in enumerate(row):
            for image, mask in parts:
                sheet.paste(image, (x * 64 + (64 - image.width) // 2, y * 64 + (64 - image.height) // 2), mask)
        draw.text((2, y * 64), name, fill=(255, 255, 255))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(out)


def icon_sheet(out):
    from PIL import Image
    names = [n for n in LABELS if (BITS / f"{n}icon.png").exists()]
    sheet = Image.new("RGB", (10 * 66, (len(names) + 9) // 10 * 50))
    for i, name in enumerate(names):
        sheet.paste(Image.open(BITS / f"{name}icon.png").convert("RGB"), (i % 10 * 66 + 1, i // 10 * 50 + 1))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(out)


if __name__ == "__main__":
    command, *arguments = sys.argv[1:] or [""]
    if command == "soldiers":
        soldiers()
    elif command == "models":
        models(arguments or [*DEFENCES, *UNITS])
    elif command == "icons":
        icons(arguments or LABELS)
    elif command == "sequences":
        sequences(drawn())
    elif command == "sheet":
        # OUT-soldiers.png, OUT-defences.png, OUT-units.png and OUT-icons.png
        out, have = arguments[0], drawn()
        soldier_sheet(f"{out}-soldiers.png")
        for kind, names in (("defences", DEFENCES), ("units", UNITS)):
            if [n for n in names if n in have]:
                model_sheet(f"{out}-{kind}.png", [n for n in names if n in have])
        icon_sheet(f"{out}-icons.png")
    else:
        sys.exit(__doc__)
