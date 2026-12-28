#!/usr/bin/env python3
"""Every unit, building, ability and support power of the map edition, in a running game.

Usage: [EZD_ENGINE=dir] units.py SCRATCH_DIR [MAP] [seconds]

UNITS_PHASES=combat,rearm runs only those phases; UNITS_ATTACKS=ftrk:ship,gun:vehicle only those attacks.

The package plays on its own rules and weapons on a flat test ground (water along the north and south
edges) with units.lua as its probe:

* each country's units are ordered from the production queue (never Actor.Create), leave their factory
  and move to an order;
* each armed unit and defence attacks every kind of target its weapons claim, and damage must land;
* aircraft with ammunition empty it, go home and rearm; transports and houses take people in and out;
* medic, engineer, saboteur, harvester and MCV do their jobs;
* a computer player places every building through the order a player's click sends, and fires the
  support powers, whose units, aircraft and damage are looked for.

Production is sped up and powers charge in seconds. It opens no window.
"""
import math
import re
import struct
import sys
import zipfile
from pathlib import Path

import audit
import miniyaml
import terrain

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
# Water north of NORTH and from SOUTH down; no start spot lies in either.
NORTH, SOUTH = 110, 400


def value(node, key):
    found = node.get(key) if node else None
    return found.value if found else ""


def items(text):
    return [v.strip() for v in text.split(",") if v.strip()]


def traits(actor, kind):
    return [t for t in actor.children if t.key.split("@")[0] == kind]


def cells(distance):
    """A WDist such as 7c512 in cells."""
    if not distance:
        return 0.0
    whole, _, part = distance.rpartition("c")
    return int(whole or 0) + int(part) / 1024


# What each kind of target is to a weapon, and which actor stands in for it.
TARGETS = {
    "vehicle": ("harv", {"GroundActor", "Vehicle"}),
    "infantry": ("e1", {"GroundActor", "Infantry"}),
    "building": ("powr", {"GroundActor", "Structure", "C4", "DetonateAttack"}),
    "ship": ("lst", {"WaterActor", "Ship"}),
    "submarine": ("ss", {"Underwater", "Submarine"}),
    "air": ("ezt.air", {"AirborneActor"}),
    "drone": ("ezt.drone", {"AirborneActor", "Drone"}),
}


def hits(weapon, types):
    valid = set(items(value(weapon, "ValidTargets"))) or {"Ground", "Water"}
    return bool(valid & types) and not set(items(value(weapon, "InvalidTargets"))) & types


def damages(weapon, types):
    return any(hits(w, types) for w in weapon.children
               if w.key.split("@")[0] == "Warhead" and w.value.endswith("Damage"))


def weapon_rules(package):
    with zipfile.ZipFile(audit.package_path(package)) as archive:
        listed = items(miniyaml.parse(archive.read("map.yaml").decode()).get("Weapons").value)
        ours = [archive.read(f).decode() for f in listed]
    manifest = miniyaml.parse((ROOT / "engine/mods/ra/mod.yaml").read_text()).get("Weapons")
    stock = [(ROOT / "engine/mods/ra" / c.key.split("|")[1]).read_text() for c in manifest.children]
    return audit.Ruleset(stock + ours)


def country_set(rules, country):
    """(prerequisites a country can ever hold, buildables it can ever have), with every building it may put up."""
    player = rules.resolve("player")
    held = {"ez.nations", "techlevel.infonly", "techlevel.low", "techlevel.medium", "techlevel.high",
            "techlevel.unrestricted", "global-reusable-engineers", "global-factundeploy"}
    for trait in traits(player, "ProvidesPrerequisite"):
        if value(trait, "RequiresCondition") == f"ez-country-{country}":
            held.add(value(trait, "Prerequisite"))

    # What the lobby has ticked unless the host says otherwise.
    for trait in traits(player, "LobbyPrerequisiteCheckbox"):
        if value(trait, "Enabled").lower() == "true":
            held |= set(items(value(trait, "Prerequisites")))

    buildable = rules.buildable()

    def met(prerequisites):
        for wanted in items(prerequisites):
            wanted = wanted.replace("~", "")
            negated = wanted.startswith("!")
            if negated:
                # Only what is fixed from the start can rule a thing out for good.
                name = wanted[1:]
                if name.startswith(("bonus.", "ez.nations")) and name in held:
                    return False
            elif wanted not in held:
                return False
        return True

    have = set()
    while True:
        new = {n for n in buildable if n not in have and met(value(rules.resolve(n).get("Buildable"), "Prerequisites"))}
        if not new:
            return held, have
        have |= new
        for name in new | ({"fact"} if not have & {"fact"} else set()):
            actor = rules.resolve(name)
            if actor.get("Building"):
                held.add(name)
                held |= {value(t, "Prerequisite") or name for t in traits(actor, "ProvidesPrerequisite")
                         if not t.get("Factions")}


