#!/usr/bin/env python3
"""Render models with Blender and turn the passes into game sprites. Usage: build.py NAME... | all | icons [NAME...]

"all" builds the generic battle tank, FPV drone and data centre; production.py builds everything else.
Options: --cameos renders only the icons, --sprites (or --no-cameos) leaves them alone, --jobs N sets the number of
Blender processes.

Sprites are indexed PNG sheets using the game's palette indices (80-95 take the player's colour, 4 is shadow).
Cameos are game-palette 64x48 RGBA PNGs with a name strip in the style of the classic ones.
The palette is only read at build time from the installed content; it is not stored in the repository.
"""
import math
import os
import random
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
BITS = ROOT / "mods" / "ezd" / "bits"
WORK = HERE / "out" / "render"
# Painted cameo artwork, one JPEG per label; it replaces the render when present.
ICONS = HERE / "icons"
BLENDER = Path(os.environ.get("BLENDER", Path.home() / ".local/opt/blender-5.2.6-linux-x64/blender"))
PALETTE = ROOT / "tools" / "mapgen" / "out" / "art" / "temperat.pal"
sys.path.insert(0, str(HERE))
import buildanim  # noqa: E402
import font  # noqa: E402

BASE = ["ezmbt", "ezfpv", "cydc"]

# Model name to cameo label.
LABELS = {
    "ezmbt": "Battle Tank", "ezfpv": "FPV Drone", "cydc": "Data Centre",
    "challenger": "Challenger 3", "leopard": "Leopard 2A8", "centauro": "Centauro II", "ifv": "Fighting IFV",
    "pizarro": "Pizarro", "borsuk": "Borsuk", "cv90": "CV90", "ugv": "Ground Robot", "skyranger": "Skyranger",
    "ftrk": "Flak Truck", "hv_rail": "Railgun Tank", "apc": "APC", "arty": "Artillery", "caesar": "CAESAR",
    "krab": "Krab", "tos": "TOS-1A", "hv_mlrs": "Rocket Battery", "swarm": "Swarm Carrier",
    "fpvtruck": "FPV Truck", "lancet": "Lancet", "autoharv": "Auto Harvester", "jammer": "Jammer",
    "scout": "Scout Drone", "loiter": "Loiter Drone", "strike": "Strike UAV", "intercept": "Interceptor",
    "tb2": "TB2", "rafale": "Rafale", "gripen": "Gripen", "hv_fighter": "Stealth Jet", "hv_bomber": "Bomber Raid",
    "hv_cruise": "Cruise Salvo", "hv_hyper": "Hypersonic", "heli": "Attack Heli", "tran": "Transport",
    "hv_gunship": "Gunship", "mangusta": "A129 Mangusta", "atak": "T129 ATAK", "sea": "Sea Drone",
    "magura": "Magura", "s80": "S-80", "e1": "Assault Squad", "e3": "AT Team", "e6": "Engineer",
    "operator": "Drone Operator", "sniper": "Sniper", "hub": "Drone Hub", "laser": "Point Laser",
    "dragonfire": "DragonFire", "net": "Drone Net", "cy_cmd": "Cyber Centre", "hv_bmb": "Bomber Command",
    "hv_cms": "Strategic Cmd", "hv_hsm": "Missile Site", "hv_hbomb": "H-Bomb Silo", "hv_hbombpower": "Hydrogen Bomb",
    "hv_sam": "Long Range SAM", "nuclear": "Nuclear Plant",
    "fusion": "Fusion Plant", "finance": "Finance Centre",
    # Doctrines, support powers and cyber actions: cameo only.
    "storm": "Storm Shadow", "frenchcruise": "Cruise Strike", "surge": "Industry", "landing": "Landing",
    "airlift": "Airlift", "mobilise": "Mobilisation", "raid": "Drone Raid", "blackout": "Blackout",
    "control": "Drone Patrol", "refining": "Ore Reprocessing", "composite": "Composite", "optics": "Thermal Optics",
    "armour": "Armour", "air": "Air and Drones", "cyber": "Cyber", "scan": "Recon Sweep", "precision": "Precision",
    "gunrun": "Gun Run", "emp": "EMP", "elite": "Elite Drop", "cy_air": "Air Gap", "cy_backdoor": "Backdoor",
    "cy_bak": "Backups", "cy_ddos": "DDoS", "cy_enc": "Encryption", "cy_fw": "Cyber Shield", "cy_grid": "Grid Attack",
    "cy_hijack": "Takeover", "cy_honey": "Honeypot", "cy_ins": "Inertial", "cy_lockdown": "Lockdown",
    "cy_pay": "Pay Ransom", "cy_ransom": "Ransomware", "cy_scan": "SOC Scan", "cy_spoof": "GPS Spoof",
    "cy_worm": "Worm",
    # Stock buildings the mod renames.
    "afld": "Air Base", "atek": "Tech Centre",
    # Stock units and buildings the mod keeps, and the country choices: painted cameos only.
    "brik": "Concrete Wall",
    "ca": "Cruiser",
    "dd": "Destroyer",
    "dome": "Radar Dome",
    "fix": "Service Depot",
    "gun": "Turret",
    "harvhalf": "Ore Truck",
    "harvempty": "Ore Truck",
    "caturret": "Cruiser",
    "ddturret": "Destroyer",
    "harv": "Ore Truck",
    "lst": "Transport",
    "mcv": "MCV",
    "medi": "Medic",
    "pbox": "Pillbox",
    "powr": "Power Plant",
    "proc": "Ore Refinery",
    "sam": "SAM Site",
    "sbag": "Sandbags",
    "ss": "Submarine",
    "syrd": "Naval Yard",
    "tent": "Barracks",
    "weap": "War Factory",
    "country_england": "Britain",
    "country_france": "France",
    "country_germany": "Germany",
    "country_italy": "Italy",
    "country_spain": "Spain",
    "country_poland": "Poland",
    "country_ukraine": "Ukraine",
    "country_russia": "Russia",
    "country_turkey": "Turkey",
    "country_sweden": "Sweden",
    # The world map: own units and powers of its six new countries, and the heavy transport helicopter.
    "abrams": "M1A2 Abrams", "reaper": "MQ-9 Reaper", "99a": "Type 99A", "wingswarm": "Wing Swarm",
    "arjun": "Arjun Mk1A", "brahmos": "BrahMos", "type10": "Type 10", "aegis": "Aegis Destroyer",
    "aegisturret": "Aegis Destroyer", "guarani": "Guarani", "tucano": "Super Tucano", "chinook": "Chinook",
    "bomber": "Bomber Strike", "ballistic": "Missile Strike", "airdrop": "Armour Airdrop", "shield": "Missile Shield",
    "ambush": "Jungle Ambush",
    "country_usa": "USA", "country_china": "China", "country_eu": "European Union", "country_india": "India",
    "country_japan": "Japan", "country_brazil": "Brazil",
}


