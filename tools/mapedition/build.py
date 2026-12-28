#!/usr/bin/env python3
"""Pack the map-only edition: one .oramap per map that plays on stock OpenRA Red Alert.

Usage: build.py [MAP ...]   (default: every map of audit.COUNTRIES that is in mods/ezd/maps)

Everything is read from mods/ezd at run time, so rerun after changing the mod. The countries of a map are
the factions its slots are locked to, or else the selectable ones of the mod's rules; what only other countries can use
stays out of its package. Map-only rules that cannot be derived live in overlay/. Output goes to
dist/mapedition/. See README.md.
"""
import io
import re
import sys
import zipfile
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "mapgen"))
import audit
import labels
import miniyaml
import shp
import terrain
from miniyaml import Node

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
MOD = ROOT / "mods" / "ezd"
OVERLAY = HERE / "overlay"
OUT = ROOT / "dist" / "mapedition"
PALETTE = ROOT / "tools" / "mapgen" / "out" / "art" / "temperat.pal"

STOCK_TERRAIN = {"Beach", "Bridge", "Clear", "Gems", "Ore", "River", "Road", "Rock", "Rough", "Tree", "Wall", "Water"}
STOCK_FACTIONS = {"Random", "allies", "soviet", "england", "france", "germany", "russia", "ukraine"}
TERRAIN_LISTS = {"TerrainTypes", "AllowedTerrainTypes", "LandableTerrainTypes"}
# Cyber state the mod's C# grants as conditions. Lua grants them instead, as external conditions.
AFFECTED = ("RansomCondition", "DdosCondition", "BlackoutCondition", "SpoofCondition")
# Custom traits that ezd.lua, overlay/ or a stock trait stands in for, or that the edition does without on purpose.
REPLACED = {"BotReport", "CyberAffected", "CyberBandwidth", "CyberCleaner", "CyberCommand",
            "CyberDecoy", "CyberNode", "CyberPower", "CyberState", "CyberTest", "CyberUpgrade", "CyberUpgradeHost",
            "DroneOrderProbe", "EzdBotModule", "HomelandStartingLocations", "LaunchDrone", "PowerTest", "SyncTest",
            "TestHarness"}
# Fields of the mod's CyberPower that the stock support power does not have. Lua reads them.
CYBER_FIELDS = ("Action", "Bandwidth", "Trace", "Duration", "DefendedDuration", "BlackoutDuration", "SpoofDuration", "Radius")


def trait(key):
    return key.lstrip("-").split("@")[0]


def mod_files(section):
    """The mod's own files of a mod.yaml section, in load order."""
    node = miniyaml.parse((MOD / "mod.yaml").read_text()).get(section)
    return [MOD / c.key.split("|", 1)[1] for c in node.children if c.key.startswith("ezd|")]


def custom_traits():
    names = set()
    for path in (ROOT / "OpenRA.Mods.Ezd").rglob("*.cs"):
        names.update(re.findall(r"\bclass (\w+)Info\b", path.read_text()))
    return names


class Missing(Exception):
    """The mod lacks something this map's package needs."""


def map_rules(name):
    """The map's own rules.yaml, or an error that says what to merge."""
    folder = MOD / "maps" / name
    absent = [f for f in ("map.yaml", "map.bin", "rules.yaml") if not (folder / f).is_file()]
    if absent:
        raise Missing(f"{folder} has no {', '.join(absent)}: merge or generate the map first (tools/mapgen)")
    return miniyaml.parse((folder / "rules.yaml").read_text())


class Nation:
    """The countries of one map, and what the mod only gives to others."""

    def __init__(self, name, ruleset, local):
        self.factions = audit.factions(ruleset, name)
        world = local.get("World")
        homelands = world and world.get("HomelandStartingLocations")
        homelands = homelands and homelands.get("Homelands")
        self.homelands = [c.strip() for c in homelands.value.split(",")] if homelands else []
        listed = list(self.factions)
        expected = audit.COUNTRIES.get(name)
        if expected and set(listed) != set(expected):
            raise Missing(f"players of {name} could choose {', '.join(listed)}; expected {', '.join(expected)}. Define "
                          "the missing Faction@ traits in mods/ezd/rules, and either lock each of the map's players to its country "
                          "(Faction: usa, LockFaction: True in map.yaml) or switch the others off (Selectable: false)")
        strangers = [c for c in self.homelands if c not in listed]
        if strangers:
            raise Missing(f"homelands of {name} that are no selectable country: {', '.join(strangers)}")
        # Start order where every country has a home, else the mod's order.
        self.names = self.homelands if set(self.homelands) == set(listed) else listed
        self.provided, self.absent = audit.availability(ruleset, name)


