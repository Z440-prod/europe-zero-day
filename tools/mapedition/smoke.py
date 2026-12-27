#!/usr/bin/env python3
"""Play a package in the stock Red Alert mod with computer players and a probe script, unattended.

Usage: smoke.py SCRATCH_DIR [MAP] [seconds] [screenshot.png ...]

central-europe runs at the default tech level (superweapons, so the hypersonic strike); europe without
superweapons, so that Strategic Command offers its cruise strike instead. Which support powers were
fired is read back from the replay, which records every order.

Makes a throwaway copy of the package with three bots and tools/mapedition/smoke.lua, starts stock RA
with its own support directory, prints the probe's report and saves screenshots. Needs a display.
"""
import os
import re
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import audit
import terrain

HERE = Path(__file__).parent
ROOT = HERE.parent.parent

scratch = Path(sys.argv[1]).resolve()
name = sys.argv[2] if len(sys.argv) > 2 else "central-europe"
seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 330
shots = sys.argv[4:]

support = scratch / f"stock-{name}"
maps = support / "maps" / "ra" / "release-20250330"
maps.mkdir(parents=True, exist_ok=True)
content = support / "Content"
if not content.exists():
    content.symlink_to(Path.home() / ".config" / "openra" / "Content")
for old in [*(support / "Logs").glob("*.log"), *(support / "Replays").rglob("*.orarep")]:
    old.unlink()

source = zipfile.ZipFile(ROOT / "dist" / "mapedition" / f"ezd-{name}.oramap")
files = {n: source.read(n) for n in source.namelist()}
text = files["map.yaml"].decode()
starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
bots = ["Bot1", "Bot2", "Bot3"]
players, actors = "", ""
for i, (bot, faction) in enumerate(zip(bots, ("germany", "england", "russia")), 1):
    enemies = ", ".join([b for b in bots if b != bot] + ["Creeps"])
    players += f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n\t\tBot: normal\n\t\tFaction: {faction}\n\t\tEnemies: {enemies}\n"
    actors += f"\t{bot}Mcv: mcv\n\t\tOwner: {bot}\n\t\tLocation: {starts[i]}\n"
text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
text = text.replace("Title: ", "Title: TEST ").replace("Actors:\n", players + "\nActors:\n" + actors)
text = text.replace("\nRules: ", "\nRules: zz-smoke.yaml, ", 1)
# Last, so it wins over the package's own script list.
text = re.sub(r"(?m)^(Rules: )zz-smoke\.yaml, (.*)$", r"\1\2, zz-smoke.yaml", text)
# Placed with the map, so the probe's player has a vehicle queue from the start.
sx, sy = map(int, starts[0].split(","))
text = text.replace("Actors:\n", f"Actors:\n\tProbeWeap: weap\n\t\tOwner: Multi0\n\t\tLocation: {sx - 2},{sy - 7}\n", 1)
files["map.yaml"] = text.encode()
files["zz-smoke.yaml"] = b"World:\n\tLuaScript:\n\t\tScripts: ezd-intro.lua, zz-smoke.lua\n\tMapOptions:\n\t\tGameSpeed: fastest\n"
files["ezd-intro.lua"] = b""
units = sorted({m.lower() for n, d in files.items() if n.endswith(".yaml") and n != "map.yaml"
                for m in re.findall(r"(?m)^(EZ\w+|ez[\w.]+):", d.decode())})


