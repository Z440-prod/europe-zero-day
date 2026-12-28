#!/usr/bin/env python3
"""The map edition must offer what the mod offers: compare what can be built and which powers exist.

Usage: audit.py [MAP ...]   (default: every map of COUNTRIES that is in mods/ezd/maps)

Merges stock RA rules with either the mod's or a package's, roughly as the engine does. Fails if a package
offers anything the mod does not, lacks anything the mod gives the map's countries, sells something that
cash per kill would not pay for, has the wrong lobby options, or has the wrong countries, homelands or national weapons.
"""
import copy
import re
import sys
import zipfile
from pathlib import Path

import miniyaml
from miniyaml import Node

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
EUROPE = "england france germany italy spain poland ukraine russia turkey sweden".split()
WORLD = "usa china russia eu england india japan brazil".split()
# What each map must offer. The packages are built from the rules; this is the check on them.
COUNTRIES = {"europe": EUROPE, "central-europe": EUROPE, "world": WORLD}
# National powers by OrderName, and the units only one or two countries build.
POWERS = {"england": "EzStormShadow", "france": "EzFrenchCruise", "germany": "EzSurge", "italy": "EzLanding", "spain": "EzAirlift",
          "poland": "EzMobilise", "ukraine": "EzRaid", "russia": "EzBlackout", "turkey": "EzPatrol", "usa": "EzBomber",
          "china": "EzBallistic", "eu": "EzSurge", "india": "EzAirdrop", "japan": "EzShield", "brazil": "EzAmbush"}
UNITS = {"usa": ["ezabrams", "ezreaper"], "china": ["ez99a", "ezwingswarm"], "eu": ["ezleopard", "ezrafale"],
         "india": ["ezarjun", "ezbrahmos"], "japan": ["eztype10", "ezaegis"], "brazil": ["ezguarani", "eztucano"]}
# Ways across an ocean, for maps whose starts are not all on one land.
TRANSPORTS = {"world": ["ezchinook", "lst"]}
# Every player without the map downloads it before the game: our own limit, not a rule of OpenRA.
MAX_KIB = 8192


def maps():
    return [m for m in COUNTRIES if (ROOT / "mods/ezd/maps" / m / "map.yaml").is_file()]


def items(node):
    """The entries of a comma-separated field."""
    return [v.strip() for v in node.value.split(",") if v.strip()] if node else []


def on(node, field, default=False):
    value = node.get(field)
    return value.value.lower() == "true" if value else default


def factions(ruleset, name):
    """{country: its Faction trait} that players of a map can have, in the order of the mod's files: those its
    slots are locked to, and every selectable one if a slot is not locked."""
    path = ROOT / "mods/ezd/maps" / name / "map.yaml"
    slots = [p for p in miniyaml.parse(path.read_text()).get("Players").children if on(p, "Playable")]
    locked = {p.get("Faction").value for p in slots if on(p, "LockFaction") and p.get("Faction").value != "Random"}
    free = any(not on(p, "LockFaction") or p.get("Faction").value == "Random" for p in slots)
    order = [n.key for text in mod_rules()[len(stock_rules()):] for n in miniyaml.parse(text).walk() if n.key.startswith("Faction@")]
    found = [t for t in ruleset.resolve("world").children if t.key.startswith("Faction@") and not t.get("RandomFactionMembers")
             and t.get("InternalName") and (t.get("InternalName").value in locked or free and on(t, "Selectable", True))]
    found.sort(key=lambda t: order.index(t.key) if t.key in order else len(order))
    return {t.get("InternalName").value: t for t in found}