def lua(data):
    if isinstance(data, bool):
        return "true" if data else "false"
    if isinstance(data, (int, float)):
        return str(data)
    if isinstance(data, str):
        return '"' + data.replace('"', '\\"') + '"'
    if isinstance(data, dict):
        return "{ " + ", ".join(f"[{lua(k)}] = {lua(v)}" for k, v in data.items()) + " }"
    return "{ " + ", ".join(lua(v) for v in data) + " }"


def footprint(actor):
    size = value(actor.get("Building"), "Dimensions") or "1,1"
    return [int(v) for v in size.split(",")]


def describe(rules, weapons, countries, problems):
    """The table the probe reads: every buildable and what it claims to do."""
    have = {c: country_set(rules, c)[1] for c in countries}
    result = {}
    for name in sorted(rules.buildable()):
        actor = rules.resolve(name)
        info = actor.get("Buildable")
        owners = [c for c in countries if name in have[c]]
        if not owners:
            # Stock jokes behind ~bio are for nobody.
            # atek is stock's tech centre: the national ones stand in for it.
            if not {"~bio", "~!ez.nations"} & set(items(value(info, "Prerequisites"))):
                problems.append(f"{name} can be built by no country ({value(info, 'Prerequisites')})")
            continue

        kind = "building" if actor.get("Building") else "aircraft" if actor.get("Aircraft") else \
            "unit" if actor.get("Mobile") else "upgrade"
        mobile = actor.get("Mobile")
        water = value(mobile, "Locomotor") in ("naval", "lcraft")
        entry = {"kind": kind, "queue": items(value(info, "Queue"))[0], "countries": owners, "water": water,
                 "prerequisites": items(value(info, "Prerequisites")), "size": footprint(actor)}
        claims = {}
        for arm in traits(actor, "Armament"):
            weapon_name = value(arm, "Weapon")
            weapon = weapons.resolve(weapon_name.lower())
            for category, (_, types) in TARGETS.items():
                if not hits(weapon, types):
                    continue
                if not damages(weapon, types):
                    problems.append(f"{name}: {weapon_name} aims at {category} targets, but no damage warhead hits them")
                    continue
                low, high = cells(value(weapon, "MinRange")), cells(value(weapon, "Range"))
                best = claims.get(category)
                if not best or high > best[1]:
                    claims[category] = [low, high]
        if name != "medi" and actor.get("WithInfantryBody") and claims and \
                not any(value(arm, "Name") == "garrisoned" for arm in traits(actor, "Armament")):
            problems.append(f"{name} cannot shoot out of a house or pillbox")
        if claims:
            entry["targets"] = {}
            for category, (low, high) in claims.items():
                distance = max(low + 1.5, min(high - 0.7, high * 0.7)) if high >= 3 else 6
                entry["targets"][category] = math.floor(distance * 2) / 2
        ammo = [t for t in traits(actor, "AmmoPool")]
        if ammo and actor.get("Rearmable"):
            entry["ammo"] = int(value(ammo[0], "Ammo") or 1)
        cargo = actor.get("Cargo")
        if cargo:
            entry["cargo"] = items(value(cargo, "Types"))
            entry["room"] = int(value(cargo, "MaxWeight") or 0)
        result[name] = entry

    # Every queue a factory is meant to serve has an exit for the unit's type.
    for name in audit.stuck(rules):
        problems.append(f"{name} is sold but no building can let it out")
    return result


def mod_checks(problems):
    """What the flat test ground of one map cannot show: rules every map's units must follow."""
    mod = audit.Ruleset(audit.mod_rules())
    for name in sorted(mod.buildable()):
        actor = mod.resolve(name)
        if not actor.get("Health") or actor.get("LineBuild"):
            continue
        if not actor.get("ExternalCondition@SHIELD"):
            problems.append(f"{name} takes nothing from Japan's Missile Shield")
        drone = [t for t in traits(actor, "Targetable") if "Drone" in items(value(t, "TargetTypes"))]
        if not drone or not actor.get("Aircraft"):
            continue
        landed = actor.get("Targetable@GROUND")
        if landed and "Drone" not in items(value(landed, "TargetTypes")):
            problems.append(f"{name} is a drone only in the air: lasers cannot hit it on the ground")
        if actor.get("AmmoPool") and not actor.get("TemporaryOwnerManager"):
            problems.append(f"{name} is a drone that no takeover can steal")


