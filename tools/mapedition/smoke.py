#!/usr/bin/env python3
"""Play a package in the stock Red Alert mod with computer players and a probe script, unattended.

Usage: [EZD_ENGINE=dir] smoke.py SCRATCH_DIR [MAP] [seconds]

central-europe and world run at the default tech level (superweapons, so the hypersonic strike); europe without
superweapons, so that Strategic Command offers its cruise strike instead. Which support powers were
fired is read back from the replay, which records every order.

Makes a throwaway copy of the package with three bots and tools/mapedition/smoke.lua, starts stock RA
offscreen with its own support directory and prints the probe's report. It opens no window.
"""
import os
import re
import struct
import subprocess
import sys
import time
import zipfile
from collections import deque
from pathlib import Path

import audit
import engine
import terrain

HERE = Path(__file__).parent
ROOT = HERE.parent.parent

scratch = Path(sys.argv[1]).resolve()
name = sys.argv[2] if len(sys.argv) > 2 else "central-europe"
seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 330

source = zipfile.ZipFile(audit.package_path(name))
support = scratch / f"stock-{name}"
maps = support / "maps" / "ra" / engine.VERSION
maps.mkdir(parents=True, exist_ok=True)
content = support / "Content"
if not content.exists():
    content.symlink_to(Path.home() / ".config" / "openra" / "Content")
for old in [*(support / "Logs").glob("*.log"), *(support / "Replays").rglob("*.orarep")]:
    old.unlink()

files = {n: source.read(n) for n in source.namelist()}
text = files["map.yaml"].decode()
starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
bots = ["Bot1", "Bot2"]
players, actors = "", ""
for i, (bot, faction, kind) in enumerate(zip(bots, ("germany", "england"), ("normal", "turtle")), 1):
    enemies = ", ".join([b for b in bots if b != bot] + ["Creeps"])
    players += f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n\t\tBot: {kind}\n\t\tFaction: {faction}\n\t\tEnemies: {enemies}\n"
    actors += f"\t{bot}Mcv: mcv\n\t\tOwner: {bot}\n\t\tLocation: {starts[i]}\n"
# A player nobody commands: the steady victim of the cyber attacks.
players += "\tPlayerReference@Dummy:\n\t\tName: Dummy\n\t\tFaction: england\n\t\tEnemies: Multi0, Creeps\n"
text = text.replace("Enemies: Creeps\n", "Enemies: Creeps, Dummy\n", 1) if "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tLockFaction: True\n\t\tEnemies: Creeps\n" in text else sys.exit("Multi0 changed")
# A player with nothing is out at once, and eliminated players count as everyone's friend.
vx, vy = map(int, starts[3].split(","))
actors += f"\tDummyBase: tent\n\t\tOwner: Dummy\n\t\tLocation: {vx - 4},{vy - 4}\n"
text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
text = text.replace("Title: ", "Title: TEST ").replace("Actors:\n", players + "\nActors:\n" + actors)
text = text.replace("\nRules: ", "\nRules: zz-smoke.yaml, ", 1)
# Last, so it wins over the package's own script list.
text = re.sub(r"(?m)^(Rules: )zz-smoke\.yaml, (.*)$", r"\1\2, zz-smoke.yaml", text)
# Placed with the map, so the probe's player has a vehicle queue from the start.
sx, sy = map(int, starts[0].split(","))
text = text.replace("Actors:\n", f"Actors:\n\tProbeWeap: weap\n\t\tOwner: Multi0\n\t\tLocation: {sx - 2},{sy - 7}\n", 1)
files["map.yaml"] = text.encode()
units = sorted({m.lower() for n, d in files.items() if n.endswith(".yaml") and n != "map.yaml"
                for m in re.findall(r"(?m)^(EZ\w+|ez[\w.]+):", d.decode())
                if not m.lower().startswith("ezcy.ghost.")
                # Would go off among the others.
                and m.lower() != "ezhbombmark"
                # Bought choices: placing one would take the choice.
                and not m.lower().startswith(("ezcy", "ezrefining", "ezcomposite", "ezoptics"))})