def derived(ruleset):
    """{prerequisite: prerequisites that each lead to it}, where Player turns one into a condition and that
    into another: how the mod says "Germany or the EU"."""
    player = ruleset.resolve("player")
    granted = {}
    for trait in player.children:
        for field in trait.children:
            if field.key.endswith("Condition") and field.key not in ("RequiresCondition", "PauseOnCondition"):
                plain = trait.key.startswith("GrantConditionOnPrerequisite") and len(items(trait.get("Prerequisites"))) == 1
                granted.setdefault(field.value, []).append(trait.get("Prerequisites").value if plain else None)
    result = {}
    for trait in player.children:
        wanted = trait.get("RequiresCondition")
        if trait.key.startswith("ProvidesPrerequisite") and wanted and all(granted.get(wanted.value, [None])):
            result[trait.get("Prerequisite").value] = set(granted[wanted.value])
    return result


def locked_off(actor, key, absent):
    """Whether this trait of Player is a lobby option that the map keeps off. `absent` as availability gives it."""
    return actor == "player" and key.lstrip("-") in absent.values()


def availability(ruleset, name):
    """({prerequisite: countries of this map whose faction provides it}, {prerequisite nobody here can get: why})."""
    listed = factions(ruleset, name)
    provided, absent = {}, {}
    for trait in ruleset.resolve("player").children:
        kind = trait.key.split("@")[0]
        if kind == "ProvidesPrerequisite" and trait.get("Factions"):
            owners = provided.setdefault(trait.get("Prerequisite").value, [])
            owners += [c for c in items(trait.get("Factions")) if c in listed and c not in owners]
        elif kind == "LobbyPrerequisiteCheckbox":
            if on(trait, "Locked") and not on(trait, "Enabled"):
                absent.update({p: trait.key for p in items(trait.get("Prerequisites"))})
    absent.update({p: "faction" for p, owners in provided.items() if not owners})
    absent.update({p: "derived" for p, sources in derived(ruleset).items() if sources <= set(absent)})
    return provided, absent


def holdings(ruleset, provided, countries):
    """{country: its national prerequisites}, those it gets by way of a condition included."""
    through = derived(ruleset)
    result = {}
    for country in countries:
        own = {p for p, owners in provided.items() if country in owners}
        result[country] = own | {p for p, sources in through.items() if sources & own}
    return result


def allowed(info, held):
    """The countries whose nationality does not rule this out: it may ask for one bonus or refuse others."""
    national = set().union(*held.values())
    wanted = [p.lstrip("~") for p in items(info.get("Prerequisites"))]
    return {c for c, own in held.items()
            if all((p[1:] not in own if p.startswith("!") else p in own)
                   for p in wanted if p.lstrip("!") in national)}


def unavailable(ruleset, provided, absent, countries):
    """Actors and (actor, trait) support powers that nobody on this map can ever have."""
    held = holdings(ruleset, provided, countries)

    def out(info):
        return info is not None and (any(p.lstrip("~") in absent for p in items(info.get("Prerequisites")))
                                     or not allowed(info, held))

    actors = {n for n, a in ruleset.playable() if out(a.get("Buildable"))}
    powers = {(n, t.key) for n, a in ruleset.playable() for t in a.children
              if t.key.split("@")[0].endswith("Power") and t.get("OrderName") and out(t)}
    return actors, powers


def stock_rules():
    manifest = miniyaml.parse((ROOT / "engine/mods/ra/mod.yaml").read_text()).get("Rules")
    return [(ROOT / "engine/mods/ra" / c.key.split("|")[1]).read_text() for c in manifest.children]


def mod_rules():
    manifest = miniyaml.parse((ROOT / "mods/ezd/mod.yaml").read_text()).get("Rules")
    return stock_rules() + [(ROOT / "mods/ezd" / c.key.split("|")[1]).read_text()
                            for c in manifest.children if c.key.startswith("ezd|")]


def map_changes(name):
    """The map's own changes to the mod's rules, as the mod plays the map."""
    path = ROOT / "mods/ezd/maps" / name / "rules.yaml"
    return [path.read_text()] if path.is_file() else []


def package_path(name):
    path = ROOT / "dist" / "mapedition" / f"ezd-{name}.oramap"
    if not path.is_file():
        sys.exit(f"{path} is missing: run tools/mapedition/build.py {name} first")
    return path


