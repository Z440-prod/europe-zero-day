#!/usr/bin/env python3
"""Play computer players against each other, offscreen, and print how well they did.

Usage: bot-match.py SCRATCH_DIR [--map europe] [--ticks 15000] [--bots rush,normal,...] [--spawns 1,2,...]
                    [--edition mod|map] [--timeout seconds] [--bench] [--engine DIR]

Bots are dealt over the spawns in turn; spawn 0 is an idle local player. --edition map plays
dist/mapedition/ezd-MAP.oramap in the stock Red Alert mod (run tools/mapedition/build.py first).
Columns: tick of the first hit on an enemy building, 30-second windows with such hits, units produced,
mean cash after tick 1500, percent of time above 5000, most construction yards at once, captures.
The match ends early when one computer player is left. --bench (map edition) also prints tick times in
4000-tick windows with the machine load. --engine is a private engine copy, for example one whose
mods/ra/mod.yaml has "Timestep: 1" for the default speed: a launched map always plays at that speed.
--armies N measures a match of people instead: no computer players, but every spot has a full base and N units,
sent in groups of 20 at another base every 10 seconds and replaced when they die.
"""
import argparse
import os
import re
import shutil
import signal
import subprocess
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("scratch")
parser.add_argument("--map", default="europe", choices=("europe", "central-europe", "world"))
parser.add_argument("--ticks", type=int, default=15000)
parser.add_argument("--bots", default="rush,normal,turtle,naval")
parser.add_argument("--spawns", default="")
parser.add_argument("--lands", default="", help="countries for the spawns in order, spawn 0 included (mod edition)")
parser.add_argument("--rotate", type=int, default=0, help="map edition: the country of start n moves to start n - ROTATE")
parser.add_argument("--edition", default="mod", choices=("mod", "map"))
parser.add_argument("--timeout", type=int, default=1800)
parser.add_argument("--armies", type=int, default=0)
parser.add_argument("--bench", action="store_true")
parser.add_argument("--engine", type=Path, default=ROOT / "engine")
parser.add_argument("--size", default="640,480", help="window size, e.g. 2560,1440 to measure what a player sees")
parser.add_argument("--tour", action="store_true", help="explored map without fog and a camera that scrolls from base to base")
parser.add_argument("--window", action="store_true", help="draw in a real window on this desktop instead of offscreen")
parser.add_argument("--verbose", action="store_true", help="also print buildings and units of every bot")
args = parser.parse_args()

scratch = Path(args.scratch).resolve()
support = scratch / f"support-{args.edition}"
support.mkdir(parents=True, exist_ok=True)
if not (support / "Content").exists():
    (support / "Content").symlink_to(Path.home() / ".config/openra/Content")
for old in (support / "Logs").glob("*.*"):
    old.unlink()

if args.edition == "mod":
    folder = ROOT / "mods/ezd/maps" / args.map
    files = {p.name: p.read_bytes() for p in folder.iterdir()}
else:
    with zipfile.ZipFile(ROOT / "dist/mapedition" / f"ezd-{args.map}.oramap") as package:
        files = {n: package.read(n) for n in package.namelist()}

text = files["map.yaml"].decode()
starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
if args.edition == "mod":
    lands = re.search(r"Homelands: (.+)", files["rules.yaml"].decode())[1].split(", ")
else:
    lands = [("england", "germany", "russia", "ukraine")[i % 4] for i in range(len(starts))]
if args.lands:
    lands = args.lands.split(",")
# The package's script picks the country by start position (EZD.Homes), whatever the player's Faction says.
if args.edition == "map":
    data = files["ezd-data.lua"].decode()
    table = re.search(r'\["Homes"\] = \{(.*?)\}', data)[1]
    homes = dict(re.findall(r'\["(\d+,\d+)"\] = "(\w+)"', table))
    lands = [homes[starts[(i + args.rotate) % len(starts)]] for i in range(len(starts))]
    homes = ", ".join(f'["{start}"] = "{land}"' for start, land in zip(starts, lands))
    files["ezd-data.lua"] = data.replace(table, f" {homes} ").encode()
kinds = args.bots.split(",")
spawns = [int(s) for s in args.spawns.split(",")] if args.spawns else list(range(1, len(starts)))
bots = {f"Bot{s}": (s, kinds[i % len(kinds)]) for i, s in enumerate(spawns)}


def beside(start):
    """Spawn 0 is the idle local player's: a computer player there deploys next to it."""
    x, y = map(int, start.split(","))
    return f"{x + 5},{y}"


