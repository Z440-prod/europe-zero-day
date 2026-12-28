#!/usr/bin/env python3
"""Write mods/ezd/sequences/animations.yaml: how vehicle and aircraft sheets animate. Usage: sequences.py [--world]

--world writes the units of the world map to world.yaml instead (landmarks.py adds the landmarks there).

The frame layout follows each model's animation states (vehicles.py, aircraft.py): 32 headings, each with its
states in a row. Soldiers are written by infantry.py.
"""
import importlib
import sys
import types

from build import ROOT, output_name

# Model to sequence image.
VEHICLES = {
    "apc": "apc", "ftrk": "ftrk", "arty": "arty", "ezmbt": "ezmbt", "ifv": "ezifv", "ugv": "ezugv",
    "swarm": "ezswarm", "challenger": "ezchallenger", "caesar": "ezcaesar", "leopard": "ezleopard",
    "skyranger": "ezskyranger", "centauro": "ezcentauro", "pizarro": "ezpizarro", "krab": "ezkrab",
    "borsuk": "ezborsuk", "cv90": "ezcv90", "fpvtruck": "ezfpvtruck", "tos": "eztos", "lancet": "ezlancet",
    "jammer": "mrj", "hv_mlrs": "ezhvmlrs", "hv_rail": "ezhvrail", "autoharv": "ezautoharv",
}
# Milliseconds per frame of "fire": a gun recoils and returns, a launcher stays empty, then half loaded.
FIRE_TICK = {"arty": 140, "caesar": 140, "krab": 140, "tos": 3200, "hv_mlrs": 4000, "swarm": 4500,
             "fpvtruck": 4500, "lancet": 4500}
AIRCRAFT = {"heli": "heli", "mangusta": "ezmangusta", "atak": "ezatak", "hv_gunship": "ezhvgunship",
            "tb2": "eztb2", "strike": "ezstrike", "loiter": "ezloiter", "intercept": "ezintercept"}
# Images with their own launch or gun flash (the others inherit one).
MUZZLES = ("ezhvmlrs", "eztos", "ezlancet", "ezhvrail")
# Helicopters and their rotor sheets; the Chinook has two.
ROTORS = {"heli": {"": "ezrotor"}, "ezhvgunship": {"": "ezrotor5"}, "tran": {"": "ezrotor3", "2": "ezrotor3"}}

SEQUENCES = ROOT / "mods" / "ezd" / "sequences"

# The world map's units: image names are "ez" plus the model.
WORLD_VEHICLES = ("abrams", "99a", "arjun", "type10", "guarani", "brahmos")
WORLD_AIRCRAFT = {"reaper": 50, "wingswarm": 120, "tucano": 50, "chinook": 160}
WORLD_POWERS = ("bomber", "ballistic", "airdrop", "shield", "ambush")


def specs():
    for module in ("bpy", "bmesh", "mathutils"):
        stub = types.ModuleType(module)
        stub.Vector, stub.noise = object, None
        sys.modules.setdefault(module, stub)
    return importlib.import_module("models").MODELS


def entry(name, **fields):
    return [f"\t{name}:"] + [f"\t\t{key}: {value}" for key, value in fields.items()]


def facing(filename, start, length, stride, tick=None):
    fields = dict(Filename=filename, Start=start, Length=length, Stride=stride, Facings=32, UseClassicFacings=False)
    if tick:
        fields["Tick"] = tick
    return fields


def update(path, blocks):
    """Replace or add the named top-level blocks of a sequence file and leave the others alone."""
    head, *old = path.read_text().rstrip("\n").split("\n\n") if path.exists() else ["# Written by tools/art/sequences.py and landmarks.py."]
    kept = {text.split(":", 1)[0]: text for text in old}
    path.write_text("\n\n".join([head, *{**kept, **blocks}.values()]) + "\n")


# A burning hulk: the flames loop for a while, then it burns out and breaks up.
WRECK = list(range(8)) * 3 + list(range(8, 24))


def wreck_entry():
    return entry("die", Filename="ezwreck.png", Frames=", ".join(map(str, WRECK)), Length=len(WRECK), Tick=140,
                 Facings=1, ZOffset=-511)