def package_rules(name):
    with zipfile.ZipFile(package_path(name)) as archive:
        listed = miniyaml.parse(archive.read("map.yaml").decode()).get("Rules").value
        return stock_rules() + [archive.read(f.strip()).decode() for f in listed.split(",")]


class Ruleset:
    def __init__(self, texts):
        self.actors, self.names = {}, {}
        for text in texts:
            for node in miniyaml.parse(text).children:
                self.actors.setdefault(node.key.lower(), []).extend(node.children)
                self.names[node.key.lower()] = node.key
        self.cache = {}

    def merge(self, into, children):
        for child in children:
            if child.key.split("@")[0] == "Inherits":
                self.merge(into, copy.deepcopy(self.resolve(child.value.lower()).children))
                continue
            if child.key.startswith("-"):
                into[:] = [c for c in into if c.key != child.key[1:]]
                continue
            found = next((c for c in into if c.key == child.key), None)
            if not found:
                found = Node(child.key)
                into.append(found)
            found.value = child.value or found.value
            self.merge(found.children, child.children)

    def resolve(self, name):
        if name not in self.cache:
            result = Node(name)
            self.merge(result.children, self.actors.get(name, []))
            self.cache[name] = result
        return self.cache[name]

    def playable(self):
        return [(n, self.resolve(n)) for n in self.actors if not n.startswith("^")]

    def buildable(self):
        """Actors with a production queue that nothing has switched off."""
        result = set()
        for name, actor in self.playable():
            info = actor.get("Buildable")
            if not info or not info.get("Queue"):
                continue
            wanted = info.get("Prerequisites")
            if not wanted or not any(p.strip() in ("~disabled", "disabled") for p in wanted.value.split(",")):
                result.add(name)
        return result

    def powers(self):
        """{OrderName: (actor, trait)} of support powers on anything a player can own."""
        offered = self.buildable() | {"player", "fact"}
        return {t.get("OrderName").value: (name, t.key) for name, actor in self.playable() if name in offered
                for t in actor.children if t.key.split("@")[0].endswith("Power") and t.get("OrderName")}

    def repeated_powers(self):
        """Order names that two traits of one actor share."""
        result = set()
        for _, actor in self.playable():
            orders = [t.get("OrderName").value for t in actor.children if t.key.split("@")[0].endswith("Power") and t.get("OrderName")]
            result |= {o for o in orders if orders.count(o) > 1}
        return sorted(result)


def package_holdings(package, countries):
    """As holdings, for a package, where a condition that ezd.lua grants stands for the country."""
    provided = {}
    for trait in package.resolve("player").children:
        if trait.key.startswith("ProvidesPrerequisite@") and trait.get("RequiresCondition"):
            owners = re.findall(r"ez-country-(\w+)", trait.get("RequiresCondition").value)
            if owners:
                provided[trait.get("Prerequisite").value] = owners
    return holdings(package, provided, countries)


