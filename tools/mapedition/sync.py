#!/usr/bin/env python3
"""Two clients and a dedicated server play a package on stock Red Alert rules and must stay in step.

Usage: [EZD_ENGINE=dir] sync.py SCRATCH_DIR [MAP] [game ticks]

The clients are offscreen. The only thing not stock is the load screen of a throwaway copy of the ra mod,
which joins the server and reports ready (from the built OpenRA.Mods.Ezd.dll, or compiled from synclobby.cs for a packaged engine; no other code of
it is used).
Two computer players run on the first client and send their orders over the network; a probe script arms
everyone with carriers, drones, cyber attacks and strikes, with fast charge and cash per kill on. The engine compares
world hashes every frame and the probe's own state lines must be identical on both clients.
"""
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import audit
import engine

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
ENGINE = engine.ENGINE
ERROR = re.compile(r"out[ -]of[ -]sync|\bdesync|unhandled exception|fatal lua", re.I)

PROBE = """
local gameLoaded, gameTick = WorldLoaded, Tick
local humans = { "Multi0", "Multi1" }
local all = { "Multi0", "Multi1", "Bot1", "Bot2" }
local starts

local function make(kind, owner, at, dx, dy)
	return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(at.X + dx, at.Y + dy) })
end

local function arm()
	for i, name in ipairs(all) do
		local p = Player.GetPlayer(name)
		local at = starts[name]
		p.Cash = 50000
		for j = 0, 5 do make("apwr", p, at, -14 + j * 4, 9) end
		make("dome", p, at, -9, -4)
		make("ezcycmd", p, at, -9, 2)
		make("ezhub", p, at, 7, 2)
		make("atek", p, at, -13, -4)
	end
end

-- The two humans' carriers fight each other, and their cyber markers go off as if they had clicked.
local function fight()
	for i, name in ipairs(humans) do
		local p, foe = Player.GetPlayer(name), Player.GetPlayer(humans[3 - i])
		local at = starts[humans[3 - i]]
		local target = make("powr", foe, at, 8, -8)
		local shooter = make("ezswarm", p, at, 1, -8)
		local drone = make("ezstrike", foe, at, 6, -5)
		make("ezcy.ghost.gridattack", p, at, -9, -4)
		make("ezcy.ghost.ransomware", p, at, -14, 9)
		make("ezcy.ghost.takeover", p, at, 6, -5)
		Trigger.AfterDelay(5, function()
			if not shooter.IsDead and not target.IsDead then shooter.Attack(target, true, true) end
		end)
	end
end

local function hash()
	local line = {}
	for _, name in ipairs(all) do
		local p, s = Player.GetPlayer(name), ZeroDay.State[name]
		local units, sum, health, drones = p.GetActors(), 0, 0, 0
		for _, a in ipairs(units) do
			if a.HasProperty("Location") then sum = sum + a.Location.X * 1000 + a.Location.Y end
			if a.HasProperty("Health") then health = health + a.Health end
			if a.Type == "ezmicro" then drones = drones + 1 end
		end

		line[#line + 1] = table.concat({ name, s.country, #units, sum, health, drones, p.Cash + p.Resources,
			p.PowerProvided, p.KillsCost, s.bandwidth, s.trace }, ",")
	end

	print("SYNC " .. DateTime.GameTime .. " " .. table.concat(line, " ") .. " r" .. Utils.RandomInteger(0, 1000000))
end

WorldLoaded = function()
	gameLoaded()
	starts = {}
	for _, name in ipairs(all) do
		local p = Player.GetPlayer(name)
		starts[name] = Bases[name] or p.HomeLocation
	end

	Trigger.AfterDelay(50, arm)
	Trigger.AfterDelay(150, fight)
	Trigger.AfterDelay(1100, fight)
	-- Bot2 falls.
	Trigger.AfterDelay(1900, function()
		for _, a in ipairs(Player.GetPlayer("Bot2").GetActors()) do
			if a.HasProperty("Health") then a.Destroy() end
		end
	end)
end

Tick = function()
	gameTick()
	if DateTime.GameTime % 100 == 0 then
		hash()
		if DateTime.GameTime >= LastTick then print("SYNC DONE") end
	end
end
"""