def open_water(w=14, h=8):
    """A free rectangle of water, the one nearest the player's start."""
    _, width, height, tiles = struct.unpack_from("<BHHI", files["map.bin"])
    wet = {(i // height, i % height) for i in range(width * height)
           if struct.unpack_from("<H", files["map.bin"], tiles + 3 * i)[0] in (1, 2)}
    used = {(int(x), int(y)) for x, y in re.findall(r"Location: (\d+),(\d+)", text)}
    spots = [(x, y) for x, y in wet if 6 < x < width - w - 6 and 6 < y < height - h - 6
             and all((x + i, y + j) in wet and (x + i, y + j) not in used for i in range(w) for j in range(h))]
    return min(spots, key=lambda p: (p[0] - sx) ** 2 + (p[1] - sy) ** 2)


def sea_crossing():
    """(water cell off the first start's land, water cell off another start's, land cell there, cells to sail) of a
    short way across, or nothing where all starts share one land."""
    _, width, height, tiles = struct.unpack_from("<BHHI", files["map.bin"])
    table = terrain.templates()
    ground = {}
    for i in range(width * height):
        tid, index = struct.unpack_from("<HB", files["map.bin"], tiles + 3 * i)
        ground[i // height, i % height] = "Clear" if tid == terrain.CLEAR else table[tid][2][index]
    used = {(int(x), int(y)) for x, y in re.findall(r"(?<!mpspawn\n\t\tOwner: Neutral\n\t\t)Location: (\d+),(\d+)", text)}
    spots = [tuple(map(int, s.split(","))) for s in starts]
    lands = []
    for spot in spots:
        lands.append(next((land for land in lands if spot in land), None)
                     or terrain.flood(spot, lambda p: p == spot or p not in used and ground.get(p) in terrain.PASSABLE))
    if all(land is lands[0] for land in lands):
        return None

    def around(p, r=1):
        return [(p[0] + i, p[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1)]

    def roomy(p, land):
        return sum(q in land for q in around(p, 2)) >= 18

    others = set().union(*(land for land in lands if land is not lands[0]))
    coast = sorted({q for p in lands[0] if ground[p] == "Beach" for q in around(p) if ground.get(q) == "Water"})
    steps, queue = {p: (p, 0) for p in coast}, deque(coast)
    while queue:
        p = queue.popleft()
        origin, length = steps[p]
        # A beach with space behind it for the load.
        shore = next((q for q in around(p) if q in others and ground[q] == "Beach" and roomy(q, others)), None)
        if shore:
            return origin, p, shore, length
        for q in around(p):
            if q not in steps and ground.get(q) == "Water":
                steps[q] = origin, length + 1
                queue.append(q)
    sys.exit("FAIL no sea way from the first start's land to another start's")


water = open_water()
crossing = sea_crossing()
# Every power of the edition, charging in seconds.
rules = audit.Ruleset(audit.package_rules(name))
powers = rules.powers()
tech = "nosuperweapons" if name == "europe" else "unrestricted"
expected = sorted(set(powers) - {"EzhvHypersonicStrike" if tech == "nosuperweapons" else "EzhvCruiseStrike"})
charges = {}
for _, (actor, trait) in powers.items():
    fields = "\t\tChargeInterval: 200\n"
    # Bot1 gets every country at once, which powers that refuse other countries would not accept. audit.py checks those.
    wanted = audit.items(rules.resolve(actor).get(trait).get("Prerequisites"))
    if any(p.startswith("~!bonus.") for p in wanted):
        fields += f"\t\tPrerequisites: {', '.join(p for p in wanted if not p.startswith('~!bonus.'))}\n"
    charges.setdefault(rules.names[actor], []).append(f"\t{trait}:\n{fields}")
SCRIPTS = "ezd-data.lua, ezd.lua, zz-smoke.lua"
smoke_rules = (f"World:\n\tLuaScript:\n\t\tScripts: {SCRIPTS}\n\tMapOptions:\n"
               f"\t\tGameSpeed: fastest\n\t\tTechLevel: {tech}\n")
# Source caps let the probe see whether the Centre still has a script grant after capture.
for tag in ("EZ-TRACED", "EZ-LOWBW-GRIDATTACK"):
    charges[rules.names["ezcycmd"]].append(f"\tExternalCondition@{tag}:\n\t\tSourceCap: 1\n")
# Bot1's strikes, charged in seconds, hit Bot2's base from tick 3000 on and used to wipe it out before it could build
# a dome. Bot2 is the one turtle: its buildings and harvesters take no damage, so the probe sees what it builds.
smoke_rules += "".join(f"{actor}:\n\tGrantConditionOnBotOwner@SMOKE:\n\t\tCondition: smoke-safe\n\t\tBots: turtle\n"
                       "\tDamageMultiplier@SMOKE:\n\t\tRequiresCondition: smoke-safe\n\t\tModifier: 0\n"
                       for actor in ("^Building", "HARV"))
smoke_rules += "".join(f"{actor}:\n{''.join(traits)}" for actor, traits in charges.items() if actor != "World")
# Stands in for the lobby option, which a script cannot switch.
smoke_rules += """Player:
	ExternalCondition@SMOKEBOUNTY:
		Condition: smoke-bounty
	ProvidesPrerequisite@SMOKEBOUNTY:
		RequiresCondition: smoke-bounty
		Prerequisite: global-bounty
"""
files["zz-smoke.yaml"] = smoke_rules.encode()
# Power-strike aircraft crash without the target their support power gives them.
planes = {"ezhvbomber", "ezhvcruise", "ezflyby"} | {
    t.get("UnitType").value.lower() for _, actor in rules.playable() for t in actor.children
    if t.key.split("@")[0] == "AirstrikePower" and t.get("UnitType")}
costs = {n: a.get("Valued").get("Cost").value for n, a in rules.playable() if n in ("ezmbt", "ezswarm", "tent")}
header = (f"StartX, StartY = {starts[0]}\nBotX, BotY = {starts[1]}\nWaterX, WaterY = {water[0]}, {water[1]}\n"
          f"EnemyStarts = {{ {', '.join('{ ' + p + ' }' for p in starts[2:4])} }}\n"
          f"VictimX, VictimY = {starts[3]}\n"
          f"Strikes = {{ {', '.join(f'{p} = true' for p in sorted(planes) if p.isalnum())} }}\n"
          f"Costs = {{ {', '.join(f'{n} = {c}' for n, c in costs.items())} }}\n"
          f"Units = {{ {', '.join(repr(u) for u in units)} }}\n")
if crossing:
    (off, near, shore, length), flight = crossing, max(abs(int(a) - b) for a, b in zip(starts[0].split(","), crossing[2]))
    # Cells times ticks per cell at their slowest, plus loading and turning.
    header += (f"Crossing = {{ {', '.join(str(v) for p in (off, near, shore) for v in p)} }}\n"
               f"SeaTicks, AirTicks = {length * 14 + 800}, {flight * 20 + 1500}\nFlies = {str('ezchinook' in rules.buildable()).lower()}\n")
files["zz-smoke.lua"] = header.encode() + Path(os.environ.get("SMOKE_PROBE", HERE / "smoke.lua")).read_bytes()

test = maps / "zz-smoke.oramap"
with zipfile.ZipFile(test, "w") as archive:
    for filename, data in files.items():
        archive.writestr(filename, data)

env = engine.environment()
uid = engine.map_hash("ra", test, env)
program, cwd = engine.program("")
command = [*program, "Game.Mod=ra", f"Engine.SupportDir={support}", f"Launch.Map={uid}", "Sound.Mute=True",
           "Game.ViewportEdgeScroll=False", "Game.FetchNews=False", "Debug.CheckVersion=False",
           "Debug.SendSystemInformation=False"]
game = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


start = time.time()
try:
    while time.time() - start < seconds and game.poll() is None:
        time.sleep(1)
        log = support / "Logs" / "lua.log"
        if log.exists() and "PROBE DONE" in log.read_text():
            break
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