players = actors = ""
for bot, (spawn, kind) in bots.items():
    enemies = ", ".join([b for b in bots if b != bot] + ["Creeps", "Multi0"])
    players += f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n{'' if args.armies else f'\t\tBot: {kind}' + chr(10)}\t\tFaction: {lands[spawn]}\n\t\tHomeLocation: {starts[spawn]}\n\t\tEnemies: {enemies}\n"
    actors += f"\t{bot}Mcv: mcv\n\t\tOwner: {bot}\n\t\tLocation: {beside(starts[spawn]) if spawn == 0 else starts[spawn]}\n"
text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
# Slots are free, or locked to the country of their start. A package's lobby knows only stock factions.
human = "Random" if args.edition == "map" else lands[0]
text = re.sub(r"Faction: \w+\n(?:\t\tLockFaction: True\n)?\t\tEnemies: Creeps\n",
              f"Faction: {human}\n\t\tLockFaction: True\n\t\tEnemies: Creeps, {', '.join(bots)}\n", text, count=1)
text = text.replace("Title: ", "Title: TEST ").replace("Actors:\n", players + "\nActors:\n" + actors, 1)
if not re.search(r"(?m)^Rules: ", text):
    text += "\nRules: rules.yaml\n"
text = re.sub(r"(?m)^(Rules: .*)$", r"\1, zz-match.yaml", text)
files["map.yaml"] = text.encode()
# The map edition's own script must keep running beside the measuring one.
own = "ezd-data.lua, ezd.lua, " if args.edition == "map" else ""
rules = f"World:\n\tLuaScript:\n\t\tScripts: {own}zz-match.lua\n"
# The map options belong to World, so they come before any Player block.
if args.edition == "map":
    rules += "\tMapOptions:\n\t\tGameSpeed: fastest\n"
if args.tour:
    rules += "Player:\n\tShroud:\n\t\tFogCheckboxEnabled: False\n\t\tExploredMapCheckboxEnabled: True\n"
if args.edition == "mod":
    rules += "Player:\n\tBotReport:\n\t\tReportInterval: 1000\n\t\tTimestep: 1\n"
# Lua's production trigger fails on an actor without Buildable, and these two arrive by support power.
rules += "".join(f"{unit}:\n\tBuildable:\n\t\tQueue: Vehicle\n\t\tPrerequisites: ~disabled\n" for unit in ("EZMOBILISE", "EZLANDING"))
files["zz-match.yaml"] = rules.encode()
header = "Tour = %s\n" % str(args.tour).lower()
header += "Bots = { %s }\nLastTick = %d\nBench = %s\nArmies = %d\nStarts = { %s }\n" % (", ".join(f'"{b}"' for b in bots), args.ticks, str(args.bench).lower(),
    args.armies, ", ".join("{ %s }" % starts[s] for s, _ in bots.values()))
files["zz-match.lua"] = header.encode() + (ROOT / "tools/bot-match.lua").read_bytes()

env = dict(os.environ, SDL_VIDEODRIVER="offscreen", ALSOFT_DRIVERS="null", DOTNET_CLI_TELEMETRY_OPTOUT="1",
           PATH=f"{Path.home()}/.dotnet:{os.environ['PATH']}")
env.setdefault("DOTNET_ROOT", str(Path.home() / ".dotnet"))
if args.window:
    del env["SDL_VIDEODRIVER"]
if args.edition == "mod":
    target = ROOT / "mods/ezd/maps" / f"zz-test-bots-{args.map}"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir()
    for name, data in files.items():
        (target / name).write_bytes(data)
    utility = [ROOT / "utility.sh", "--map-hash", target]
    game, extra = [ROOT / "launch-game.sh"], []
else:
    target = support / "maps/ra/release-20250330/zz-bots.oramap"
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w") as package:
        for name, data in files.items():
            package.writestr(name, data)
    utility = [args.engine.resolve() / "utility.sh", "ra", "--map-hash", target]
    game, extra = ["dotnet", "bin/OpenRA.dll", "Game.Mod=ra", "Engine.EngineDir=.."], []