def package(name, work, ticks):
    source = zipfile.ZipFile(ROOT / "dist" / "mapedition" / f"ezd-{name}.oramap")
    files = {n: source.read(n) for n in source.namelist()}
    text = files["map.yaml"].decode()
    starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
    # Two human slots; the bots are map players, run by whichever client is the lobby's admin.
    head, rest = text.split("\nActors:\n", 1)
    head = re.split(r"\tPlayerReference@Multi2:\n", head)[0].rstrip("\n") + "\n"
    head = head.replace("Title: ", "Title: SYNC ").replace("Name: Multi0\n", "Name: Multi0\n\t\tRequired: True\n")
    head = head.replace("Name: Multi1\n", "Name: Multi1\n\t\tRequired: True\n")
    bases, actors = [], ""
    for i, bot in enumerate(("Bot1", "Bot2")):
        other = "Bot2" if bot == "Bot1" else "Bot1"
        head += (f"\tPlayerReference@{bot}:\n\t\tName: {bot}\n\t\tBot: normal\n\t\tFaction: england\n"
                 f"\t\tEnemies: Multi0, Multi1, {other}, Creeps\n")
        actors += f"\t{bot}Mcv: mcv\n\t\tOwner: {bot}\n\t\tLocation: {starts[2 + i]}\n"
        bases.append(f"{bot} = CPos.New({starts[2 + i]})")
    head = head.replace("Enemies: Creeps\n", "Enemies: Creeps, Bot1, Bot2\n")
    text = f"{head}\nActors:\n{actors}{rest}"
    text = re.sub(r"(?m)^(Rules: .*)$", r"\1, zz-sync.yaml", text)
    files["map.yaml"] = text.encode()

    rules = audit.Ruleset(audit.package_rules(name))
    charges = {}
    for _, (actor, trait) in rules.powers().items():
        charges.setdefault(rules.names[actor], []).append(f"\t{trait}:\n\t\tChargeInterval: 100\n")
    probe = ("World:\n\tLuaScript:\n\t\tScripts: ezd-data.lua, ezd.lua, zz-sync.lua\n"
             "\tMapOptions:\n\t\tGameSpeed: fastest\n"
             "Player:\n\tLobbyPrerequisiteCheckbox@GLOBALBOUNTY:\n\t\tEnabled: True\n")
    probe += "".join(f"{actor}:\n{''.join(traits)}" for actor, traits in charges.items() if actor != "World")
    files["zz-sync.yaml"] = probe.encode()
    files["zz-sync.lua"] = (f"LastTick = {ticks}\nBases = {{ {', '.join(bases)} }}\n" + PROBE).encode()

    target = work / "ra" / "maps" / "zz-sync.oramap"
    with zipfile.ZipFile(target, "w") as archive:
        for filename, data in files.items():
            archive.writestr(filename, data)
    return target


def mod_copy(work):
    """The stock ra mod with a load screen that joins and readies by itself."""
    mod = work / "ra"
    (mod / "maps").mkdir(parents=True)
    for path in (ENGINE / "mods" / "ra").iterdir():
        if path.name not in ("mod.yaml", "maps"):
            (mod / path.name).symlink_to(path.resolve(), target_is_directory=path.is_dir())
    manifest = (ENGINE / "mods" / "ra" / "mod.yaml").read_text()
    manifest, screens = re.subn(r"^LoadScreen: .*?(?:\n\t[^\n]*)*$", "LoadScreen: SyncTestLoadScreen", manifest,
                                flags=re.M)
    dll = "OpenRA.Mods.EzdSync.dll" if engine.PACKAGED else "OpenRA.Mods.Ezd.dll"
    manifest, assemblies = re.subn(r"^(Assemblies: .*)$", rf"\1, {dll}", manifest, flags=re.M)
    assert screens == 1 and assemblies == 1, "The ra manifest changed"
    (mod / "mod.yaml").write_text(manifest)
    return mod


def packaged_engine(work):
    """A package's engine copied to hold one more assembly: the load screen, built from synclobby.cs.

    Mod assemblies only load from the folder of the program, and the package stays untouched.
    """
    root = work / "engine"
    root.mkdir()
    for path in ENGINE.iterdir():
        if path.is_dir():
            (root / path.name).symlink_to(path, target_is_directory=True)
        else:
            shutil.copy2(path, root / path.name)
    sdk = max((Path.home() / ".dotnet" / "sdk").iterdir())
    references = []
    for dll in sorted(ENGINE.glob("*.dll")):
        # Native libraries and facades without metadata cannot be referenced.
        if dll.name.startswith(("System.", "OpenRA.Game", "OpenRA.Mods.Common", "netstandard", "mscorlib")) \
                and ".Native" not in dll.name:
            references.append(f"-r:{dll}")
    subprocess.run([Path.home() / ".dotnet" / "dotnet", sdk / "Roslyn" / "bincore" / "csc.dll", "-nologo",
                    "-nostdlib", "-target:library", f"-out:{root / 'OpenRA.Mods.EzdSync.dll'}", *references,
                    HERE / "synclobby.cs"], check=True)
    return root