def test_rules(rules, package_texts):
    """Changes that only make the test quick or possible."""
    names = rules.names
    out = f"""World:
	LuaScript:
		Scripts: ezd-data.lua, ezd.lua, zz-units.lua
	MapOptions:
		GameSpeed: fastest
		TechLevel: unrestricted
ezt.air:
	Inherits: {names['tran']}
	RenderSprites:
		Image: tran
	Aircraft:
		IdleBehavior: None
ezt.drone:
	Inherits: {names['ezscout']}
	RenderSprites:
		Image: ezscout
	Aircraft:
		IdleBehavior: None
ezt.tank:
	Inherits: {names['mcv']}
	RenderSprites:
		Image: mcv
	Health:
		HP: 2000000
ezt.detector:
	Inherits: {names['dd']}
	RenderSprites:
		Image: dd
"""
    player = "Player:\n"
    for queue in ("Building", "Defense", "Vehicle", "Infantry", "Ship", "Aircraft"):
        player += f"\tClassicProductionQueue@{queue}:\n\t\tBuildDurationModifier: 3\n"
    player += """	Shroud:
		ExploredMapCheckboxEnabled: True
	ModularBot@Placer:
		Name: bot-ezd-rush.name
		Type: placer
	GrantConditionOnBotOwner@placer:
		Condition: enable-placer-ai
		Bots: placer
	ExternalCondition@placer:
		Condition: placer-go
"""
    buildings = [n for n, e in rules_table.items() if e["kind"] in ("building", "upgrade") and n != "ezcyfw"]
    player += """	BaseBuilderBotModule@placer:
		RequiresCondition: enable-placer-ai && placer-go
		ConstructionYardTypes: fact
		RefineryTypes: proc
		PowerTypes: powr
		NavalProductionTypes: syrd
		MinBaseRadius: 2
		MaxBaseRadius: 40
		CheckForWaterRadius: 30
		NewProductionCashThreshold: 1
		MaximumFailedPlacementAttempts: 50
		StructureProductionInactiveDelay: 25
"""
    player += "".join(f"\t\t{field}:\n" + "".join(f"\t\t\t{n}: {v}\n" for n in buildings)
                      for field, v in (("BuildingFractions", 1000), ("BuildingLimits", 1)))
    # The package's own targeting choices for the powers.
    decisions = []
    for text in package_texts:
        for node in miniyaml.parse(text).children:
            if node.key == "Player":
                for trait in node.children:
                    if trait.key.split("@")[0] == "SupportPowerBotModule" and trait.get("Decisions"):
                        decisions += trait.get("Decisions").children

    def dump(node, depth):
        return "\t" * depth + f"{node.key}: {node.value}".rstrip() + "\n" + "".join(dump(c, depth + 1) for c in node.children)

    seen, listed = set(), ""
    for d in decisions:
        order = value(d, "OrderName")
        if order and order not in seen and not order.startswith("Cyber"):
            seen.add(order)
            listed += dump(d, 3)
    player += "\tSupportPowerBotModule@placer:\n\t\tRequiresCondition: enable-placer-ai && placer-go\n\t\tDecisions:\n" + listed
    out += player
    # The computer player holds every country, which buildings that refuse some other country would not accept.
    # The probe checks who is offered what.
    for name, entry in rules_table.items():
        if entry["kind"] == "building" and any(p.startswith("~!bonus.") for p in entry["prerequisites"]):
            kept = ", ".join(p for p in entry["prerequisites"] if not p.startswith("~!bonus."))
            out += f"{rules.names[name]}:\n\tBuildable:\n\t\tPrerequisites: {kept}\n"
    # Powers charge in seconds, and none refuses the player who holds every country.
    charges = {}
    for order, (actor, trait) in rules.powers().items():
        if order.startswith("Cyber"):
            continue
        fields = "\t\tChargeInterval: 100\n"
        wanted = items(value(rules.resolve(actor).get(trait), "Prerequisites"))
        if any(p.startswith("~!bonus.") for p in wanted):
            fields += f"\t\tPrerequisites: {', '.join(p for p in wanted if not p.startswith('~!bonus.'))}\n"
        charges.setdefault(rules.names[actor], []).append(f"\t{trait}:\n{fields}")
    out = out.replace("Player:\n", "Player:\n" + "".join(charges.pop("Player", [])), 1)
    out += "".join(f"{actor}:\n" + "".join(blocks) for actor, blocks in charges.items())
    return out, sorted(seen)