class Pruner:
    """Leaves out what nobody on this map can have: other countries' units, powers and the art only they use."""

    # Values that name a picture, a text or a class, not an actor.
    NOT_ACTORS = {"Image", "Class", "Name", "Description", "Prerequisites"}

    def __init__(self, ruleset, nation, extra):
        """extra: text (map actors, overlays) whose names must all stay."""
        self.absent = nation.absent
        self.actors, self.powers = audit.unavailable(ruleset, nation.provided, nation.absent, nation.names)
        self.orders = {ruleset.resolve(a).get(k).get("OrderName").value for a, k in self.powers}
        self.extra = extra

        def icon(actor, key):
            fields = ruleset.resolve(actor).get(key)
            return tuple(fields.get(f).value.lower() for f in ("IconImage", "Icon") if fields.get(f))

        # {(image, sequence)} of the powers' sidebar pictures that this map shows, and the images made of nothing else.
        self.icons = {icon(n, t.key) for n, a in ruleset.playable() for t in a.children
                      if trait(t.key).endswith("Power") and (n, t.key) not in self.powers}
        self.icon_images = {pair[0] for pair in self.icons if len(pair) == 2 and pair[0].startswith("ez")}
        # The converter has renamed the cyber powers by the time this looks at the rules.
        self.powers |= {(a, k.replace("CyberPower", "SpawnActorPower")) for a, k in self.powers}

    @staticmethod
    def words(text):
        return set(re.findall(r"[\w.-]+", text.lower()))

    def mentions(self, node, skip):
        """Every name an actor's rules use, computer players' shopping lists aside."""
        result = set()
        for child in node.children:
            if trait(child.key).endswith("BotModule"):
                continue
            result |= self.words(child.value)
            for field in child.walk():
                if field.key not in skip:
                    result |= self.words(f"{field.key} {field.value}")
        return result

    def choose(self, roots, stock, carriers):
        """Settle which actors go: unavailable ones, and helpers that only those or dropped powers use.
        carriers: {actor: the drone it launches}, which the converter has taken out of the rules."""
        own, refs, gone = {}, {}, set()
        for root in roots:
            for node in root.children:
                name = node.key.lower()
                own.setdefault(name, []).append(node)
                lost = [c for c in node.children if (name, c.key) in self.powers]
                refs.setdefault(name, set()).update(
                    self.mentions(Node("", "", [c for c in node.children if c not in lost]), self.NOT_ACTORS))
                gone |= self.mentions(Node("", "", lost), self.NOT_ACTORS)
        for carrier, drone in carriers.items():
            refs[carrier].add(drone)
        # Leaving out a change to a stock actor would bring the stock one back.
        dropped = {a for a in self.actors if a in own and a not in stock and not a.startswith("^")}

        def kept_words():
            return set().union(self.words(self.extra), *(w - {a} for a, w in refs.items() if a not in dropped))

        while True:
            used = kept_words()
            lost = gone.union(*(refs[a] for a in dropped))
            more = {a for a in lost if a in own and a not in stock and a not in used and a not in dropped
                    and not any(n.get("Buildable") for n in own[a]) and not a.startswith("^")}
            if not more:
                break
            dropped |= more
        while dropped & kept_words():
            dropped -= kept_words()
        self.dropped = dropped
        # Pictures and weapons that may go too, if nothing left names them.
        self.lost_names = dropped | gone.union(*(self.mentions(n, ()) for a in dropped for n in own[a]))

    def rules(self, root):
        def filtered(nodes, decisions=False):
            kept = []
            for child in nodes:
                order = child.get("OrderName")
                if decisions:
                    if order and order.value in self.orders:
                        continue
                elif child.key.lower() in self.dropped:
                    continue
                elif child.value and child.key not in ("Image", "Prerequisites"):
                    parts = [v.strip() for v in child.value.split(",")]
                    left = [v for v in parts if v.lower() not in self.dropped]
                    if len(left) < len(parts):
                        if not left:
                            continue
                        child.value = ", ".join(left)
                child.children = filtered(child.children, child.key == "Decisions")
                kept.append(child)
            return kept

        root.children = [n for n in root.children if n.key.lower() not in self.dropped]
        for node in root.children:
            name = node.key.lower()
            node.children = [c for c in node.children if (name, c.key.lstrip("-")) not in self.powers
                             and not audit.locked_off(name, c.key, self.absent)]
            node.children = filtered(node.children)
            wanted = node.get("Buildable") and node.get("Buildable").get("Prerequisites")
            if wanted and wanted.value:
                tokens = [t.strip() for t in wanted.value.split(",")]
                if any(t.lstrip("~") in self.absent for t in tokens):
                    wanted.value = "~disabled"
                else:
                    wanted.value = ", ".join(t for t in tokens if t.lstrip("~!") not in self.absent)
                    if not wanted.value:
                        node.get("Buildable").children.remove(wanted)

    def weapons(self, files, texts):
        """Drop the weapons that only the dropped actors fired, and with them their sounds."""
        used = self.words("\n".join(texts))
        parsed = {name: miniyaml.parse(text) for name, text in files.items()}
        while True:
            named = {id(n): self.words(" ".join(c.value for c in n.walk())) for r in parsed.values() for n in r.children}
            unfired = [(n, r) for r in parsed.values() for n in r.children
                       if n.key.lower() in self.lost_names and n.key.lower() not in used
                       and not any(n.key.lower() in words for other, words in named.items() if other != id(n))]
            if not unfired:
                break
            for node, root in unfired:
                root.children.remove(node)
        return {name: text if len(miniyaml.parse(text).children) == len(parsed[name].children)
                else miniyaml.dump(parsed[name]) for name, text in files.items()}

    def sequences(self, files, texts):
        """Drop the images that only the dropped actors and powers used."""
        parsed = {name: miniyaml.parse(text) for name, text in files.items()}
        used = self.words("\n".join(texts))
        while True:
            images = [(n, r) for r in parsed.values() for n in r.children]
            inherited = {v for n, _ in images for v in self.words(" ".join(
                c.value for c in [*n.children] if trait(c.key) == "Inherits"))}
            unseen = [(n, r) for n, r in images if n.key.lower() in self.lost_names
                      and n.key.lower() not in used and n.key.lower() not in inherited]
            if not unseen:
                break
            for node, root in unseen:
                root.children.remove(node)
        for root in parsed.values():
            for node in root.children:
                node.children = [c for c in node.children if node.key.lower() not in self.icon_images
                                 or trait(c.key) in ("Inherits", "Defaults") or (node.key.lower(), c.key.lower()) in self.icons]
            root.children = [n for n in root.children if n.children]
        changed = {}
        for name, text in files.items():
            whole = miniyaml.dump(miniyaml.parse(text))
            left = miniyaml.dump(parsed[name])
            # Untouched files keep their text, comments and all.
            changed[name] = text if left == whole else left
        return changed