def main():
    scratch = Path(sys.argv[1]).resolve()
    name = sys.argv[2] if len(sys.argv) > 2 else "central-europe"
    ticks = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    work = scratch / f"sync-{name}"
    shutil.rmtree(work, ignore_errors=True)
    mod = mod_copy(work)
    arena = package(name, work, ticks)

    env = engine.environment()
    root = packaged_engine(work) if engine.PACKAGED else ENGINE
    uid = engine.map_hash("ra", arena, env)
    env.update(EZD_SYNC_MAP=uid, EZD_SYNC_PASSWORD=secrets.token_hex(16))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    procs = {}

    def launch(who, dll, *args):
        profile = work / who
        profile.mkdir()
        (profile / "Content").symlink_to((Path.home() / ".config/openra/Content").resolve(), target_is_directory=True)
        with (profile / "console.txt").open("w") as log:
            program, cwd = engine.program(dll, root)
            procs[who] = subprocess.Popen(
                [*program, f"Game.Mod={mod}", f"Engine.SupportDir={profile}", "Debug.CheckVersion=False",
                 "Debug.SendSystemInformation=False", "Server.DiscoverNatDevices=False", *args],
                cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)

    def logs(who):
        return [p for p in (work / who).rglob("*") if p.is_file() and p.suffix in (".log", ".txt")
                and "Content" not in p.parts]

    def lua(who):
        path = work / who / "Logs" / "lua.log"
        return path.read_text(errors="replace") if path.exists() else ""

    def problems():
        found = []
        for who, proc in procs.items():
            if proc.poll() is not None:
                found.append(f"{who} exited with status {proc.returncode}")
            for path in logs(who):
                match = ERROR.search(path.read_text(errors="replace"))
                if match or path.name.startswith(("syncreport", "exception")):
                    found.append(f"{who}/{path.name}: {path.read_text(errors='replace')[-1500:]}")
        return found

    clients = ("alpha", "bravo")
    failure = []
    try:
        launch("server", "Server", f"Server.Map={uid}", f"Server.ListenPort={port}",
               "Server.AdvertiseOnline=False", "Server.EnableGeoIP=False", "Server.EnableSingleplayer=False",
               "Server.EnableSyncReports=True", "Server.RecordReplays=False", "Server.FloodLimitJoinCooldown=0",
               f"Server.Password={env['EZD_SYNC_PASSWORD']}")
        server_log = work / "server/Logs/dedicated-server.log"
        deadline = time.monotonic() + 600
        while not (server_log.exists() and f"Initial map: {uid}" in server_log.read_text(errors="replace")):
            assert procs["server"].poll() is None and time.monotonic() < deadline, "The server did not start"
            time.sleep(1)
        for who in clients:
            launch(who, "", f"Launch.Connect=127.0.0.1:{port}", f"Player.Name={who}", "Sound.Mute=True",
                   "Game.ViewportEdgeScroll=False", "Game.FetchNews=False")
            time.sleep(2)
        while not all("SYNC DONE" in lua(who) for who in clients):
            failure = problems()
            if failure or time.monotonic() > deadline:
                break
            time.sleep(2)
        failure = failure or problems()
    finally:
        for proc in procs.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in procs.values():
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

    lines = [[line for line in lua(who).splitlines() if re.match(r"SYNC \d", line) and
              int(line.split()[1]) <= ticks] for who in clients]
    for who in clients:
        if not lines[clients.index(who)]:
            print(who, (work / who / "console.txt").read_text(errors="replace")[-2000:], lua(who)[-2000:])
    for message in failure:
        print(message)
    same = lines[0] == lines[1] and len(lines[0]) == ticks // 100
    if lines[0]:
        print("last state:", lines[0][-1])
    print(f"{'PASS' if same and not failure else 'FAIL'} {name}: {len(lines[0])} and {len(lines[1])} state lines "
          f"up to tick {ticks}, {'identical' if lines[0] == lines[1] else 'DIFFERENT'}")
    sys.exit(0 if same and not failure else 1)


if __name__ == "__main__":
    main()