def output_name(name):
    """File stem used by the sequences."""
    return name if name.startswith("ez") else "ez" + name


def game_palette():
    data = PALETTE.read_bytes()
    return [tuple(v * 4 for v in data[i * 3:i * 3 + 3]) for i in range(256)]


def quantise_table(colours):
    """A palette image restricted to ordinary colours (no transparency, shadow, player or cycling slots)."""
    usable = [i for i in range(16, 256) if not 80 <= i < 104]
    flat = []
    for i in usable:
        flat += colours[i]
    flat += list(colours[usable[0]]) * (256 - len(usable))
    image = Image.new("P", (1, 1))
    image.putpalette(flat)
    return image, usable


COLOURS = game_palette()
TABLE, USABLE = quantise_table(COLOURS)


def sprite_frame(work, stem, size):
    colour = Image.open(work / f"{stem}.png").convert("RGBA")
    mask_path = work / f"{stem}-mask.png"
    team = Image.new("L", (size, size))
    if mask_path.exists():
        mask = Image.open(mask_path).convert("RGBA")
        red = Image.composite(mask.getchannel("R"), Image.new("L", mask.size), mask.getchannel("A"))
        team = red.resize((size, size), Image.BOX)
    shadow_path = work / f"{stem}-shadow.png"
    shadow = Image.open(shadow_path).convert("RGBA").getchannel("A").resize((size, size), Image.BOX) \
        if shadow_path.exists() else None

    alpha = colour.getchannel("A").resize((size, size), Image.BOX)
    small = colour.resize((size, size), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(small.convert("RGB")).enhance(1.14)
    rgb = ImageEnhance.Color(rgb).enhance(1.08).filter(ImageFilter.UnsharpMask(0.7, 110, 1))

    # A darker rim along the silhouette separates units from the ground, as hand-drawn sprites do.
    solid = alpha.point(lambda a: 255 if a > 105 else 0)
    inner = solid.filter(ImageFilter.MinFilter(3))
    rim = ImageChops.subtract(solid, inner)
    if size > 36 or shadow is not None:
        rgb = Image.composite(ImageEnhance.Brightness(rgb).enhance(0.72), rgb, rim)
    indexed = rgb.quantize(palette=TABLE, dither=Image.Dither.NONE)

    out = Image.new("P", (size, size), 0)
    pixels = out.load()
    body, ink, colours, owned = solid.load(), indexed.load(), rgb.load(), team.load()
    cast = shadow.load() if shadow else None
    for y in range(size):
        for x in range(size):
            if body[x, y]:
                if owned[x, y] > 100:
                    r, g, b = colours[x, y]
                    light = (r * 299 + g * 587 + b * 114) / 1000
                    pixels[x, y] = 80 + max(0, min(15, int((200 - light) / 10)))
                else:
                    pixels[x, y] = USABLE[min(ink[x, y], len(USABLE) - 1)]
            elif cast and cast[x, y] > 80:
                pixels[x, y] = 4
    return out


def nearest(rgb):
    return min(USABLE, key=lambda j: sum((c - v) ** 2 for c, v in zip(COLOURS[j], rgb)))


def scorched(frame, name):
    """The damaged state: soot, rubble and small fires."""
    rng = random.Random(name)
    damage = frame.copy()
    mask = Image.new("L", frame.size)
    draw = ImageDraw.Draw(mask)
    spots = [(x, y) for y in range(frame.height) for x in range(frame.width) if frame.getpixel((x, y)) > 4]
    for k in range(7):
        x, y = rng.choice(spots)
        for _ in range(9):
            dx, dy = x + rng.randint(-4, 3), y + rng.randint(-3, 2)
            draw.ellipse((dx, dy, dx + rng.randint(1, 3), dy + rng.randint(1, 2)), fill=rng.randrange(1, 4))
        if k < 3:
            for fx, fy, level in ((0, 0, 4), (1, 0, 4), (0, -1, 5), (1, -1, 4), (0, -2, 5), (0, -3, 6), (-1, 0, 4)):
                draw.point((x + fx, y + fy), fill=level)
    tones = [nearest(v) for v in ((24, 20, 18), (48, 40, 34), (76, 64, 52), (210, 80, 20), (248, 170, 40), (250, 230, 130))]
    damage.putdata([tones[k - 1] if k and i > 4 else i for i, k in zip(frame.getdata(), mask.getdata())])
    return damage


def save_sheet(path, size, frames):
    columns = 16
    sheet = Image.new("P", (size * columns, size * ((len(frames) + columns - 1) // columns)), 0)
    sheet.putpalette([v for i in range(256) for v in (i, i, i)])
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % columns) * size, (i // columns) * size))
    info = PngInfo()
    info.add_text("FrameSize", f"{size},{size}")
    info.add_text("FrameAmount", str(len(frames)))
    sheet.save(path, pnginfo=info, transparency=0)


def write_icon(name, label, scene, painted=False):
    """scene: a render or, with painted, finished artwork whose tones are matched to the classic cameos."""
    assert font.width(label) < 63, label
    scene = scene.convert("RGB")
    if painted:
        # Centre crop to 4:3, then bring the average brightness to that of the classic set (docs/icon-style.md).
        width = min(scene.width, scene.height * 4 // 3)
        height = width * 3 // 4
        left, top = (scene.width - width) // 2, (scene.height - height) // 2
        scene = scene.crop((left, top, left + width, top + height))
        mean = min(250, max(5, ImageStat.Stat(scene.convert("L")).mean[0]))
        gamma = min(1.0, max(0.55, math.log(122 / 255) / math.log(mean / 255)))
        scene = scene.point(lambda v: round(255 * (v / 255) ** gamma))
    else:
        scene = ImageOps.autocontrast(scene, cutoff=(0.4, 0.4), preserve_tone=True)
    picture = scene.resize((64, 48), Image.LANCZOS)
    picture = ImageEnhance.Contrast(picture).enhance(1.06)
    picture = ImageEnhance.Color(picture).enhance(1.04)
    picture = picture.filter(ImageFilter.UnsharpMask(1.6, 60, 2)).filter(ImageFilter.UnsharpMask(0.6, 55, 2))
    if not painted:
        # Canvas grain, so flat renders break up into painted texture like the classic cameos.
        rng = random.Random(name)
        grain = Image.new("L", picture.size)
        grain.putdata([128 + int(rng.gauss(0, 4)) for _ in range(64 * 48)])
        picture = ImageChops.add(picture, Image.merge("RGB", [grain] * 3), 1.0, -128)

    strip = picture.crop((0, 39, 64, 48))
    picture.paste(ImageEnhance.Brightness(strip).enhance(0.45 if painted else 0.28), (0, 39))
    draw = ImageDraw.Draw(picture)
    font.centred(draw, label, 33, 42, (0, 0, 0))
    font.centred(draw, label, 32, 41, (244, 244, 244))
    if painted:
        draw.line((0, 0, 63, 0), fill=(228, 228, 224))
        draw.line((0, 0, 0, 47), fill=(228, 228, 224))
        draw.line((63, 1, 63, 47), fill=(0, 0, 0))
        draw.line((1, 47, 63, 47), fill=(0, 0, 0))
    else:
        draw.rectangle((0, 0, 63, 47), outline=(0, 0, 0))
    picture.quantize(palette=TABLE, dither=Image.Dither.FLOYDSTEINBERG).convert("RGBA").save(
        BITS / f"{output_name(name)}icon.png")


def assemble(name, spec):
    """Turn one model's render passes into its sheets and cameo."""
    work, stem = WORK / name, output_name(name)
    painted = ICONS / f"{name}.jpg"
    if "EZD_NO_CAMEOS" not in os.environ:
        write_icon(name, LABELS[name], Image.open(painted if painted.exists() else work / "cameo.png"), painted.exists())
    if spec.get("cameo_only") or "EZD_CAMEOS_ONLY" in os.environ:
        return name
    size = spec["frame"]
    frame = lambda s: sprite_frame(work, s, size)
    if spec.get("infantry"):
        # Soldiers are too small for renders; infantry.py draws them.
        import infantry
        infantry.build(name if name in infantry.SOLDIERS else output_name(name))
        infantry.sequences()
        return name
    if spec.get("anim"):
        frames = buildanim.frames_of(name, spec, frame, nearest)
        assert all(f.getbbox() for f in frames), name
        save_sheet(BITS / f"{stem}.png", size, frames)
        return name
    if "directions" in spec:
        for direction in spec["directions"]:
            save_sheet(BITS / f"{stem}{direction}.png", size, [frame(f"{direction}-00-00")])
        return name
    layers = list(spec.get("layers", {"body": None}))
    facings = lambda layer: [0] if spec.get("building") and layer == "body" else range(32)
    def count(layer):
        if "states" not in spec:
            return spec.get("phases", 1)
        return len(spec["states"]) if layer == "body" else spec.get("turret_phases", 1)

    sheets = {layer: [frame(f"{layer}-{f:02d}-{p:02d}") for f in facings(layer) for p in range(count(layer))]
              for layer in layers}
    frames = sheets.pop("body")
    for block, headings, poses in spec.get("extra", ()):
        frames += [frame(f"{block}-{f:02d}-{p:02d}") for f in headings for p in range(len(poses))]
    if spec.get("building"):
        frames.append(scorched(frames[0], name))
    for layer, extra in sheets.items():
        if spec.get("append"):
            frames += extra
        else:
            save_sheet(BITS / f"{stem}-{layer}.png", size, extra)
    assert all(f.getbbox() for f in frames), name
    save_sheet(BITS / f"{stem}.png", size, frames)
    return name


def build(names, jobs=None):
    import importlib
    import types

    # The specs are plain data; stub the Blender-only modules so they can be read here.
    for module in ("bpy", "bmesh", "mathutils"):
        stub = types.ModuleType(module)
        stub.Vector, stub.noise = object, None
        sys.modules.setdefault(module, stub)
    specs = importlib.import_module("models").MODELS
    unknown = [n for n in names if n not in specs or n not in LABELS]
    if unknown:
        sys.exit(f"unknown models: {', '.join(unknown)}")

    jobs = jobs or max(1, min(4, os.cpu_count() // 3))
    threads = max(1, os.cpu_count() // jobs)
    for name in names:
        shutil.rmtree(WORK / name, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    # Spread the heavy turreted and infantry models evenly over the processes.
    cost = lambda n: 0 if specs[n].get("cameo_only") else len(specs[n].get("layers", ())) + 2 * bool(specs[n].get("infantry"))
    ordered = sorted(names, key=cost, reverse=True)
    runs = []
    for i in range(jobs):
        chunk = ordered[i::jobs]
        if chunk:
            log = open(WORK / f"blender-{i}.log", "w")
            runs.append((subprocess.Popen(
                [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-t", str(threads), "-P",
                 HERE / "scene.py", "--", WORK, *chunk], stdout=log, stderr=subprocess.STDOUT), log))
    failed = [log.name for process, log in runs if process.wait()]
    if failed:
        tail = Path(failed[0]).read_text()
        sys.exit(f"Blender failed, see {failed[0]}\n" + tail[tail.find("Traceback"):][:3000])
    with ProcessPoolExecutor() as pool:
        for name in pool.map(assemble, names, [{k: v for k, v in specs[n].items() if k not in ("build", "portrait")}
                                               for n in names]):
            print(f"built {name}")


def main(default):
    arguments = sys.argv[1:]
    jobs = None
    if "--jobs" in arguments:
        at = arguments.index("--jobs")
        jobs = int(arguments[at + 1])
        del arguments[at:at + 2]
    if "--sprites" in arguments or "--no-cameos" in arguments:
        arguments = [a for a in arguments if a not in ("--sprites", "--no-cameos")]
        os.environ["EZD_NO_CAMEOS"] = "1"
    if "--cameos" in arguments:
        arguments.remove("--cameos")
        os.environ["EZD_CAMEOS_ONLY"] = "1"
    names = [] if arguments == ["all"] else [n if n in LABELS else n.removeprefix("ez") for n in arguments]
    build(names or default, jobs)


def painted_icons(names=()):
    """Cameos of every painting in icons/ (or of the named ones), without Blender."""
    found = sorted(p.stem for p in ICONS.glob("*.jpg") if not names or p.stem in names)
    unlabelled = [n for n in found if n not in LABELS]
    if unlabelled:
        sys.exit(f"no label for: {', '.join(unlabelled)}")
    for name in found:
        write_icon(name, LABELS[name], Image.open(ICONS / f"{name}.jpg"), painted=True)
    print(f"{len(found)} painted cameos")


if __name__ == "__main__":
    if sys.argv[1:2] == ["icons"]:
        painted_icons(sys.argv[2:])
        sys.exit()
    if not sys.argv[1:]:
        sys.exit(__doc__)
    main(BASE)
