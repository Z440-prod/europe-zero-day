#!/usr/bin/env python3
"""A test map where the local human player owns drones next to enemy targets, for playing by hand."""
import re
import shutil
from pathlib import Path

maps = Path(__file__).parent.parent / "mods" / "ezd" / "maps"
out = maps / "zz-test-play"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(maps / "europe", out)
text = (out / "map.yaml").read_text().replace("Title: ", "Title: TEST PLAY ")
x, y = map(int, re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)[2].split(","))

mine = [("ezfpv", -12, -6)] + [("ezfpv", -12 + i, 4 + j) for i in range(3) for j in range(2)]
mine += [("ezloiter", -3, -8), ("ezstrike", 0, -8), ("ezscout", 6, -8), ("e1", 0, 0),
         ("fact", -2, -2), ("powr", -5, 1), ("powr", -5, -3), ("ezhub", 1, 2), ("dome", 2, -3)]
theirs = [("2tnk", -7, -6), ("2tnk", -7, 5), ("powr", 7, 4), ("e1", 6, -3), ("ezfpv", 11, -8)]
actors = "".join(f"\tMine{i}: {kind}\n\t\tOwner: Multi0\n\t\tLocation: {x + dx},{y + dy}\n" for i, (kind, dx, dy) in enumerate(mine))
actors += "".join(f"\tFoe{i}: {kind}\n\t\tOwner: Red\n\t\tLocation: {x + dx},{y + dy}\n" for i, (kind, dx, dy) in enumerate(theirs))
red = "\tPlayerReference@Red:\n\t\tName: Red\n\t\tNonCombatant: True\n\t\tFaction: england\n\t\tEnemies: Multi0\n"
text = text.replace("Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps",
                    "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps, Red")
text = text.replace("Actors:\n", red + "\nActors:\n" + actors)
(out / "map.yaml").write_text(text)
(out / "rules.yaml").write_text(
    (out / "rules.yaml").read_text() +
    f"\tTestHarness:\n\t\tCameraCells: {x},{y}\n\t\tScreenshotTicks: 30\n")
print(out)