def countries_of(name, package):
    """Problems with the map's countries, their homelands, national powers and units."""
    wrong = []
    wanted = COUNTRIES.get(name, [])
    with zipfile.ZipFile(package_path(name)) as archive:
        data = archive.read("ezd-data.lua").decode()
        spots = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", archive.read("map.yaml").decode())
    offered, powers, player = package.buildable(), package.powers(), package.resolve("player")
    listed = re.findall(r'"(\w+)"', re.search(r'\["Countries"\] = \{(.*?)\}', data)[1])
    if set(listed) != set(wanted):
        wrong.append(f"countries are {', '.join(listed)}, not {', '.join(wanted)}")
    homes = dict(re.findall(r'\["(\d+,\d+)"\] = "(\w+)"', re.search(r'\["Homes"\] = \{(.*?)\}', data)[1]))
    if set(homes) != set(spots) or len(set(homes.values())) != len(spots) or not set(homes.values()) <= set(listed):
        wrong.append("not every start spot is one country's homeland")
    if name == "world" and [homes.get(s) for s in spots] != WORLD:
        wrong.append(f"start order is {', '.join(str(homes.get(s)) for s in spots)}, not {', '.join(WORLD)}")
    held = package_holdings(package, listed)

    def its(info):
        """This country's, and not everyone's."""
        return country in allowed(info, held) != set(listed)

    for country in listed:
        given = held[country]
        if f"bonus.{country}" not in given or not player.get(f"ExternalCondition@EZ-{country.upper()}"):
            wrong.append(f"{country} never gets bonus.{country}")
        order = POWERS.get(country)
        if order:
            holder = powers.get(order)
            if not holder:
                wrong.append(f"{country} lacks its power {order}")
            elif not any(its(t) for t in package.resolve(holder[0]).children if t.get("OrderName") and t.get("OrderName").value == order):
                wrong.append(f"{order} is not behind a prerequisite that {country} has")
        for unit in UNITS.get(country, []) if name == "world" else []:
            if unit not in offered:
                wrong.append(f"{country} lacks its unit {unit}")
            elif not its(package.resolve(unit).get("Buildable")):
                wrong.append(f"{country} cannot build {unit}")
    wrong += [f"no transport {t}" for t in TRANSPORTS.get(name, []) if t not in offered]
    return wrong


def lobby(name, package):
    """Problems with the lobby: cash per kill is the host's choice and off, engineers survive captures, no country to pick."""
    wrong, player = [], package.resolve("player")
    for key, state in (("GLOBALBOUNTY", (False, False)), ("REUSABLEENGINEERS", (True, True))):
        option = player.get(f"LobbyPrerequisiteCheckbox@{key}")
        if (on(option, "Enabled"), on(option, "Locked")) != state:
            wrong.append(f"{key} is not enabled={state[0]}, locked={state[1]}")
    with zipfile.ZipFile(package_path(name)) as archive:
        players = miniyaml.parse(archive.read("map.yaml").decode()).get("Players").children
    free = [p.get("Name").value for p in players if on(p, "Playable")
            and not (on(p, "LockFaction") and p.get("Faction").value == "Random")]
    return wrong + ([f"{', '.join(free)} can choose a country"] if free else [])


def preview_breakers(name):
    """The lobby reads a map's options from its World, Player and ^ templates alone. A template that inherits an
    actor makes that fail, and the lobby then shows the stock options instead of the map's."""
    with zipfile.ZipFile(package_path(name)) as archive:
        rules = [r.strip() for r in miniyaml.parse(archive.read("map.yaml").decode()).get("Rules").value.split(",")]
        return [f"{node.key} inherits {t.value}" for r in rules if r in archive.namelist()
                for node in miniyaml.parse(archive.read(r).decode()).children if node.key.startswith("^")
                for t in node.children if t.key.split("@")[0] == "Inherits" and not t.value.startswith("^")]


def bots_ignore(package, countries):
    """(units, powers) of the map that no computer player's settings mention."""
    player, held = package.resolve("player"), package_holdings(package, countries)
    modules = [t for t in player.children if t.key.split("@")[0].endswith("BotModule")]
    bought = {n.key.lower() for t in modules for f in t.children if f.key == "UnitsToBuild" for n in f.children}
    aimed = {n.value for t in modules for n in t.walk() if n.key == "OrderName"}
    national = {u for u in package.buildable() if not package.resolve(u).get("Building")
                and allowed(package.resolve(u).get("Buildable"), held) != set(countries)}
    return sorted(national - bought), sorted(set(package.powers()) - aimed)


