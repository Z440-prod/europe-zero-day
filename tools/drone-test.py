#!/usr/bin/env python3
"""Scripted drone fights: does each drone hurt, and does each counter stop it? Exits non-zero on failure."""
import argparse
from arena import combat_map
import re
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).parent.parent
maps = root / "mods" / "ezd" / "maps"
out = maps / "zz-test-drones"

manual_cases = [f"{size}-{target}" for size in ("single", "group") for target in ("unit", "building", "ground")]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--manual", choices=manual_cases, help="Open a timed scenario for a human right-click test.")
manual = parser.parse_args().manual

if manual:
    # Each run gets a fresh target and leaves normal drone stances intact.
    size, target = manual.split("-")
    count = 1 if size == "single" else 3
    kind = "ezloiter" if target == "ground" else "ezfpv"
    out = maps / ("zz-test-" + manual)
    shutil.rmtree(out, ignore_errors=True)
    text = combat_map(out, "Drone " + manual)
    x, y = 88, 64
    drones = [f"drone{i}" for i in range(count)]
    actors = [(name, kind, "Multi0", -8, 2 * i - count + 1) for i, name in enumerate(drones)]
    # An unarmed scout reveals the target beyond the FPVs' own sight.
    actors.append(("spotter", "ezscout", "Multi0", 5, 5))
    target_kind = {"unit": "2tnk", "building": "powr"}.get(target)
    watched = drones.copy()
    if target_kind:
        actors.append(("victim", target_kind, "Creeps", 6, 0))
        watched.append("victim")
    block = "".join(f"\t{name}: {actor}\n\t\tOwner: {owner}\n\t\tLocation: {x + dx},{y + dy}\n"
                    for name, actor, owner, dx, dy in actors)
    text = text.replace("Actors:\n", "Actors:\n" + block)
    (out / "map.yaml").write_text(text)
    with (out / "rules.yaml").open("a") as rules:
        rules.write(f"\tTestHarness:\n\t\tCameraCells: {x},{y}\n\t\tScreenshotTicks: 30\n"
                    f"\t\tWatch: {', '.join(watched)}\n\t\tResultTick: 1500\n\t\tExitTick: 1510\n"
                    f"{kind.upper()}:\n\tDroneOrderProbe:\n")
        if target_kind:
            # Leave enough health for all three attackers to reach the same target.
            rules.write(f"{target_kind.upper()}:\n\tHealth:\n\t\tHP: 120000\n")
    action = ("Ctrl-right-click an empty grass cell" if target == "ground" else f"right-click the enemy {target}")
    print(f"Select the {count} attacking drone(s) on the left and {action}. The result is sampled at tick 1500.", flush=True)
    run = subprocess.run([root / "tools/run-test.sh", out.name, "300"], capture_output=True, text=True)
    observed = set(re.findall(r"^HARNESS click (drone\d+) " + ("ForceAttack Terrain" if target == "ground" else "Attack victim")
                              + r"$", run.stdout, re.M))
    fired = set(re.findall(r"^HARNESS fired (drone\d+)$", run.stdout, re.M))
    hp = dict(re.findall(r"HARNESS result (\w+)=(\d+)", run.stdout))
    passed = (not run.returncode and observed == fired == set(drones) and all(hp.get(n) == "0" for n in drones)
              and (not target_kind or int(hp.get("victim", 100)) < 100))
    if not passed:
        print(run.stdout, run.stderr)
        sys.exit(f"FAIL {manual}: orders={sorted(observed)}, fired={sorted(fired)}, health={hp}")
    print(f"PASS {manual}: orders={sorted(observed)}, fired={sorted(fired)}, health={hp}")
    shutil.rmtree(out)
    sys.exit(0)

# name: (attacker, defenders as (type, dx, dy), expected health of the first defender afterwards)
SCENARIOS = {
    "fpv": ("ezfpv", [("2tnk", 0, 0)], lambda hp: hp < 75),
    "loiter": ("ezloiter", [("2tnk", 0, 0)], lambda hp: hp < 50),
    "strike": ("ezstrike", [("2tnk", 0, 0)], lambda hp: hp < 50),
    # The jammer weakens a drone to half strength but does not stop it.
    "jammer": ("ezfpv", [("2tnk", 0, 0), ("mrj", 1, 0)], lambda hp: 75 <= hp < 100),
    "laser": ("ezloiter", [("2tnk", 0, 0), ("ezlaser", 1, 0), ("powr", 3, 2)], lambda hp: hp == 100),
    "flak": ("ezloiter", [("2tnk", 0, 0), ("ftrk", 1, 0), ("ftrk", 0, 1)], lambda hp: hp >= 95),
    "building": ("ezloiter", [("powr", 0, 0)], lambda hp: hp < 50),
}

# Given attack-move past the target by the human player, whose drones start in their own default stance.
MOVES = {"amove": ("ezfpv", [("2tnk", 0, 0)], lambda hp: hp < 75)}
SCENARIOS.update(MOVES)

# Carriers fire from near their longest range, a scout spotting: the slow drones must still arrive.
# name: (carrier, cells to the target, jammer beside the target)
CARRIERS = {
    "swarm": ("ezswarm", 10, False),
    "fpvtruck": ("ezfpvtruck", 8, True),
    "lancet": ("ezlancet", 14, False),
    "lancetjam": ("ezlancet", 14, True),
    "wing": ("ezwingswarm", 12, True),
}

# In these the attacking drone must also die.
COUNTERS = ("jammer", "laser", "flak")

shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Drone engagements")
starts = [(18 + 34 * (i % 5), 22 + 35 * (i // 5)) for i in range(len(SCENARIOS))]
actors, attacks, moves = "", [], []
for (name, (attacker, defenders, _)), (x, y) in zip(SCENARIOS.items(), starts):
    actors += f"\t{name}_a: {attacker}\n\t\tOwner: Multi0\n\t\tLocation: {x - 5},{y}\n"
    for i, (kind, dx, dy) in enumerate(defenders):
        actors += f"\t{name}_d{i}: {kind}\n\t\tOwner: Blue\n\t\tLocation: {x + dx},{y + dy}\n"
    if name in MOVES:
        moves.append(f"{name}_a>{x + 4}|{y}")
    else:
        attacks.append(f"{name}_a>{name}_d0")

# Send six orders through the same mouse targeter as the game window.
probes, clicks = {}, []
for i, case in enumerate(manual_cases):
    size, target = case.split("-")
    x, y = 17 + 28 * i, 90
    actors += f"\tspotter{i}: ezscout\n\t\tOwner: Multi0\n\t\tLocation: {x + 5},{y + 5}\n"
    kind = {"unit": "3tnk", "building": "weap"}.get(target)
    if kind:
        actors += f"\tvictim{i}: {kind}\n\t\tOwner: Blue\n\t\tLocation: {x + 6},{y}\n"
    group = []
    for j in range(3 if size == "group" else 1):
        name = f"probe{i}_{j}"
        attacker = "ezfpv" if kind else "ezloiter"
        actors += f"\t{name}: {attacker}\n\t\tOwner: Multi0\n\t\tLocation: {x - 8},{y + 2 * j - (2 if size == 'group' else 0)}\n"
        group.append(name)
        probes[name] = f"Attack victim{i}" if kind else "ForceAttack Terrain"
    clicked = f"victim{i}" if kind else f"{x + 6}|{y}"
    clicks.append(f"{'+'.join(group)}>{clicked}")
# Their own row, below the mouse orders.
carried = {}
for i, (name, (carrier, reach, jammed)) in enumerate(CARRIERS.items()):
    x, y = 22 + 34 * i, 114
    actors += f"\t{name}_a: {carrier}\n\t\tOwner: Multi0\n\t\tLocation: {x - reach},{y}\n"
    actors += f"\t{name}_d0: 3tnk\n\t\tOwner: Blue\n\t\tLocation: {x},{y}\n"
    actors += f"\t{name}_s: ezscout\n\t\tOwner: Multi0\n\t\tLocation: {x},{y - 8}\n"
    if jammed:
        actors += f"\t{name}_j: mrj\n\t\tOwner: Blue\n\t\tLocation: {x + 2},{y}\n"
    attacks.append(f"{name}_a>{name}_d0")
    carried[name] = f"{name}_d0"
players = "\tPlayerReference@Blue:\n\t\tName: Blue\n\t\tNonCombatant: True\n\t\tFaction: england\n\t\tEnemies: Multi0\n"
human = "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps"
assert human in text
text = text.replace(human, human + ", Blue")
text = text.replace("Actors:\n", players + "\nActors:\n" + actors)
(out / "map.yaml").write_text(text)
(out / "rules.yaml").write_text(
    (out / "rules.yaml").read_text() + "\tTestHarness:\n"
    f"\t\tAttacks: {', '.join(attacks)}\n"
    f"\t\tMouseAttacks: {', '.join(clicks)}\n"
    f"\t\tAttackMoves: {', '.join(moves)}\n"
    f"\t\tWatch: {', '.join(n + s for n in SCENARIOS for s in ('_d0', '_a'))}, {', '.join(carried.values())}\n"
    "\t\tResultTick: 400\n\t\tExitTick: 410\n"
    "EZFPV:\n\tDroneOrderProbe:\nEZLOITER:\n\tDroneOrderProbe:\n"
    "3TNK:\n\tHealth:\n\t\tHP: 120000\nWEAP:\n\tHealth:\n\t\tHP: 120000\n")

run = subprocess.run([root / "tools" / "run-test.sh", out.name, "300"], capture_output=True, text=True)
log = run.stdout
if run.returncode:
    print(log, run.stderr)
    sys.exit(run.returncode)
health = {name: int(value) for name, value in re.findall(r"result (\w+)_d0=(\d+)", log)}
attackers = {name: int(value) for name, value in re.findall(r"result (\w+)_a=(\d+)", log)}
failed = len(SCENARIOS) + len(CARRIERS) - len(health) + int("HARNESS exit" not in log)
events = set(log.splitlines())
for name, order in probes.items():
    if f"HARNESS click {name} {order}" not in events or f"HARNESS fired {name}" not in events:
        print(f"FAIL {name}: expected {order} and a shot")
        failed += 1
if not failed:
    print(f"Observed all {len(probes)} drone attacks in {len(manual_cases)} single and group scenarios.")
for name, (attacker, defenders, ok) in SCENARIOS.items():
    if name in health:
        passed = ok(health[name])
        if name in COUNTERS:
            passed = passed and attackers[name] == 0
        failed += not passed
        against = " + ".join(kind for kind, _, _ in defenders)
        print(f"{'PASS' if passed else 'FAIL'} {name}: {attacker} vs {against} -> {defenders[0][0]} at {health[name]}%, {attacker} at {attackers[name]}%")
for name, (carrier, reach, jammed) in CARRIERS.items():
    if name in health:
        passed = health[name] < 100
        failed += not passed
        where = f"{reach} cells{' through a jammer' if jammed else ''}"
        print(f"{'PASS' if passed else 'FAIL'} {name}: {carrier} at {where} -> 3tnk at {health[name]}%")
if failed:
    print(log[-3000:])
    sys.exit(1)
shutil.rmtree(out)
