#!/usr/bin/env python3
"""Order every buildable armed mod unit to attack a suitable unarmed target and check that it takes damage."""
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

from arena import combat_map, terrain

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("duel", ROOT / "tools/duel-test.py")
duel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(duel)

WIDTH, COLUMNS = 256, 6

actors, weapons = duel.rules("Rules"), duel.rules("Weapons")
# Map rule overrides must spell actor names as the rule files do.
spelled = {key.lower(): key for path in duel.files("Rules") for key, _, _ in duel.parse(path)}
units = []
for name, data in actors.items():
    if not name.startswith("ez") or "Buildable" not in data or "~disabled" in duel.field(data, "Buildable", "Prerequisites"):
        continue
    valid = set()
    for key in data:
        if key.split("@")[0] == "Armament":
            weapon = weapons.get(duel.field(data, key, "Weapon").lower(), {})
            valid |= {t.strip() for t in duel.field(weapon, "ValidTargets", default="Ground,Water").split(",")}
    if not valid:
        continue
    water = duel.field(data, "Mobile", "Locomotor") == "naval"
    if water:
        target = "lst"
    elif valid & {"Ground", "GroundActor"}:
        target = "e6" if "Infantry" in valid else "harv"
    elif "AirborneActor" in valid and "Drone" not in valid:
        target = "tran"
    else:
        target = "ezscout"
    units.append((name, target, water))

HEIGHT = 40 + 34 * -(-len(units) // COLUMNS)
out = ROOT / "mods/ezd/maps/zz-test-units"
shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Unit attacks")
terrain(out, WIDTH, HEIGHT)
text = text.replace("MapSize: 176,128", f"MapSize: {WIDTH},{HEIGHT}").replace(
    "Bounds: 1,1,174,126", f"Bounds: 1,1,{WIDTH - 2},{HEIGHT - 2}")

# Naval scenarios get a patch of water (template 1) painted into the clear map.
terrain_data = bytearray((out / "map.bin").read_bytes())
placed, attacks, watch = "", [], []
for i, (name, target, water) in enumerate(units):
    x, y = 25 + 40 * (i % COLUMNS), 20 + 34 * (i // COLUMNS)
    if water:
        for cx in range(x - 9, x + 6):
            for cy in range(y - 4, y + 5):
                offset = 17 + 3 * (cx * HEIGHT + cy)
                terrain_data[offset:offset + 3] = bytes((1, 0, 0))
    # Power for the static defences, out of the way of the shot.
    if "Mobile" not in actors[name] and "Aircraft" not in actors[name]:
        placed += f"\tpower{i}: powr\n\t\tOwner: Multi0\n\t\tLocation: {x - 8},{y + 6}\n"
    placed += f"\ta{i}: {name}\n\t\tOwner: Multi0\n\t\tLocation: {x - 6},{y}\n"
    placed += f"\tt{i}: {target}\n\t\tOwner: Blue\n\t\tLocation: {x},{y}\n"
    # Orders on unseen targets are ignored, and several units outrange their own sight.
    placed += f"\ts{i}: ezscout\n\t\tOwner: Multi0\n\t\tLocation: {x},{y + 4}\n"
    attacks.append(f"a{i}>t{i}")
    watch.append(f"t{i}")
(out / "map.bin").write_bytes(terrain_data)

blue = "\tPlayerReference@Blue:\n\t\tName: Blue\n\t\tNonCombatant: True\n\t\tFaction: england\n\t\tEnemies: Multi0\n"
human = "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps"
assert human in text
text = text.replace(human, human + ", Blue").replace("Actors:\n", blue + "\nActors:\n" + placed)
(out / "map.yaml").write_text(text)

rules = (out / "rules.yaml").read_text().rstrip("\n") + (
    "\n\tTestHarness:\n\t\tRevealAll: true\n"
    f"\t\tAttacks: {', '.join(attacks)}\n\t\tWatch: {', '.join(watch)}\n"
    "\t\tResultTick: 700\n\t\tExitTick: 710\n")
# Attackers only shoot what they are ordered to, so one scenario cannot pass another.
for name, _, _ in units:
    if "AutoTarget" in actors[name]:
        rules += f"{spelled[name]}:\n\tAutoTarget:\n\t\tInitialStance: HoldFire\n\t\tInitialStanceAI: HoldFire\n"
for target in sorted({t for _, t, _ in units}):
    rules += f"{spelled.get(target, target.upper())}:\n\tHealth:\n\t\tHP: 200000\n"
(out / "rules.yaml").write_text(rules)

sys.exit(0) if "--map-only" in sys.argv else None
run = subprocess.run([ROOT / "tools/run-test.sh", out.name, "590"], capture_output=True, text=True)
log = run.stdout
if run.returncode or "HARNESS exit" not in log:
    print(log[-4000:], run.stderr[-2000:])
    sys.exit(run.returncode or 1)
health = {name: int(value) for name, value in re.findall(r"result (t\d+)=(\d+)", log)}
failed = 0
for i, (name, target, _) in enumerate(units):
    hp = health.get(f"t{i}")
    ok = hp is None or hp < 100
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name} vs {target}: {'destroyed' if hp is None else f'{hp}%'}")
print(f"{len(units) - failed} passed, {failed} failed")
sys.exit(bool(failed))