def world():
    models = specs()
    images = {}
    icon = lambda name: entry("icon", Filename=f"ez{name}icon.png")
    for name in WORLD_VEHICLES:
        sheet, states = f"ez{name}.png", len(models[name]["states"])
        lines = entry("idle", **facing(sheet, 0, 1, states)) + entry("move", **facing(sheet, 0, 3, states, 70))
        if "turret" in models[name]["layers"]:
            lines += entry("turret", **facing(f"ez{name}-turret.png", 0, 1, 1))
        if name == "guarani":
            lines += entry("muzzle", Filename="minigun.shp", Length=6, Facings=8)
        else:
            lines += entry("muzzle", Filename="gunfire2.shp", Length=5)
        if states == 5:
            lines += entry("fire", **facing(sheet, 3, 2, states, 4000))
        images[f"ez{name}"] = lines + wreck_entry() + icon(name)
    for name, tick in WORLD_AIRCRAFT.items():
        states = len(models[name]["states"])
        lines = entry("idle", **facing(f"ez{name}.png", 0, states, states, tick))
        for suffix in ("", "2") if name == "chinook" else ():
            lines += entry(f"rotor{suffix}", Filename="ezrotorl.png", Start=0, Length=4)
            lines += entry(f"slow-rotor{suffix}", Filename="ezrotorl.png", Start=4, Length=8)
        images[f"ez{name}"] = lines + icon(name)
    images["ezaegis"] = (entry("idle", **facing("ezaegis.png", 0, 4, 4, 220))
                         + entry("turret", **facing("ezaegisturret.png", 0, 1, 1))
                         + entry("muzzle", Filename="gunfire2.shp", Length=5) + icon("aegis"))
    images["eznational"] = [line for name in WORLD_POWERS for line in entry(name, Filename=f"ez{name}icon.png")]
    update(SEQUENCES / "world.yaml", {image: "\n".join([f"{image}:", *lines]) for image, lines in images.items()})


def main():
    models = specs()
    images = {}
    for model, image in VEHICLES.items():
        sheet, states = f"{output_name(model)}.png", len(models[model]["states"])
        lines = images.setdefault(image, [])
        lines += entry("idle", **facing(sheet, 0, 1, states))
        lines += entry("move", **facing(sheet, 0, 3, states, 70))
        if model in FIRE_TICK:
            lines += entry("fire", **facing(sheet, 3, 2, states, FIRE_TICK[model]))
        if model == "autoharv":
            lines += entry("harvest", **facing(sheet, 0, 3, states, 70))
        if model == "hv_rail":
            lines += entry("turret", **facing(sheet, 32 * states, 1, 1))
        if image in MUZZLES:
            lines += entry("muzzle", Filename="gunfire2.shp", Length=5, Start=0)
        lines += wreck_entry()
    for model, image in AIRCRAFT.items():
        images.setdefault(image, []).extend(entry("idle", **facing(f"{output_name(model)}.png", 0, 2, 2, 40)))
    for image, rotors in ROTORS.items():
        for suffix, sheet in rotors.items():
            images.setdefault(image, []).extend(
                entry(f"rotor{suffix}", Filename=f"{sheet}.png", Start=0, Length=4)
                + entry(f"slow-rotor{suffix}", Filename=f"{sheet}.png", Start=4, Length=8))
    images["ezglow"] = entry("idle", Filename="ezglow.png", Length=4, Tick=60, ZOffset=-1)
    images["ezwake"] = entry("idle", Filename="ezwake.png", Length=9, Tick=120, ZOffset=-1023)
    images["ezdust"] = entry("idle", Filename="ezdust.png", Length=8, Tick=80, ZOffset=-511)
    images["ezdish"] = entry("idle", Filename="ezdish.png", Length=6, Tick=110)
    text = "# Written by tools/art/sequences.py.\n\n" + "\n\n".join(
        "\n".join([f"{image}:", *lines]) for image, lines in images.items()) + "\n"
    (SEQUENCES / "animations.yaml").write_text(text)


if __name__ == "__main__":
    world() if "--world" in sys.argv else main()
