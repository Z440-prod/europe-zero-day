#!/usr/bin/env python3
"""The scan, strikes, national powers and economy in a running game. Exits non-zero on failure.

The script itself is OpenRA.Mods.Ezd/Traits/PowerTest.cs; this builds its test map and runs it.
"""
from arena import combat_map, terrain
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNTRIES = ["england", "france", "germany", "italy", "spain", "poland", "ukraine", "russia", "turkey", "sweden",
             "usa", "china", "eu", "india", "japan", "brazil"]
WIDTH, HEIGHT = 6 + 17 * len(COUNTRIES), 128
# The hero's ore field, and the harbour under Italy's base.
ORE = (range(4, 16), range(82, 92))
out = ROOT / "mods/ezd/maps/zz-test-power"

actors = []


def place(name, kind, owner, x, y):
    actors.append(f"\t{name}: {kind}\n\t\tOwner: {owner}\n\t\tLocation: {x},{y}\n")


for i, country in enumerate(COUNTRIES):
    x = 3 + 17 * i
    place(f"c{i}_fact", "fact", country, x, 3)
    place(f"c{i}_dome", "dome", country, x + 4, 3)
    for j in range(3):
        place(f"c{i}_powr{j}", "eznuclear", country, x + 4 * j, 8)
    if country in ("russia", "sweden"):
        place(f"c{i}_cmd", "ezcycmd", country, x + 9, 3)
    if country == "poland":
        place(f"c{i}_weap", "weap", country, x + 2, 13)
harbour = 3 + 17 * COUNTRIES.index("italy")
place("italy_syrd", "syrd", "italy", harbour + 4, 18)

place("h_fact", "fact", "Multi0", 18, 102)
place("h_dome", "dome", "Multi0", 24, 103)
place("h_proc", "proc", "Multi0", 8, 96)
place("h_weap", "weap", "Multi0", 14, 110)
place("h_tent", "tent", "Multi0", 22, 110)
place("h_atek", "atek", "Multi0", 28, 107)
place("h_afld", "afld", "Multi0", 34, 107)
for j in range(12):
    place(f"h_powr{j}", "eznuclear", "Multi0", 3 + 4 * j, 117)
# A building that is never touched, so the enemy stays in the game.
place("f_fact", "fact", "Foe", 168, 50)

shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Powers").replace("MapSize: 176,", f"MapSize: {WIDTH},").replace("Bounds: 1,1,174,", f"Bounds: 1,1,{WIDTH - 2},")
terrain(out, WIDTH, HEIGHT)
data = bytearray((out / "map.bin").read_bytes())
for x in range(harbour - 1, harbour + 14):
    for y in range(15, 26):
        offset = 17 + 3 * (x * HEIGHT + y)
        data[offset:offset + 3] = bytes((1, 0, 0))
for x in ORE[0]:
    for y in ORE[1]:
        offset = 17 + 3 * WIDTH * HEIGHT + 2 * (x * HEIGHT + y)
        data[offset:offset + 2] = bytes((1, 12))
(out / "map.bin").write_bytes(data)

players = "".join(f"\tPlayerReference@{name}:\n\t\tName: {name}\n\t\tFaction: {name}\n\t\tEnemies: Foe\n" for name in COUNTRIES)
players += ("\tPlayerReference@Foe:\n\t\tName: Foe\n\t\tFaction: england\n"
            f"\t\tEnemies: Multi0, {', '.join(COUNTRIES)}\n")
human = "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps"
assert human in text
text = text.replace(human, "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: france\n\t\tLockFaction: True\n\t\tEnemies: Creeps, Foe")
text = text.replace("Actors:\n", players + "\nActors:\n" + "".join(actors))
(out / "map.yaml").write_text(text)

# Only the waiting is shortened; every effect, duration and price is the released one.
overrides = {
    "Player": ["SpawnActorPower@EZSCAN", "AirstrikePower@EZPRECISION", "AirstrikePower@EZGUNRUN",
               "ParatroopersPower@EZELITE"],
    "FACT": ["AirstrikePower@EZSTORMSHADOW", "AirstrikePower@EZFRENCHCRUISE", "SpawnActorPower@EZSURGE",
             "ProduceActorPower@EZLANDING", "ParatroopersPower@EZAIRLIFT", "ProduceActorPower@EZMOBILISE",
             "AirstrikePower@EZRAID", "SpawnActorPower@EZPATROL", "AirstrikePower@EZBOMBER", "NukePower@EZBALLISTIC",
             "ParatroopersPower@EZAIRDROP", "SpawnActorPower@EZSHIELD", "ParatroopersPower@EZAMBUSH"],
    "ezcycmd": ["SpawnActorPower@EZBLACKOUT", "CyberPower@LOCKDOWN"],
}
fast = "".join(f"{actor}:\n" + "".join(f"\t{trait}:\n\t\tChargeInterval: 25\n" for trait in traits)
               for actor, traits in overrides.items())
rules = (out / "rules.yaml").read_text().rstrip("\n") + "\n\tPowerTest:\n\tMapOptions:\n\t\tGameSpeed: fastest\n" + fast
(out / "rules.yaml").write_text(rules)

sys.exit(0) if "--map-only" in sys.argv else None
run = subprocess.run([ROOT / "tools/run-test.sh", out.name, "900"], capture_output=True, text=True)
log = run.stdout
results = [line.removeprefix("HARNESS POWER ") for line in log.splitlines() if line.startswith("HARNESS POWER")]
print("\n".join(results))
passed = sum(line.startswith("PASS ") for line in results)
failed = sum(line.startswith("FAIL ") for line in results)
print(f"{passed} passed, {failed} failed")
if run.returncode or failed or "done" not in results or not passed:
    print(log[-4000:], run.stderr[-2000:])
    sys.exit(1)
shutil.rmtree(out)