def stuck(package):
    """Units that are sold but that no building can let out: it needs a queue that makes them and an exit that
    accepts their production type, or the finished unit waits for ever and blocks the queue."""
    offered = package.buildable()
    makers = [package.resolve(n) for n in offered | {"fact"}]
    result = []
    for name in sorted(offered):
        info, unit = package.resolve(name).get("Buildable"), package.resolve(name)
        if not (unit.get("Mobile") or unit.get("Aircraft")):
            continue
        queue = info.get("Queue").value.split(",")[0].strip()
        kind = info.get("BuildAtProductionType")
        kind = kind.value if kind else queue

        def lets_out(maker):
            if not any(t.key.split("@")[0].startswith("Production") and queue in items(t.get("Produces"))
                       for t in maker.children):
                return False
            exits = [items(t.get("ProductionTypes")) for t in maker.children if t.key.split("@")[0] == "Exit"]
            return any(not types or kind in types for types in exits)

        if not any(lets_out(m) for m in makers):
            result.append(name)
    return result


def audit(name):
    mod = Ruleset(mod_rules() + map_changes(name))
    package = Ruleset(package_rules(name))
    provided, absent = availability(mod, name)
    lost_actors, lost_powers = unavailable(mod, provided, absent, factions(mod, name))
    lost_orders = {mod.resolve(a).get(k).get("OrderName").value for a, k in lost_powers}
    ours, theirs = package.buildable(), mod.buildable() - lost_actors
    extra = sorted(ours - theirs)
    missing = sorted(theirs - ours)
    unfired = sorted(set(mod.powers()) - lost_orders - set(package.powers()))
    size = package_path(name).stat().st_size // 1024
    print(f"== {name}: {len(ours)} buildable, {len(package.powers())} powers, {size} KiB")
    print("  only in the edition:", extra or "nothing")
    print("  only in the mod:", ", ".join(missing) or "nothing")
    print("  powers:", ", ".join(sorted(package.powers())))
    print("  mod powers not carried over:", ", ".join(unfired) or "none")
    print("  left out, for countries or options this map lacks:", ", ".join(sorted(lost_actors | lost_orders)) or "nothing")
    # The engine files powers of one player by OrderName: a second one would hide behind the first one's prerequisites.
    twice = package.repeated_powers()
    print("  powers sharing one order name:", ", ".join(twice) or "none")
    wrong = countries_of(name, package)
    print("  countries:", "; ".join(wrong) or "as expected")
    options = preview_breakers(name) + lobby(name, package)
    print("  lobby:", "; ".join(options) or "as expected")
    idle = [", ".join(kinds) for kinds in bots_ignore(package, list(factions(mod, name))) if kinds]
    print("  national units and powers computer players never use:", "; ".join(idle) or "none")
    if size > MAX_KIB:
        print(f"  TOO LARGE: more than {MAX_KIB} KiB")

    retired = []
    world = package.resolve("world")
    for trait in world.children:
        if trait.key.startswith("StartingUnits@"):
            actors = trait.get("SupportActors")
            retired += [f"{trait.key}:{a.strip()}" for a in (actors.value.split(",") if actors else [])
                        if a.strip().lower() not in ours]
    for trait in package.resolve("crate").children:
        units = trait.get("Units")
        if trait.key.startswith("GiveUnitCrateAction") and units:
            retired += [f"{trait.key}:{a.strip()}" for a in units.value.split(",") if a.strip().lower() not in mod.buildable()
                        and a.strip().lower() not in ("lst", "mcv")]
    print("  retired units handed out at start or by crates:", retired or "none")
    # Walls pay nothing in stock either, and bought choices never stand in the world.
    unpaid = sorted(a for a in ours if package.resolve(a).get("Health") and not package.resolve(a).get("LineBuild")
                    and not (package.resolve(a).get("GivesBounty") and package.resolve(a).get("GrantConditionOnPrerequisite@GLOBALBOUNTY")))
    print("  never pay cash per kill:", unpaid or "none")
    trapped = stuck(package)
    print("  sold but cannot leave any building:", ", ".join(trapped) or "none")
    return bool(extra or missing or unfired or twice or wrong or options or idle or retired or unpaid or trapped
                or size > MAX_KIB)


if __name__ == "__main__":
    sys.exit(any([audit(n) for n in sys.argv[1:] or maps()]))