def open_water(w=14, h=8):
    """A free rectangle of water, the one nearest the player's start."""
    _, width, height, tiles = struct.unpack_from("<BHHI", files["map.bin"])
    wet = {(i // height, i % height) for i in range(width * height)
           if struct.unpack_from("<H", files["map.bin"], tiles + 3 * i)[0] in (1, 2)}
    used = {(int(x), int(y)) for x, y in re.findall(r"Location: (\d+),(\d+)", text)}
    spots = [(x, y) for x, y in wet if 6 < x < width - w - 6 and 6 < y < height - h - 6
             and all((x + i, y + j) in wet and (x + i, y + j) not in used for i in range(w) for j in range(h))]
    return min(spots, key=lambda p: (p[0] - sx) ** 2 + (p[1] - sy) ** 2)


water = open_water()
# Every power of the edition, charging in seconds.
rules = audit.Ruleset(audit.package_rules(name))
powers = rules.powers()
tech = "nosuperweapons" if name == "europe" else "unrestricted"
expected = sorted(set(powers) - {"EzhvHypersonicStrike" if tech == "nosuperweapons" else "EzhvCruiseStrike"})
charges = {}
for _, (actor, trait) in powers.items():
    charges.setdefault(rules.names[actor], []).append(f"\t{trait}:\n\t\tChargeInterval: 200\n")
smoke_rules = ("World:\n\tLuaScript:\n\t\tScripts: ezd-intro.lua, zz-smoke.lua\n\tMapOptions:\n"
               f"\t\tGameSpeed: fastest\n\t\tTechLevel: {tech}\n")
# A second top-level node with the same name merges, as anywhere in MiniYaml.
smoke_rules += "".join(f"{actor}:\n{''.join(traits)}" for actor, traits in charges.items() if actor != "World")
files["zz-smoke.yaml"] = smoke_rules.encode()
files["ezd-intro.lua"] = b""
header = (f"StartX, StartY = {starts[0]}\nBotX, BotY = {starts[1]}\nWaterX, WaterY = {water[0]}, {water[1]}\n"
          f"EnemyStarts = {{ {', '.join('{ ' + p + ' }' for p in starts[2:4])} }}\n"
          f"Units = {{ {', '.join(repr(u) for u in units)} }}\n")
files["zz-smoke.lua"] = header.encode() + (HERE / "smoke.lua").read_bytes()

test = maps / "zz-smoke.oramap"
with zipfile.ZipFile(test, "w") as archive:
    for filename, data in files.items():
        archive.writestr(filename, data)

env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1")
env["PATH"] = f"{Path.home()}/.dotnet:{env['PATH']}"
env.setdefault("DOTNET_ROOT", f"{Path.home()}/.dotnet")
uid = subprocess.run([ROOT / "engine" / "utility.sh", "ra", "--map-hash", test],
                     env=env, capture_output=True, text=True, check=True).stdout.split()[-1]
command = ["dotnet", "bin/OpenRA.dll", "Game.Mod=ra", "Engine.EngineDir=..", f"Engine.SupportDir={support}",
           f"Launch.Map={uid}", "Graphics.Mode=Windowed", "Graphics.WindowedSize=1600,900", "Sound.Mute=True",
           "Game.ViewportEdgeScroll=False", "Game.FetchNews=False", "Debug.CheckVersion=False",
           "Debug.SendSystemInformation=False"]
game = subprocess.Popen(command, cwd=ROOT / "engine", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def window():
    for line in subprocess.run(["wmctrl", "-lpG"], capture_output=True, text=True).stdout.splitlines():
        fields = line.split()
        if fields[2] == str(game.pid):
            return fields[0], [int(v) for v in fields[3:7]]
    return None


start, taken = time.time(), 0
try:
    while time.time() - start < seconds and game.poll() is None:
        time.sleep(1)
        found = window()
        # Right-hand monitor, out of the way of whatever is on the left one.
        if found and found[1][0] < 2500:
            subprocess.run(["wmctrl", "-i", "-r", found[0], "-e", "0,2600,200,-1,-1"])
        if taken < len(shots) and time.time() - start > seconds * (taken + 1) / (len(shots) + 1):
            from PIL import ImageGrab

            # A bare Xephyr has no window manager: grab the whole display then.
            box = (found[1][0], found[1][1], found[1][0] + found[1][2], found[1][1] + found[1][3]) if found else None
            ImageGrab.grab(bbox=box, xdisplay=env.get("DISPLAY")).save(shots[taken])
            taken += 1
    early = game.poll()
finally:
    if game.poll() is None:
        game.terminate()
        game.wait(20)

logs = support / "Logs"
report = (logs / "lua.log").read_text() if (logs / "lua.log").exists() else ""
print(report)
crashes = [p for p in logs.glob("exception*.log")]
for crash in crashes:
    print(crash.read_text()[:3000])
replay = b"".join(p.read_bytes() for p in (support / "Replays").rglob("*.orarep"))
fired = [p for p in expected if p.encode() in replay]
silent = sorted(set(expected) - set(fired))
print(f"powers fired ({len(fired)}/{len(expected)}, tech level {tech}):", ", ".join(fired))
if silent:
    print("FAIL never fired:", ", ".join(silent))
if early is not None:
    print(f"game ended by itself with status {early}:", game.stderr.read().decode()[-2000:])
sys.exit(1 if silent or crashes or early is not None or "FAIL" in report or "PROBE DONE" not in report else 0)
