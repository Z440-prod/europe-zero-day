#!/usr/bin/env python3
"""Test map with the same units in eight player colours side by side. Usage: colour_scene.py; tools/run-test.sh zz-test-colours

The screenshots (soldiers and vehicles; aircraft, ships and buildings) land in the Screenshots folder of the support
directory. Delete mods/ezd/maps/zz-test-colours afterwards.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from arena import combat_map  # noqa: E402

COLOURS = ["E02020", "2A6BE0", "28B428", "F0D020", "F08020", "9040D0", "20C8C8", "F070B0"]
# (actor, cells to the next row)
SCENES = [
    [("e1", 2), ("e3", 2), ("e6", 2), ("medi", 2), ("ezsniper", 2), ("ezoperator", 3), ("ezmbt", 3), ("ezleopard", 3),
     ("ezcv90", 3), ("apc", 3), ("ftrk", 3), ("ezcaesar", 3), ("harv", 3)],
    [("heli", 3), ("ezrafale", 3), ("eztb2", 3), ("ezfpv", 3), ("ca", 5), ("dd", 4), ("ezfinance", 3),
     ("ezcydc", 3), ("ezlaser", 2)],
]
SHIPS = ("ca", "dd")
LEFT, STEP, TOP = 40, 6, (20, 70)

out = ROOT / "mods/ezd/maps/zz-test-colours"
shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Player colours")
terrain = bytearray((out / "map.bin").read_bytes())
players = "".join(f"\tPlayerReference@P{i}:\n\t\tName: P{i}\n\t\tNonCombatant: True\n\t\tFaction: england\n"
                  f"\t\tColor: {colour}\n" for i, colour in enumerate(COLOURS))
# Power, out of sight, or the buildings go dark.
placed = "".join(f"\tpower{i}{k}: apwr\n\t\tOwner: P{i}\n\t\tLocation: {100 + 4 * k},{12 + 5 * i}\n"
                 for i in range(len(COLOURS)) for k in range(3))
cameras = []
for top, rows in zip(TOP, SCENES):
    y = top
    for actor, gap in rows:
        for i in range(len(COLOURS)):
            x = LEFT + i * STEP
            placed += f"\t{actor}{i}: {actor}\n\t\tOwner: P{i}\n\t\tLocation: {x},{y}\n"
            if actor not in ("ezfinance", "ezcydc", "ezlaser"):
                placed += f"\t\tFacing: {128 + 96 * i}\n"
        if actor in SHIPS:
            for cx in range(LEFT - 5, LEFT + STEP * len(COLOURS)):
                for cy in range(y - 2, y + 3):
                    at = 17 + 3 * (cx * 128 + cy)
                    terrain[at:at + 3] = bytes((1, 0, 0))
        y += gap
    # East of the middle, to keep the last column out from under the sidebar.
    cameras.append(f"{LEFT + STEP * 7 // 2 + 5},{(top + y) // 2 - 1}")
(out / "map.bin").write_bytes(terrain)
(out / "map.yaml").write_text(text.replace("Actors:\n", players + "Actors:\n" + placed))
(out / "rules.yaml").write_text(
    f"World:\n\tTestHarness:\n\t\tRevealAll: true\n\t\tScreenshotTicks: 40, 80\n\t\tCameraCells: {', '.join(cameras)}\n"
    "\t\tExitTick: 100\n")
print(out)