def simplify(expr, dead):
    """Replace never-granted conditions by false. Returns True, False or a string."""
    tokens = re.findall(r"&&|\|\||[!()]|[\w.-]+", expr)
    if "".join(tokens) != expr.replace(" ", ""):
        return expr
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def either():
        parts = [both()]
        while peek() == "||":
            take()
            parts.append(both())
        if True in parts:
            return True
        parts = [p for p in parts if p is not False]
        return " || ".join(parts) if parts else False

    def both():
        parts = [unary()]
        while peek() == "&&":
            take()
            parts.append(unary())
        if False in parts:
            return False
        parts = [p for p in parts if p is not True]
        return " && ".join(f"({p})" if " || " in p else p for p in parts) if parts else True

    def unary():
        token = take()
        if token == "!":
            value = unary()
            if isinstance(value, bool):
                return not value
            return f"!({value})" if " " in value else f"!{value}"
        if token == "(":
            value = either()
            take()
            return value
        return False if token in dead else token

    return either()


class Converter:
    def __init__(self):
        self.custom = custom_traits()
        self.conditions = set()  # granted only by traits we drop
        self.granted = set()
        self.cyber = {}  # {action: fields of the mod's CyberPower}
        self.drone_weapons = set()
        self.notes = []
        self.unknown = set()

    def lose(self, node):
        for field in node.children:
            if field.key.endswith("Condition") and field.key not in ("RequiresCondition", "PauseOnCondition"):
                self.conditions.add(field.value)

    def cyber_power(self, child):
        """The mod's cyber attack as a stock power that drops an invisible marker for Lua to act on."""
        fields = {c.key: c.value for c in child.children}
        key = child.key.replace("CyberPower", "SpawnActorPower")
        if "Action" not in fields:
            # A later file adding to the power, such as its sounds.
            return Node(key, "", [c for c in child.children if c.key not in CYBER_FIELDS])
        action = fields["Action"].lower()
        self.cyber[action] = {k: fields[k] for k in CYBER_FIELDS[1:] if k in fields}
        self.cyber[action]["OrderName"] = fields["OrderName"]
        pause = [fields.get("PauseOnCondition", ""), f"ez-lowbw-{action}"]
        if int(fields.get("Trace", 0)) > 0:
            pause.append("ez-traced")
        kept = [c for c in child.children if c.key not in CYBER_FIELDS and c.key != "PauseOnCondition"]
        kept += [Node("PauseOnCondition", " || ".join(p for p in pause if p)), Node("Actor", f"ezcy.ghost.{action}"),
                 Node("LifeTime", "-1"), Node("SelectTargetTextNotification", "notification-select-target"),
                 # Required by the newer playtest, never drawn without an EffectSequence.
                 Node("EffectImage", "explosion")]
        return Node(key, "", kept)

    def traits(self, actor, node):
        kept = []
        keys = {trait(c.key) for c in node.children}
        if "LaunchDrone" in keys:
            self.drone_weapons.update(n.value for c in node.children if trait(c.key) == "Armament"
                                      for n in c.children if n.key == "Weapon")
        for child in node.children:
            name = trait(child.key)
            if name == "AlwaysVisible":
                # Removed in the newer playtest. This says the same with a trait both versions have.
                kept.append(Node("HiddenUnderShroud", "", [Node("AlwaysVisibleRelationships", "Ally, Neutral, Enemy"),
                                                         Node("Type", "CenterPosition")]))
                continue
            if name == "BaseBuilderBotModule":
                child.children = [c for c in child.children if c.key not in ("BarracksTypes", "VehiclesFactoryTypes")]
            if name == "CyberPower":
                kept.append(self.cyber_power(child))
                continue
            if name in self.custom:
                if name not in REPLACED:
                    self.unknown.add(f"{actor}: {child.key}")
                self.lose(child)
                for field in child.children:
                    if field.key in AFFECTED:
                        self.granted.add(field.value)
                        kept.append(Node(f"ExternalCondition@{field.value.upper()}", "", [Node("Condition", field.value)]))
                continue
            if actor in ("^baseworld", "world") and name in ("Faction", "StartingUnits", "MapStartingLocations"):
                continue
            # Countries come from the start spot, not from the lobby faction.
            if actor == "player" and name == "ProvidesPrerequisite" and child.get("Factions"):
                continue
            if child.key.startswith("PaletteFromFile@terrain"):
                continue
            for field in [child, *child.walk()]:
                if field.key in TERRAIN_LISTS:
                    field.value = ", ".join(t for t in (v.strip() for v in field.value.split(",")) if t in STOCK_TERRAIN)
                elif field.key == "TerrainSpeeds":
                    field.children = [c for c in field.children if c.key in STOCK_TERRAIN]
                elif field.key == "ValidFactions":
                    field.value += ", soviet, allies"
            if name == "GrantConditionOnTerrain" and child.get("TerrainTypes") and not child.get("TerrainTypes").value:
                self.lose(child)
                continue
            child.children = [c for c in child.children if not (c.key == "TerrainSpeeds" and not c.children)]
            kept.append(child)
        # Conditions that only a dropped trait asked for: granting them now would be unused.
        asked = {t for c in node.children if trait(c.key) in self.custom
                 for f in c.children if f.key == "RequiresCondition" for t in re.findall(r"[\w.-]+", f.value)}
        used = " ".join(f.value for c in kept for f in c.walk() if f.key in ("RequiresCondition", "PauseOnCondition"))
        node.children = [c for c in kept if not (
            trait(c.key) == "GrantConditionOnPrerequisite" and c.get("Condition") and c.get("Condition").value in asked
            and c.get("Condition").value not in re.findall(r"[\w.-]+", used))]

    def rules(self, root):
        for node in root.children:
            self.traits(node.key.lower(), node)
        return root

    def conditions_pass(self, root):
        dead = self.conditions - self.granted

        def clean(node):
            kept = []
            for child in node.children:
                drop = False
                fields = []
                for field in child.children:
                    if field.key in ("RequiresCondition", "PauseOnCondition") and field.value:
                        result = simplify(field.value, dead)
                        if result is False and field.key == "RequiresCondition":
                            if "@" not in child.key:
                                self.notes.append(f"{node.key}.{child.key}: RequiresCondition was never true")
                            drop = True
                        elif isinstance(result, bool):
                            continue
                        else:
                            field.value = result
                    fields.append(field)
                child.children = fields
                if not drop:
                    kept.append(child)
            node.children = kept

        for node in root.children:
            clean(node)

    def collect_grants(self, root):
        for node in root.walk():
            if node.key.endswith("Condition") and node.key not in ("RequiresCondition", "PauseOnCondition") and node.value:
                self.granted.add(node.value)


