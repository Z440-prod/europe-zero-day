#!/usr/bin/env python3
"""Make a throwaway copy of a map with AI players and the test harness. Usage: testmap.py [map] [ticks] [spawns] [timestep]

spawns: comma list of spawn numbers for the computer players, counted from 1; spawn 0 is the idle local player."""
import re
import shutil
import sys
from pathlib import Path

maps = Path(__file__).parent.parent / "mods" / "ezd" / "maps"
name = sys.argv[1] if len(sys.argv) > 1 else "europe"
if name not in ("europe", "central-europe", "world"):
    sys.exit("Choose europe, central-europe or world")
ticks = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
out = maps / f"zz-test-{name}"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(maps / name, out)

text = (out / "map.yaml").read_text()
starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
rules = (out / "rules.yaml").read_text()
homelands = re.search(r"Homelands: (.+)", rules)[1].split(", ")
assert len(homelands) == len(starts)
players, actors = [], []
chosen = [int(n) for n in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else list(range(1, len(starts)))
timestep = int(sys.argv[4]) if len(sys.argv) > 4 else 0
bots = [f"Bot{i}" for i in chosen]
for i, bot in zip(chosen, bots):
    at = starts[i]
    faction = homelands[i]
    enemies = ", ".join(b for b in bots if b != bot) + ", Creeps, Multi0"
    players.append(f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n\t\tBot: normal\n\t\tFaction: {faction}\n\t\tEnemies: {enemies}\n")
    actors.append(f"\tBotMcv{i}: mcv\n\t\tOwner: {bot}\n\t\tLocation: {at}\n")
if len(starts) not in (4, 8, 10):
    sys.exit("Unexpected spawn count")
text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
text = re.sub(r"Faction: \w+\n(?:\t\tLockFaction: True\n)?\t\tEnemies: Creeps\n",
              f"Faction: {homelands[0]}\n\t\tLockFaction: True\n\t\tEnemies: Creeps, {', '.join(bots)}\n", text, count=1)
text = text.replace("Title: ", "Title: TEST ").replace("Actors:\n", "".join(players) + "\nActors:\n" + "".join(actors))
if "Rules: rules.yaml" not in text:
    text += "\nRules: rules.yaml\n"
(out / "map.yaml").write_text(text)
shots = [100, 200, 300, ticks - 80]
(out / "rules.yaml").write_text(
    rules + "\tTestHarness:\n"
    f"\t\tScreenshotTicks: {', '.join(map(str, shots))}\n"
    f"\t\tCameraCells: {', '.join(starts[i] for i in ((1, 5, 9, 2) if len(starts) == 10 else (0, 1, 2, 3)))}\n"
    f"\t\tExitTick: {ticks}\n\t\tRevealAll: True\n"
    f"Player:\n\tBotReport:\n\t\tFinalTick: {ticks - 1}\n\t\tTimestep: {timestep}\n")
print(out)
