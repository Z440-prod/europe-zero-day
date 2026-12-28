#!/usr/bin/env python3
"""Computer players of every personality fight on a package until time runs out: no script or engine errors.

Usage: [EZD_ENGINE=dir] bots.py SCRATCH_DIR [MAP] [seconds]

Every start spot but the first gets a computer player, offscreen, at the fastest speed. The one human
never does anything. Fails on a crash, an exception log or a script error.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import engine

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
TYPES = ("normal", "rush", "turtle", "naval", "brutal", "recruit")
PROBE = """
local gameTick = Tick

Tick = function()
	gameTick()
	if DateTime.GameTime % 1500 == 0 then
		local line = {}
		for _, name in ipairs(Bots) do
			line[#line + 1] = name .. "=" .. #Player.GetPlayer(name).GetActors()
		end

		print("BOTS " .. DateTime.GameTime .. " " .. table.concat(line, " "))
	end
end
"""


def main():
    scratch = Path(sys.argv[1]).resolve()
    name = sys.argv[2] if len(sys.argv) > 2 else "central-europe"
    seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    support = scratch / f"bots-{engine.VERSION}-{name}"
    maps = support / "maps" / "ra" / engine.VERSION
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
    head, rest = text.split("\nActors:\n", 1)
    head = re.split(r"\tPlayerReference@Multi1:\n", head)[0].rstrip("\n") + "\n"
    bots = [f"Bot{i}" for i in range(1, len(starts))]
    head = head.replace("Title: ", "Title: BOTS ").replace(
        "Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
    head = head.replace("Enemies: Creeps\n", f"Enemies: Creeps, {', '.join(bots)}\n")
    actors = f"\tHumanMcv: mcv\n\t\tOwner: Multi0\n\t\tLocation: {starts[0]}\n"
    for i, bot in enumerate(bots):
        enemies = ", ".join([b for b in bots if b != bot] + ["Multi0", "Creeps"])
        head += (f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n\t\tBot: {TYPES[i % len(TYPES)]}\n"
                 f"\t\tFaction: england\n\t\tEnemies: {enemies}\n")
        actors += f"\t{bot}Mcv: mcv\n\t\tOwner: {bot}\n\t\tLocation: {starts[i + 1]}\n"
    text = f"{head}\nActors:\n{actors}{rest}"
    text = re.sub(r"(?m)^(Rules: .*)$", r"\1, zz-bots.yaml", text)
    files["map.yaml"] = text.encode()
    files["zz-bots.yaml"] = (b"World:\n\tLuaScript:\n\t\tScripts: ezd-data.lua, ezd.lua, zz-bots.lua\n"
                             b"\tMapOptions:\n\t\tGameSpeed: fastest\n")
    quoted = ", ".join(f'"{b}"' for b in bots)
    files["zz-bots.lua"] = f"Bots = {{ {quoted} }}\n{PROBE}".encode()

    test = maps / "zz-bots.oramap"
    with zipfile.ZipFile(test, "w") as archive:
        for filename, data in files.items():
            archive.writestr(filename, data)

    env = engine.environment()
    uid = engine.map_hash("ra", test, env)
    program, cwd = engine.program("")
    command = [*program, "Game.Mod=ra", f"Engine.SupportDir={support}", f"Launch.Map={uid}", "Sound.Mute=True",
               "Game.ViewportEdgeScroll=False", "Game.FetchNews=False", "Debug.CheckVersion=False",
               "Debug.SendSystemInformation=False"]
    with (support / "console.txt").open("w") as console:
        game = subprocess.Popen(command, cwd=cwd, env=env, stdout=console, stderr=subprocess.STDOUT)
        start = time.time()
        try:
            while time.time() - start < seconds and game.poll() is None:
                time.sleep(2)
            early = game.poll()
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(30)

    logs = support / "Logs"
    report = (logs / "lua.log").read_text(errors="replace") if (logs / "lua.log").exists() else ""
    output = (support / "console.txt").read_text(errors="replace")
    crashes = list(logs.glob("exception*.log"))
    bad = re.search(r"fatal lua|lua error|runtime error|unhandled exception|attempt to \w+", report + output, re.I)
    print(report[-6000:])
    for crash in crashes:
        print(crash.read_text(errors="replace")[:4000])
    states = [line for line in report.splitlines() if line.startswith("BOTS ")]
    failed = bool(crashes or bad or early is not None or not states)
    if failed:
        print(output[-3000:])
    print(f"{'FAIL' if failed else 'PASS'} {name} on {engine.VERSION}: {len(bots)} computer players, "
          f"reached tick {states[-1].split()[1] if states else 0} in {seconds} s"
          + (f", game ended by itself with status {early}" if early is not None else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
