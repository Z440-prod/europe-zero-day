#!/usr/bin/env python3
"""Scripted cyber war: does each attack work, and does each counter stop it? Exits non-zero on failure.

The script itself is OpenRA.Mods.Ezd/Cyber/CyberTest.cs; this builds its test map and runs it.
"""
from arena import combat_map
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).parent.parent
maps = root / "mods" / "ezd" / "maps"
out = maps / "zz-test-cyber"

# name: (type, owner, start location index, dx, dy)
ACTORS = {
    "b_cmd": ("ezcycmd", "Blue", 0, 0, 0), "b_tent": ("tent", "Blue", 0, 6, 0), "b_far": ("tent", "Blue", 0, 24, 0),
    "b_dome": ("dome", "Blue", 0, 0, 4), "b_weap": ("weap", "Blue", 0, 4, 6),
    "b_drone": ("ezscout", "Blue", 0, 0, 14),
    "b_fact": ("fact", "Blue", 0, -8, 7), "b_silo": ("ezhvcms", "Blue", 0, -13, 7),
    **{f"b_powr{i}": ("powr", "Blue", 0, -14 + 4 * i, -12) for i in range(6)},
    "r_cmd": ("ezcycmd", "Red", 1, 4, 0), "r_exchange": ("exchange", "Red", 1, 0, 6),
    "r_dome": ("dome", "Red", 1, -4, 0), "r_powr0": ("powr", "Red", 1, -4, -5), "r_powr1": ("powr", "Red", 1, 1, -5),
    "r_powr2": ("powr", "Red", 1, 6, -5),
    "g_cmd": ("ezcycmd", "Green", 2, 0, 0), "g_dome": ("dome", "Green", 2, -4, 0),
    "g_powr0": ("powr", "Green", 2, -4, -5), "g_powr1": ("powr", "Green", 2, 1, -5), "g_powr2": ("powr", "Green", 2, 6, -5),
}
PLAYERS = {"Red": ("england", "Blue, Green"), "Blue": ("france", "Red"), "Green": ("sweden", "Red")}

shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Cyber")
starts = [(35, 38), (115, 25), (115, 85)]
actors = "".join(f"\t{name}: {kind}\n\t\tOwner: {owner}\n\t\tLocation: {starts[s][0] + dx},{starts[s][1] + dy}\n"
                 for name, (kind, owner, s, dx, dy) in ACTORS.items())
players = "".join(f"\tPlayerReference@{name}:\n\t\tName: {name}\n\t\tFaction: {faction}\n\t\tEnemies: {enemies}\n"
                  for name, (faction, enemies) in PLAYERS.items())
text = text.replace("Actors:\n", players + "\nActors:\n" + actors)
(out / "map.yaml").write_text(text)

# Standardize the damage target so the first ATGM volley cannot kill it before the spoof comparison.
fast = "MCV:\n\tHealth:\n\t\tHP: 1000000\nezcycmd:\n" + "".join(f"\tCyberPower@{p}:\n\t\tChargeInterval: 25\n"
                             for p in ("GRID", "RANSOM", "TAKEOVER", "LOCKDOWN"))
fast += "ezcyfw:\n\tBuildable:\n\t\tBuildDuration: 25\n\t\tBuildDurationModifier: 100\n"
rules = (out / "rules.yaml").read_text().rstrip("\n") + "\n\tCyberTest:\n" + fast
(out / "rules.yaml").write_text(rules)

run = subprocess.run([root / "tools" / "run-test.sh", out.name, "590"], capture_output=True, text=True)
log = run.stdout
if run.returncode:
    print(log, run.stderr)
    sys.exit(run.returncode)
results = [line for line in log.splitlines() if line.startswith("HARNESS CYBER")]
print("\n".join(line.removeprefix("HARNESS CYBER ") for line in results))
passed = sum(" PASS " in line for line in results)
failed = sum(" FAIL " in line for line in results)
print(f"{passed} passed, {failed} failed")
if failed or "HARNESS CYBER done" not in results or not passed:
    print(log[-3000:])
    sys.exit(1)
shutil.rmtree(out)
