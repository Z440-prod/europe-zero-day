#!/usr/bin/env python3
"""Flags and national tech centres in a package, on stock RA rules: what each centre provides, capture, a computer
player that builds its own, and pictures of all ten. Usage: nations.py SCRATCH_DIR [seconds]

Runs offscreen on a copy of the ra mod that also loads OpenRA.Mods.Ezd.dll, for the test harness that takes the
screenshots; they are left in SCRATCH_DIR/nations/support/Screenshots.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import audit
import engine

ENGINE = engine.ENGINE
AT = (300, 250)
STRIKES = dict(england="gunrun", france="missile", germany="missile", italy="gunrun", spain="drop", poland="missile",
               ukraine="drop", russia="gunrun", turkey="gunrun", sweden="drop")
COLOURS = "2F86F2 F57606 ACF218 F861A4 F2BC18 C718F2 34BA93 E01818 79CEF2 F0F0F0".split()
PROBE = """
local loaded = WorldLoaded
local function report(ok, what) print((ok and "ok   " or "FAIL ") .. what) end
local function at(ticks, f) Trigger.AfterDelay(ticks, f) end
local function make(kind, owner, x, y) return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(x, y) }) end
local function has(p, country) return p.HasPrerequisites({ "tek." .. country }) end

WorldLoaded = function()
	loaded()
	local made = {}
	for i, n in ipairs(Nations) do
		local p = Player.GetPlayer("N" .. n.name)
		if not ZeroDay.State[p.InternalName] then p.GrantCondition("ez-country-" .. n.name) end
		local x, y = AtX - 14 + (i - 1) % 5 * 6, AtY - 9 + math.floor((i - 1) / 5) * 10
		make("eznuclear", p, AtX - 40 + i * 5, AtY + 28)
		make("fact", p, x, y)
		report(not p.HasPrerequisites({ "atek" }), n.name .. " starts without a tech centre")
		made[n.name] = make("eztek" .. n.name, p, x, y + 5)
	end

	at(10, function()
		for i, n in ipairs(Nations) do
			local p = Player.GetPlayer("N" .. n.name)
			report(has(p, n.name) and p.HasPrerequisites({ "atek", "techcenter", "ez.nations", "ez.strike." .. n.strike }),
				n.name .. " gets its prerequisites")
			for _, o in ipairs(Nations) do
				if o ~= n and has(p, o.name) then report(false, n.name .. " also has tek." .. o.name) end
			end

			if i > 5 then made[n.name].Health = made[n.name].MaxHealth * 2 / 5 end
		end
	end)

	-- France's centre and yard change hands: the flags in the second picture must be Polish.
	at(75, function()
		local france, poland = Player.GetPlayer("Nfrance"), Player.GetPlayer("Npoland")
		made.france.Owner = poland
		france.GetActorsByType("fact")[1].Owner = poland
		at(5, function()
			report(has(poland, "france") and has(poland, "poland") and not has(france, "france"), "capture moves the arsenal")
		end)
	end)

	local bot, tries = Player.GetPlayer("Bot1"), 0
	bot.Cash = 100000
	local function look()
		tries = tries + 1
		local country = ZeroDay.State.Bot1.country
		local built, foreign = #bot.GetActorsByType("eztek" .. country), #bot.GetActorsByType("atek")
		for _, n in ipairs(Nations) do
			if n.name ~= country then foreign = foreign + #bot.GetActorsByType("eztek" .. n.name) end
		end

		if built > 0 or tries > 120 then
			report(built > 0, "a computer player builds the tech centre of " .. country .. " by tick " .. tries * 50)
			report(foreign == 0, "and no other tech centre")
			print("PROBE DONE")
		else
			at(50, look)
		end
	end
	at(200, look)
