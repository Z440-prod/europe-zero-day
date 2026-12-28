#!/usr/bin/env python3
"""Garrison houses, played by a script: capture, five soldiers in, they shoot, damage throws them out, neutral again.

Usage: [EZD_ENGINE=dir] garrison-test.py SCRATCH_DIR [MAP]
Runs the package in the stock Red Alert mod, offscreen, with its own support directory. Build the package first.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/mapedition"))
import audit  # noqa: E402
import engine  # noqa: E402

scratch, name = Path(sys.argv[1]).resolve(), (sys.argv[2:] or ["europe"])[0]
support = scratch / f"garrison-{name}-{engine.VERSION}"
maps = support / "maps/ra" / engine.VERSION
maps.mkdir(parents=True, exist_ok=True)
if not (support / "Content").exists():
    (support / "Content").symlink_to(Path.home() / ".config/openra/Content")
for old in (support / "Logs").glob("*.log"):
    old.unlink()

source = zipfile.ZipFile(audit.package_path(name))
files = {n: source.read(n) for n in source.namelist()}
text = files["map.yaml"].decode()
starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\d+),(\d+)", text)
x, y = map(int, starts[-1])
dummy = "\tPlayerReference@Dummy:\n\t\tName: Dummy\n\t\tFaction: england\n\t\tEnemies: Multi0, Creeps\n"
assert "Enemies: Creeps\n" in text
text = text.replace("Enemies: Creeps\n", "Enemies: Creeps, Dummy\n", 1)
text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
text = text.replace("Actors:\n", f"{dummy}\nActors:\n\tDummyBase: tent\n\t\tOwner: Dummy\n\t\tLocation: {x - 4},{y - 4}\n", 1)
text = re.sub(r"(?m)^(Rules: .*)$", r"\1, zz-garrison.yaml", text)
files["map.yaml"] = text.encode()
files["zz-garrison.yaml"] = (b"World:\n\tLuaScript:\n\t\tScripts: ezd-data.lua, ezd.lua, zz-garrison.lua\n"
                             b"\tMapOptions:\n\t\tGameSpeed: fastest\n")
files["zz-garrison.lua"] = (ROOT / "tools/garrison-test.lua").read_bytes()
with zipfile.ZipFile(maps / "zz-garrison.oramap", "w") as archive:
    for filename, data in files.items():
        archive.writestr(filename, data)

env = engine.environment()
uid = engine.map_hash("ra", maps / "zz-garrison.oramap", env)
program, cwd = engine.program("")
game = subprocess.Popen(
    [*program, "Game.Mod=ra", f"Engine.SupportDir={support}", f"Launch.Map={uid}", "Sound.Mute=True",
     "Game.ViewportEdgeScroll=False", "Game.FetchNews=False", "Debug.CheckVersion=False",
     "Debug.SendSystemInformation=False"], cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
log, end = support / "Logs/lua.log", time.time() + 400
try:
    while time.time() < end and game.poll() is None and not (log.exists() and "PROBE DONE" in log.read_text()):
        time.sleep(1)
    early = game.poll()
finally:
    if game.poll() is None:
        game.terminate()
        game.wait(20)
report = log.read_text() if log.exists() else ""
print(engine.VERSION, name)
print(report)
crashes = list((support / "Logs").glob("exception*.log"))
for crash in crashes:
    print(crash.read_text()[:3000])
if early is not None:
    print(f"game ended by itself with status {early}:", game.stderr.read().decode()[-2000:])
sys.exit(bool(crashes) or early is not None or "FAIL" in report or "PROBE DONE" not in report)
