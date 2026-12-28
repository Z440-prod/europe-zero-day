#!/usr/bin/env python3
"""Cross an ocean by landing craft and Chinook, unattended and offscreen. Exits non-zero on failure.

Usage: ocean-test.py SCRATCH_DIR [mod|package|closed]
  mod     the ezd mod with Ocean Transport on: build, load, cross, unload, deploy, and the counters
  package the same on stock Red Alert with the rules of dist/mapedition/ezd-europe.oramap (run build.py first)
  closed  the ezd mod as on the Europe maps: the Chinook must not be on offer
"""
import os
import shutil
import signal
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

from arena import combat_map, terrain

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 128, 96
scratch = Path(sys.argv[1]).resolve()
edition = sys.argv[2] if len(sys.argv) > 2 else "mod"
if edition not in ("mod", "package", "closed"):
    sys.exit(__doc__)
available = int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) >> 20
if available < 5:
    sys.exit(f"Only {available} GB of memory available, not starting a game")
oceans = edition != "closed"

out = ROOT / "mods/ezd/maps/zz-test-ocean"
shutil.rmtree(out, ignore_errors=True)
text = combat_map(out, "Ocean crossing")
terrain(out, WIDTH, HEIGHT)
data = bytearray((out / "map.bin").read_bytes())
for x in range(30, 90):
    for y in range(HEIGHT):
        offset = 17 + 3 * (x * HEIGHT + y)
        data[offset:offset + 3] = bytes((1, 0, 0))
(out / "map.bin").write_bytes(data)

base = {"yard": ("fact", 6, 4), "tent": ("tent", 10, 4), "weap": ("weap", 13, 4), "proc": ("proc", 17, 4), "dome": ("dome", 21, 4),
        "afld": ("afld", 6, 10), "syrd": ("syrd", 34, 20), **{f"power{i}": ("powr", 5 + 3 * i, 14) for i in range(5)}}
actors = "".join(f"\t{n}: {kind}\n\t\tOwner: Multi0\n\t\tLocation: {x},{y}\n" for n, (kind, x, y) in base.items())
blue = "\tPlayerReference@Blue:\n\t\tName: Blue\n\t\tNonCombatant: True\n\t\tFaction: england\n\t\tEnemies: Multi0\n"
human = "Name: Multi0\n\t\tPlayable: True\n\t\tFaction: Random\n\t\tEnemies: Creeps"
assert human in text
text = (text.replace(human, human + ", Blue").replace("MapSize: 176,128", f"MapSize: {WIDTH},{HEIGHT}")
        .replace("Bounds: 1,1,174,126", f"Bounds: 1,1,{WIDTH - 2},{HEIGHT - 2}")
        .replace("Location: 12,114", "Location: 8,88").replace("Location: 164,114", "Location: 118,88")
        .replace("Actors:\n", blue + "\nActors:\n" + actors))
(out / "map.yaml").write_text(text)
switch = "\tLobbyPrerequisiteCheckbox@OCEANS:\n\t\tEnabled: True\n" if oceans else ""
(out / "rules.yaml").write_text(
    "World:\n\tLuaScript:\n\t\tScripts: ocean.lua\n\tMapOptions:\n\t\tGameSpeed: fastest\n\t-CrateSpawner:\n"
    f"Player:\n\tShroud:\n\t\tExploredMapCheckboxEnabled: True\n\t\tFogCheckboxEnabled: False\n{switch}"
    # Starting units would only be in the way.
    "MCV:\n\tScriptTriggers:\n")
(out / "ocean.lua").write_text(f"Oceans = {str(oceans).lower()}\n" + (ROOT / "tools/ocean-test.lua").read_text())

mod, launch = "ezd", [ROOT / "launch-game.sh"]
if edition == "package":
    # Everything but the terrain, the actors and the country script comes from the package.
    mod, launch = "ra", ["dotnet", "bin/OpenRA.dll", "Game.Mod=ra", "Engine.EngineDir=.."]
    with zipfile.ZipFile(ROOT / "dist/mapedition/ezd-europe.oramap") as archive:
        names = [n for n in archive.namelist() if n not in ("map.yaml", "map.bin", "map.png")]
        listed = archive.read("map.yaml").decode()
        for n in names:
            (out / n).write_bytes(archive.read(n))
    refs = {k: next(l for l in listed.splitlines() if l.startswith(k + ":")) for k in ("Rules", "Sequences", "Weapons", "FluentMessages")}
    text = text.replace("RequiresMod: ezd", "RequiresMod: ra").replace("Rules: rules.yaml", refs["Rules"] + ", rules.yaml")
    (out / "map.yaml").write_text(text + "".join(f"\n{refs[k]}\n" for k in ("Sequences", "Weapons", "FluentMessages")))

support = scratch / f"ocean-{edition}"
shutil.rmtree(support / "Logs", ignore_errors=True)
support.mkdir(parents=True, exist_ok=True)
if not (support / "Content").exists():
    (support / "Content").symlink_to(Path.home() / ".config/openra/Content")
env = dict(os.environ, SDL_VIDEODRIVER="offscreen", ALSOFT_DRIVERS="null", DOTNET_CLI_TELEMETRY_OPTOUT="1",
           PATH=f"{Path.home()}/.dotnet:{os.environ['PATH']}")
env.setdefault("DOTNET_ROOT", str(Path.home() / ".dotnet"))

lines, process = [], None
try:
    if edition == "package":
        folder = support / "maps/ra" / (ROOT / "engine/VERSION").read_text().strip()
        folder.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(folder / out.name, ignore_errors=True)
        out = Path(shutil.move(out, folder))
    utility = [ROOT / "utility.sh"] if mod == "ezd" else [ROOT / "engine/utility.sh", "ra"]
    lint = subprocess.run([*utility, "--check-yaml", out], env=env, capture_output=True, text=True)
    if lint.returncode:
        sys.exit(lint.stdout + lint.stderr)
    uid = subprocess.run([*utility, "--map-hash", out], env=env, capture_output=True, text=True,
                         check=True).stdout.split()[-1]
    process = subprocess.Popen(
        ["nice", "-n", "12", *launch, f"Launch.Map={uid}", f"Engine.SupportDir={support}",
         "Graphics.Mode=Windowed", "Graphics.WindowedSize=640,480", "Sound.Mute=True", "Game.FetchNews=False",
         "Debug.CheckVersion=False", "Debug.SendSystemInformation=False"],
        cwd=ROOT if mod == "ezd" else ROOT / "engine", env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    timer = threading.Timer(1500, lambda: os.killpg(process.pid, signal.SIGTERM))
    timer.start()
    for line in process.stdout:
        lines.append(line.rstrip())
        if "OCEAN" in line:
            print(line[line.index("OCEAN") + 6:].rstrip(), flush=True)
        if "OCEAN DONE" in line or "Fatal Lua Error" in line:
            break
    timer.cancel()
finally:
    if process:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(30)
    shutil.rmtree(out, ignore_errors=True)
crashes = [p.read_text()[:3000] for p in (support / "Logs").glob("exception*.log")]
done = any("OCEAN DONE 0" in line for line in lines)
if crashes or not done:
    print("\n".join([*lines[-25:], *crashes]))
sys.exit(0 if done and not crashes else 1)