end
"""


def main():
    scratch = Path(sys.argv[1]).resolve() / "nations"
    seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    shutil.rmtree(scratch, ignore_errors=True)
    mod, support = scratch / "ra", scratch / "support"
    (mod / "maps").mkdir(parents=True)
    support.mkdir()
    (support / "Content").symlink_to(Path.home() / ".config" / "openra" / "Content")
    for path in (ENGINE / "mods" / "ra").iterdir():
        if path.name not in ("mod.yaml", "maps"):
            (mod / path.name).symlink_to(path.resolve(), target_is_directory=path.is_dir())
    manifest, found = re.subn(r"^(Assemblies: .*)$", r"\1, OpenRA.Mods.Ezd.dll",
                              (ENGINE / "mods" / "ra" / "mod.yaml").read_text(), flags=re.M)
    assert found == 1, "The ra manifest changed"
    (mod / "mod.yaml").write_text(manifest)

    source = zipfile.ZipFile(audit.package_path("europe"))
    files = {n: source.read(n) for n in source.namelist()}
    text = files["map.yaml"].decode()
    starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
    players = "".join(f"\tPlayerReference@N{c}:\n\t\tName: N{c}\n\t\tNonCombatant: True\n\t\tFaction: england\n\t\tColor: {colour}\n"
                      for c, colour in zip(STRIKES, COLOURS))
    players += "\tPlayerReference@Bot1:\n\t\tName: Bot1\n\t\tBot: normal\n\t\tFaction: england\n\t\tEnemies: Creeps, Multi0\n"
    head, rest = text.split("\nActors:\n", 1)
    head = head.replace("Title: ", "Title: NATIONS ").replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
    rest = re.sub(r"\tActor\d+: .*\n\t\tOwner: .*\n\t\tLocation: (\d+),(\d+)\n",
                  lambda m: "" if abs(int(m[1]) - AT[0]) < 18 and abs(int(m[2]) - AT[1]) < 13 else m[0], rest)
    x, y = map(int, starts[2].split(","))
    base = "".join(f"\tBase{i}: {kind}\n\t\tOwner: Bot1\n\t\tLocation: {x + dx},{y + dy}\n" for i, (kind, dx, dy) in enumerate(
        [("fact", 0, 0), ("eznuclear", 4, 0), ("proc", -4, 0), ("weap", 0, -5), ("tent", 4, 4), ("dome", -4, 5)]))
    text = f"{head}\n{players}\nActors:\n{base}{rest}"
    files["map.yaml"] = re.sub(r"(?m)^(Rules: .*)$", r"\1, zz-nations.yaml", text).encode()
    files["zz-nations.yaml"] = (
        "World:\n\tLuaScript:\n\t\tScripts: ezd-data.lua, ezd.lua, zz-nations.lua\n\tMapOptions:\n\t\tGameSpeed: fastest\n"
        f"\tTestHarness:\n\t\tRevealAll: True\n\t\tCameraCells: {AT[0]},{AT[1]}, {AT[0]},{AT[1]}\n\t\tScreenshotTicks: 60, 120\n"
        "Player:\n\tBaseBuilderBotModule@normal:\n\t\tBuildingDelays:\n"
        + "".join(f"\t\t\teztek{c}: 0\n" for c in STRIKES)).encode()
    nations = ", ".join(f'{{ name = "{c}", strike = "{s}" }}' for c, s in STRIKES.items())
    files["zz-nations.lua"] = f"Nations = {{ {nations} }}\nAtX, AtY = {AT[0]}, {AT[1]}\n{PROBE}".encode()
    test = mod / "maps" / "zz-nations.oramap"
    with zipfile.ZipFile(test, "w") as archive:
        for filename, data in files.items():
            archive.writestr(filename, data)

    # The last ra found wins.
    env = dict(engine.environment(), MOD_SEARCH_PATHS=f"./mods,{scratch}")
    uid = engine.map_hash("ra", test, env)
    program, cwd = engine.program("")
    command = [*program, "Game.Mod=ra", f"Engine.ModSearchPaths={ENGINE / 'mods'},{scratch}", f"Engine.SupportDir={support}",
               f"Launch.Map={uid}", "Graphics.Mode=Windowed", "Graphics.WindowedSize=1600,900", "Sound.Mute=True",
               "Game.ViewportEdgeScroll=False", "Game.FetchNews=False", "Debug.CheckVersion=False",
               "Debug.SendSystemInformation=False"]
    log = support / "Logs" / "lua.log"
    with (support / "console.txt").open("w") as console:
        game = subprocess.Popen(command, cwd=cwd, env=env, stdout=console, stderr=subprocess.STDOUT)
        start = time.time()
        try:
            while time.time() - start < seconds and game.poll() is None:
                time.sleep(1)
                if log.exists() and "PROBE DONE" in log.read_text():
                    break
            early = game.poll()
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(30)
    report = log.read_text() if log.exists() else ""
    print(report)
    crashes = list((support / "Logs").glob("exception*.log"))
    for crash in crashes:
        print(crash.read_text()[:3000])
    pictures = sorted((support / "Screenshots").rglob("*.png"))
    print("\n".join(map(str, pictures)))
    failed = crashes or early is not None or "FAIL" in report or "PROBE DONE" not in report or len(pictures) < 2
    if failed:
        print((support / "console.txt").read_text()[-3000:])
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