lines = []
try:
    uid = subprocess.run(utility, env=env, capture_output=True, text=True, check=True).stdout.split()[-1]
    command = [*game, f"Launch.Map={uid}", f"Engine.SupportDir={support}", "Graphics.Mode=Windowed",
               f"Graphics.WindowedSize={args.size}",
               "Graphics.VSync=False", "Graphics.CapFramerate=False", "Graphics.ViewportDistance=Native", "Sound.Mute=True", "Game.FetchNews=False", "Debug.CheckVersion=False",
               "Debug.SendSystemInformation=False", *extra, *(["Launch.Benchmark=b-"] if args.bench else [])]
    loads = []
    begin = time.time()
    process = subprocess.Popen(command, cwd=ROOT if args.edition == "mod" else args.engine, env=env, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    signal.signal(signal.SIGALRM, lambda *_: os.killpg(process.pid, signal.SIGTERM))
    signal.alarm(args.timeout)
    for line in process.stdout:
        if "MATCH END" in line:
            if not args.bench:
                break
            process.wait(60)  # the script's last error ends the match, and the engine writes the samples
            break
        lines.append(line.rstrip())
        if "MATCH Bot" in line:
            loads.append(os.getloadavg()[0])
        if "Fatal Lua Error" in line:
            lines += [process.stdout.readline().rstrip() for _ in range(12)]
            break
    signal.alarm(0)
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
    process.wait(30)
finally:
    if args.edition == "mod":
        shutil.rmtree(target, ignore_errors=True)
    else:
        target.unlink(missing_ok=True)

(scratch / "last-match.log").write_text("\n".join(lines))
reports = [dict([("bot", p[0]), ("land", p[1])] + [f.split("=", 1) for f in p[2:]])
           for p in (line[line.index("MATCH ") + 6:].split("|") for line in lines if "MATCH Bot" in line)]
if not reports:
    raise SystemExit("\n".join(lines[-40:]) + "\nNo report: the match did not run")
print(f"{args.edition} {args.map} {reports[-1]['tick']} ticks in {time.time() - begin:.0f} s")
columns = ("attack", "raided", "waves", "produced", "idle", "rich", "yards", "captured", "kills", "losses", "razed", "out")
print(f"{'bot':6}{'plan':8}{'land':9}" + "".join(f"{c:>9}" for c in columns))
if args.edition == "map":  # stock RA knows none of the mod's countries, so player.Faction says nothing
    for r in reports:
        r["land"] = lands[bots[r["bot"]][0]]
final = {r["bot"]: r for r in reports}
for bot, r in final.items():
    print(f"{bot:6}{bots[bot][1]:8}{r['land']:9}" + "".join(f"{r[c]:>9}" for c in columns))
print("kills over time (every 5000 ticks):")
for bot in final:
    print(f"  {bot}: " + " ".join(r["kills"] for r in reports if r["bot"] == bot))
print("ships (type@cell) at the end:")
for bot, r in final.items():
    if r.get("ships"):
        print(f"  {bot} {r['land']}: {r['ships']}")
if args.verbose:
    for bot, r in final.items():
        print(f"{bot} {bots[bot][1]} has {r['has']}\n    built {r['built']}\n    hit {r['hits']}")
if args.bench:
    print(f"machine load {min(loads):.1f} to {max(loads):.1f}; times in ms, mean / 99th percentile / max, ticks over 30 ms")
    # What people pay: the tick without the computer players' thinking. tick_time is written one row late.
    logs = support / "Logs"
    thinking = logs / "b-bot_tick.csv"
    bot = {int(a): float(b) for a, b in (r.split(",") for r in thinking.read_text().splitlines() if r[:1].isdigit())} if thinking.exists() else {}
    rows = [r.split(",") for r in (logs / "b-tick_time.csv").read_text().splitlines() if r[:1].isdigit()]
    (logs / "b-tick_no_bots.csv").write_text("".join(f"{a},{float(b) - bot.get(int(a) - 1, 0)}\n" for a, b in rows))
    print(f"window {args.size}, {'real window' if args.window else 'offscreen'}; batches is a count, not ms")
    for metric in ("tick_time", "tick_no_bots", "tick_actors", "bot_tick", "tick_lua", "render", "render_prepare",
                   "render_world", "render_widgets", "render_flip", "batches"):
        for path in (support / "Logs").glob(f"b-{metric}.csv"):
            rows = [line.split(",") for line in path.read_text().splitlines() if line[:1].isdigit()]
            samples = [(int(a), float(b)) for a, b in rows]
            windows = [(a, a + 4000) for a in range(0, samples[-1][0], 4000)] + [(100, samples[-1][0] + 1)]
            for start, end in windows:
                part = sorted(v for t, v in samples if start <= t < end and t > 10)
                if len(part) > 100:
                    print(f"  {metric:12}{start:6}-{end:<6} {sum(part) / len(part):6.2f} / {part[int(len(part) * .99)]:6.2f} / "
                          f"{part[-1]:6.0f}  {sum(v > 30 for v in part)}")
fatal = [i for i, line in enumerate(lines) if "Fatal Lua Error" in line]
if fatal:
    print("\n".join(lines[fatal[0]:]))
crashes = list((support / "Logs").glob("exception*.log"))
for crash in crashes:
    print(crash.read_text()[:3000])
raise SystemExit(1 if crashes or fatal else 0)