def test_map(files, starts):
    """The package's map with flat ground, its start spots and nothing else."""
    data = bytearray(files["map.bin"])
    _, width, height, tiles, _, resources = struct.unpack_from("<BHHIII", data)
    ore = {(x, y) for x in range(100, 137) for y in range(236, 300)}
    for x in range(width):
        for y in range(height):
            i = x * height + y
            wet = y < NORTH or y >= SOUTH
            struct.pack_into("<HB", data, tiles + 3 * i, 1 if wet else terrain.CLEAR, 0)
            struct.pack_into("<BB", data, resources + 2 * i, *((1, 12) if (x, y) in ore else (0, 0)))

    text = files["map.yaml"].decode()
    head, actors = text.split("\nActors:\n", 1)
    actors, _, tail = actors.partition("\nRules: ")
    spawns = "".join(m.group(0) for m in re.finditer(r"\t\S+: mpspawn\n(\t\t.*\n)+", actors + "\n"))
    players = ("\tPlayerReference@Dummy:\n\t\tName: Dummy\n\t\tFaction: england\n\t\tEnemies: Multi0, Placer, Creeps\n"
               "\tPlayerReference@Placer:\n\t\tName: Placer\n\t\tBot: placer\n\t\tFaction: germany\n\t\tEnemies: Dummy, Creeps\n")
    head, count = re.subn(r"(Name: Multi0\n(?:\t\t.*\n)*?\t\tEnemies: Creeps)\n",
                          r"\1, Dummy\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", head)
    if count != 1:
        sys.exit("Multi0 changed")
    head = head.replace("Title: ", "Title: TEST ") + "\n" + players
    own = "\tDummyBase: tent\n\t\tOwner: Dummy\n\t\tLocation: 12,300\n\tPlacerYard: fact\n\t\tOwner: Placer\n\t\tLocation: 250,390\n"
    own += "".join(f"\tPlacerPower{i}: powr\n\t\tOwner: Placer\n\t\tLocation: {180 + 3 * (i % 8)},{360 + 4 * (i // 8)}\n"
                   for i in range(48))
    rules_line, _, rest = tail.partition("\n")
    files["map.yaml"] = f"{head}\nActors:\n{spawns}{own}\nRules: {rules_line}, zz-units.yaml\n{rest}".encode()
    files["map.bin"] = bytes(data)


# Set by main, read by test_rules.
rules_table = {}


def main():
    import os
    import subprocess
    import time

    import engine

    scratch = Path(sys.argv[1]).resolve()
    name = sys.argv[2] if len(sys.argv) > 2 else "europe"
    seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 2400
    rules = audit.Ruleset(audit.package_rules(name))
    weapons = weapon_rules(name)
    countries = audit.COUNTRIES[name]
    problems = []
    rules_table.update(describe(rules, weapons, countries, problems))
    mod_checks(problems)

    with zipfile.ZipFile(audit.package_path(name)) as source:
        files = {n: source.read(n) for n in source.namelist()}
        listed = items(miniyaml.parse(files["map.yaml"].decode()).get("Rules").value)
        package_texts = [files[f].decode() for f in listed]
    starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", files["map.yaml"].decode())
    extra, powers = test_rules(rules, package_texts)
    test_map(files, starts)
    files["zz-units.yaml"] = extra.encode()
    header = (f"Items = {lua(rules_table)}\nCountryList = {lua(countries)}\nPowerOrders = {lua(powers)}\n"
              f"North, South = {NORTH}, {SOUTH}\nOnly = {lua(os.environ.get('UNITS_PHASES', ''))}\n"
              f"Attacks = {lua(os.environ.get('UNITS_ATTACKS', ''))}\n")
    probe = Path(os.environ.get("SMOKE_PROBE", HERE / "units.lua"))
    files["zz-units.lua"] = header.encode() + probe.read_bytes()

    support = scratch / f"units-{name}"
    maps = support / "maps" / "ra" / engine.VERSION
    maps.mkdir(parents=True, exist_ok=True)
    content = support / "Content"
    if not content.exists():
        content.symlink_to(Path.home() / ".config" / "openra" / "Content")
    for old in [*(support / "Logs").glob("*.log"), *(support / "Replays").rglob("*.orarep")]:
        old.unlink()
    test = maps / "zz-units.oramap"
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
    log = support / "Logs" / "lua.log"
    start = time.time()
    try:
        while time.time() - start < seconds and game.poll() is None:
            time.sleep(2)
            if log.exists() and re.search("PROBE DONE|Fatal Lua Error", log.read_text()):
                break
        early = game.poll()
    finally:
        if game.poll() is None:
            game.terminate()
            game.wait(20)

    report = log.read_text() if log.exists() else ""
    print(report)
    crashes = list((support / "Logs").glob("exception*.log"))
    for crash in crashes:
        print(crash.read_text()[:4000])
    for problem in problems:
        print("FAIL", problem)
    if early is not None:
        print(f"game ended by itself with status {early}:", game.stderr.read().decode()[-2000:])
    failed = problems or crashes or early is not None or "FAIL" in report or "Fatal Lua Error" in report or "PROBE DONE" not in report
    print("units:", "FAILED" if failed else "passed", f"({report.count('ok ')} ok, {report.count('FAIL')} failed, "
          f"{int(time.time() - start)} s)")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