def fluent(text):
    """{id: whole message} of a Fluent file."""
    result, key = {}, None
    for line in text.splitlines():
        start = re.match(r"([a-z][\w-]*) =", line)
        if start:
            key = start[1]
            result[key] = [line]
        elif key and line.startswith((" ", "\t")):
            result[key].append(line)
        elif line.startswith("#"):
            key = None
    return {k: "\n".join(v) for k, v in result.items()}


def quicker(messages, tick, mod_tick=40):
    """Seconds in the mod's texts, said for the edition's shorter ticks."""
    words = {"ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30}

    def convert(found):
        seconds = float(words.get(found[1], found[1])) * tick / mod_tick
        return f"{seconds:.0f}" if seconds >= 10 else f"{seconds:.1f}".removesuffix(".0")

    return {k: re.sub(rf"\b(\d+(?:\.\d+)?|{'|'.join(words)})(?= seconds?\b)", convert, v) for k, v in messages.items()}


def country_names(nation, messages):
    """{country: its name} as the mod's lobby shows it."""
    keys = {c: nation.factions[c].get("Name") for c in nation.names}
    absent = [c for c, key in keys.items() if not key or key.value not in messages]
    if absent:
        raise Missing(f"countries need a name text: {', '.join(absent)}")
    return {c: messages[key.value].split("=", 1)[1].strip() for c, key in keys.items()}


def country_rules(nation):
    """The condition ezd.lua grants each country, and every prerequisite the mod gives its faction."""
    blocks = []

    def provide(tag, prerequisite, owners):
        condition = " || ".join(f"ez-country-{c}" for c in owners)
        return (f"\tProvidesPrerequisite@EZ-{tag}:\n\t\tRequiresCondition: {condition}\n"
                f"\t\tPrerequisite: {prerequisite}\n")

    for country in nation.names:
        blocks.append(f"\tExternalCondition@EZ-{country.upper()}:\n\t\tCondition: ez-country-{country}\n")
        if country not in nation.provided.get(f"bonus.{country}", ()):
            raise Missing(f"no ProvidesPrerequisite of Player gives faction {country} its bonus.{country}")
        blocks.append(provide(country.upper(), f"bonus.{country}", [c for c in nation.names if c in nation.provided[f"bonus.{country}"]]))
    for prerequisite, owners in nation.provided.items():
        if prerequisite.removeprefix("bonus.") not in nation.names and owners:
            blocks.append(provide(prerequisite.upper().replace(".", "-"), prerequisite, [c for c in nation.names if c in owners]))
    return "".join(blocks).rstrip("\n")


def sequence_files(image):
    """{sequence: filename} of one image in the mod's sequences."""
    result = {}
    for path in mod_files("Sequences"):
        node = miniyaml.parse(path.read_text()).get(image)
        if node:
            result.update({c.key: c.get("Filename").value for c in node.children if c.get("Filename")})
    return result


def starting_units():
    """Stock RA hands out jeeps and tanks the mod has retired: give the mod's starting armies instead."""
    squads = {}
    for path in mod_files("Rules"):
        for node in miniyaml.parse(path.read_text()).walk():
            if node.key in ("StartingUnits@lightallies", "StartingUnits@heavyallies"):
                squads[node.key.removeprefix("StartingUnits@").removesuffix("allies")] = node.get("SupportActors").value
    return "World:\n" + "".join(f"\tStartingUnits@{size}{side}:\n\t\tSupportActors: {actors}\n"
                                for size, actors in squads.items() for side in ("allies", "soviet"))


def lua(value):
    if isinstance(value, dict):
        return "{ " + ", ".join(f"[{lua(k)}] = {lua(v)}" for k, v in value.items()) + " }"
    if isinstance(value, (list, tuple)):
        return "{ " + ", ".join(lua(v) for v in value) + " }"
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return str(value).lower() if isinstance(value, bool) else str(value)


def national_tanks(names, ruleset):
    """{country: tank} where its heavy starting army differs from the shared one."""
    squads = [n for n in ruleset.resolve("world").children if n.key.startswith("StartingUnits@heavy") and n.get("SupportActors")]
    shared = {a.strip().lower() for n in squads if n.key == "StartingUnits@heavyallies"
              for a in n.get("SupportActors").value.split(",")}
    result = {}
    for country in names:
        for squad in squads:
            if country not in audit.items(squad.get("Factions")):
                continue
            own = [a.lower() for a in audit.items(squad.get("SupportActors")) if a.lower() not in shared]
            if own:
                result[country] = own[0]
    return result, sorted(a for a in shared if a.startswith("ez"))


def removable(tanks, ruleset):
    """The start spot's country swaps the starting tanks, so each kind must be able to vanish. EZMBT's heirs already can."""
    def heir(name):
        parents = [c.value.lower() for c in ruleset.actors.get(name, []) if trait(c.key) == "Inherits"]
        return name == "ezmbt" or any(heir(p) for p in parents)

    return "".join(f"{ruleset.names[t]}:\n\tInherits@EZREMOVE: ^EzRemovable\n" for t in sorted(set(tanks.values())) if not heir(t))


def producible(rules, dropped):
    """A stock bug: once Lua holds a player object, producing an actor without Buildable throws. Units that
    only a support power produces get an unbuildable one."""
    made = set()
    for _, actor in rules.playable():
        for child in actor.children:
            if trait(child.key) == "ProduceActorPower" and child.get("Actors"):
                made.update(a.strip().lower() for a in child.get("Actors").value.split(","))
    return "".join(f"{rules.names[a]}:\n\tBuildable:\n\t\tQueue: Vehicle\n\t\tPrerequisites: ~disabled\n"
                   for a in sorted(made - dropped) if not rules.resolve(a).get("Buildable"))


def drone_carriers(rules):
    launchers = {name: actor.get("LaunchDrone") for name, actor in rules.playable()}
    return {name: launch.get("Drone").value.lower() if launch.get("Drone") else "ezmicro"
            for name, launch in launchers.items() if launch}


def mod_data(names, titles, tanks, shared, converter, rules):
    """What ezd.lua needs to know about the mod, read from the resolved rules."""
    carriers, bandwidth, stealable = drone_carriers(rules), {}, {}
    footprints = {}
    for name, actor in rules.playable():
        building = actor.get("Building")
        if building:
            footprint = building.get("Footprint")
            footprints[name] = footprint.value.split() if footprint else ["x"]
        for child in actor.children:
            if trait(child.key) == "CyberBandwidth":
                amount = child.get("Amount")
                bandwidth[name] = {"amount": int(amount.value) if amount else 1}
        if actor.get("TemporaryOwnerManager") and any(
                t.get("TargetTypes") and "Drone" in t.get("TargetTypes").value
                for t in actor.children if trait(t.key) == "Targetable"):
            stealable[name] = True
    cyber = {action: {k: (v if k == "OrderName" else int(v.split("c")[0])) for k, v in fields.items()}
             for action, fields in converter.cyber.items()}
    data = {"Countries": names, "Names": titles,
            "Footprints": footprints, "Tanks": tanks, "SharedTanks": shared, "Carriers": carriers, "Bandwidth": bandwidth,
            "Stealable": stealable, "Cyber": cyber}
    return data


def build(names):
    palette, notes, missing = Sprites(), [], []
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        try:
            notes += build_map(name, palette)
        except Missing as problem:
            missing.append(f"{name}: {problem}")
    for note in dict.fromkeys(notes):
        print("note:", note)
    if missing:
        sys.exit("\n".join(f"NOT BUILT {m}" for m in missing))


class Sprites:
    """The mod's PNGs as SHP, each converted once for all maps."""

    def __init__(self):
        self.palette, self.done = shp.Converter(PALETTE), {}

    def get(self, png):
        if png not in self.done:
            self.done[png] = self.palette.convert(MOD / "bits" / png)
        return self.done[png]


def build_map(name, palette):
    local = map_rules(name)
    mod_texts = audit.mod_rules()
    known = {n.key.lower() for text in mod_texts for n in miniyaml.parse(text).children}
    # The map's changes to the mod's own actors count as the mod's. Its scenery is only in the package.
    changes = Node("", "", [n for n in local.children if n.key.lower() in known])
    mod_ruleset = audit.Ruleset([*mod_texts, miniyaml.dump(changes)])
    nation = Nation(name, mod_ruleset, local)

    converter = Converter()
    parsed = {f"ezd-{p.stem}.yaml": miniyaml.parse(p.read_text()) for p in mod_files("Rules")}
    parsed["ezd-map-local.yaml"] = local
    rule_files = {file: converter.rules(root) for file, root in parsed.items()}
    if converter.unknown:
        raise Missing("custom C# traits do not exist in stock RA; use stock traits, or teach build.py a replacement and "
                      f"add them to REPLACED: {'; '.join(sorted(converter.unknown))}")
    local.children = [n for n in local.children if n.children or n.key != "World"]
    overlay = {f"ezd-map-{file}": (OVERLAY / file).read_text() for file in ("rules.yaml", "cyber.yaml")}
    overlay["ezd-map-cyber.yaml"] = overlay["ezd-map-cyber.yaml"].replace("{countries}", country_rules(nation))
    weapons = {f"ezd-weapons-{p.stem}.yaml": p.read_text() for p in mod_files("Weapons")}
    weapons["ezd-weapons-map.yaml"] = (OVERLAY / "weapons.yaml").read_text()
    sequences = {f"ezd-seq-{p.stem}.yaml": p.read_text() for p in mod_files("Sequences")}
    speed = miniyaml.parse(overlay["ezd-map-rules.yaml"]).get("World").get("MapOptions").get("GameSpeed").value
    speeds = miniyaml.parse((ROOT / "engine/mods/ra/mod.yaml").read_text()).get("GameSpeeds").get("Speeds")
    tick = int(speeds.get(speed).get("Timestep").value)
    messages = {}
    for path in mod_files("FluentMessages"):
        messages.update(quicker(fluent(path.read_text()), tick))
    messages.update(fluent((OVERLAY / "map.ftl").read_text()))

    pruner = Pruner(mod_ruleset, nation, "\n".join(
        [*overlay.values(), (MOD / "maps" / name / "map.yaml").read_text().split("\nActors:")[1]]))
    pruner.choose(rule_files.values(), {n.key.lower() for text in audit.stock_rules() for n in miniyaml.parse(text).children},
                  drone_carriers(mod_ruleset))
    for root in rule_files.values():
        pruner.rules(root)
    # A cyber attack nobody here has needs no bandwidth hold either.
    for action in [a for a, fields in converter.cyber.items() if fields["OrderName"] in pruner.orders]:
        del converter.cyber[action]
        hold = f"\tExternalCondition@EZ-LOWBW-{action.upper()}:\n\t\tCondition: ez-lowbw-{action}\n"
        assert hold in overlay["ezd-map-cyber.yaml"]
        overlay["ezd-map-cyber.yaml"] = overlay["ezd-map-cyber.yaml"].replace(hold, "")

    converter.collect_grants(miniyaml.Node("", "", [n for r in rule_files.values() for n in r.children]))
    for text in overlay.values():
        converter.collect_grants(miniyaml.parse(text))
    for root in rule_files.values():
        converter.conditions_pass(root)

    tanks, shared = national_tanks(nation.names, mod_ruleset)
    data = mod_data(nation.names, country_names(nation, messages), tanks, shared, converter, mod_ruleset)
    for table in data.values():
        if isinstance(table, dict):
            for actor in pruner.dropped & set(table):
                del table[actor]
    made = "\n".join(text for text in [producible(mod_ruleset, pruner.dropped), removable(tanks, mod_ruleset)] if text)
    generated = [starting_units(), made,
                 "".join(f"ezcy.ghost.{action}:\n\tHiddenUnderShroud:\n\t\tAlwaysVisibleRelationships: Ally, Neutral, Enemy\n\t\tType: CenterPosition\n\tImmobile:\n\t\tOccupiesSpace: false\n" for action in data["Cyber"])]
    overlay.update({f"ezd-map-generated{i}.yaml": text for i, text in enumerate(generated)})

    defined = {n.key: n for text in weapons.values() for n in miniyaml.parse(text).children}

    def flies(name, seen=()):
        nodes = [n for text in weapons.values() for n in miniyaml.parse(text).children if n.key == name]
        return any(c.key == "Projectile" or (trait(c.key) == "Inherits" and c.value not in seen
                   and flies(c.value, (*seen, name))) for n in nodes for c in n.children)

    lost = sorted(w for w in converter.drone_weapons if w in defined and not flies(w))
    assert not lost, f"Drone carriers would fire nothing; give these a projectile in overlay/weapons.yaml: {lost}"

    rules = {file: miniyaml.dump(root) for file, root in rule_files.items()}
    rules.update(overlay)
    if pruner.dropped or pruner.powers:
        weapons = pruner.weapons(weapons, rules.values())
        sequences = pruner.sequences(sequences, [*rules.values(), *weapons.values()])
    # Each map downloads only the landmarks that stand on it.
    for file, text in sequences.items():
        drawn = miniyaml.parse(text)
        here = [n for n in drawn.children if not n.key.startswith("ezlm_")
                or re.search(rf"\b{n.key}\b", rules["ezd-map-local.yaml"])]
        if any(n.key.startswith("ezlm_") for n in drawn.children):
            sequences[file] = miniyaml.dump(Node("", "", here))

    package(name, rules, weapons, sequences, palette, messages, data, nation)
    if pruner.dropped:
        converter.notes.append(f"{name} leaves out, as nobody there can have them: {', '.join(sorted(pruner.dropped | pruner.orders))}")
    return converter.notes


def package(name, ordered, weapons, sequences, palette, messages, data, nation):
    world = terrain.Map(MOD / "maps" / name)
    world.convert()

    # Sprites: every PNG a sequence names, converted to SHP.
    wanted = sorted({png for text in sequences.values() for png in re.findall(r"[\w.-]+\.png", text)})
    absent = [png for png in wanted if not (MOD / "bits" / png).is_file()]
    if absent:
        raise Missing(f"sequences name pictures that are not in mods/ezd/bits: {', '.join(absent)}")
    sprites = {png[:-4] + ".shp": palette.get(png) for png in wanted}
    sequences = {file: re.sub(r"([\w.-]+)\.png\b", r"\1.shp", text) for file, text in sequences.items()}

    # The mod's homeland spawns: the n-th country owns the n-th start spot.
    spots = [(x, y) for kind, x, y in world.actors if kind == "mpspawn"]
    if nation.homelands and len(nation.homelands) != len(spots):
        raise Missing(f"{len(spots)} start spots but {len(nation.homelands)} homelands")
    homes = {f"{x},{y}": country for country, (x, y) in zip(nation.homelands, spots)}

    used = "\n".join([*ordered.values(), *weapons.values(), *sequences.values()])
    names_file = world.folder / "names.ftl"
    texts = dict(messages)
    if names_file.exists():
        texts.update(fluent(names_file.read_text()))
    tokens = {t.split(".")[0] for t in re.findall(r"[a-z][\w.-]*", used)}
    ftl = "\n".join(text for key, text in sorted(texts.items()) if key in tokens) + "\n"


    header = world.yaml.split("\nActors:")[0]
    header = header.replace("RequiresMod: ezd", "RequiresMod: ra")
    # The lobby is stock RA's, which knows none of the mod's own countries. The start spot picks the country, so
    # slots stay free to move between the spots and the lobby's country box is locked to "Any".
    header = re.sub(r"(?m)^\t\t(LockFaction|LockSpawn|Spawn): .*\n", "", header)
    header = re.sub(r"(?m)^(\t\tPlayable: True\n)\t\tFaction: \w+$", r"\1\t\tFaction: Random\n\t\tLockFaction: True", header)
    header = re.sub(r"(?m)^(\t\tFaction: )(\w+)$", lambda m: m[0] if m[2] in STOCK_FACTIONS else m[1] + "Random", header)
    lines = [header, "", "Actors:"]
    for i, (kind, x, y) in enumerate(world.actors):
        lines += [f"\tActor{i}: {kind}", "\t\tOwner: Neutral", f"\t\tLocation: {x},{y}"]
    lines += ["", f"Rules: {', '.join(ordered)}",
              "", f"Sequences: {', '.join(sequences)}",
              "", f"Weapons: {', '.join(weapons)}",
              "", "FluentMessages: ezd-text.ftl", ""]

    preview = io.BytesIO()
    labels.annotate(world.preview(), spots, nation.homelands).save(preview, "PNG")
    files = {"map.yaml": "\n".join(lines), "map.bin": world.map_bin(), "map.png": preview.getvalue(),
             "ezd-text.ftl": ftl, **ordered, **weapons, **sequences, **sprites}
    for wav in sorted(set(re.findall(r"\bez\w+\.wav\b", used))):
        files[wav] = (MOD / "audio" / wav).read_bytes()
    local_data = dict(data, Homes=homes, Width=world.width, Height=world.height)
    files["ezd-data.lua"] = "-- Generated by build.py from mods/ezd.\nEZD = " + lua(local_data) + "\n"
    for script in sorted(OVERLAY.glob("*.lua")):
        files[script.name] = script.read_text()

    target = OUT / f"ezd-{name}.oramap"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename, content in sorted(files.items()):
            # Fixed timestamps: the same input gives the same file.
            archive.writestr(zipfile.ZipInfo(filename, (2025, 1, 1, 0, 0, 0)), content, zipfile.ZIP_DEFLATED)
    (OUT / f"{name}.png").write_bytes(preview.getvalue())
    print(f"{target.relative_to(ROOT)}: {target.stat().st_size // 1024} KiB, {len(world.actors)} actors, "
          f"{len(sprites)} sprites")


if __name__ == "__main__":
    build(sys.argv[1:] or audit.maps())
