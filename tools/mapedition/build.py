#!/usr/bin/env python3
"""Pack the map-only edition: one .oramap per map that plays on stock OpenRA Red Alert.

Usage: build.py [MAP ...]   (default: europe central-europe)

Everything is read from mods/ezd at run time, so rerun after changing the mod. Map-only rules that
cannot be derived live in overlay/. Output goes to dist/mapedition/. See README.md.
"""
import io
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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

# Commander ranks do not exist in stock RA: buildings stand in for them. A later rank still replaces the
# earlier power ("!ez.rank3"), so the commander keeps one slot: precision, then gun run, then elite drop.
RANKS = {"ez.rank1": "dome", "ez.rank2": "dome", "ez.rank3": "atek", "ez.rank4": "atek", "ez.rank5": "ezhvcms"}
# Conditions the mod's C# grants that should count as permanently true.
ALWAYS = {"ez-call"}
STOCK_TERRAIN = {"Beach", "Bridge", "Clear", "Gems", "Ore", "River", "Road", "Rock", "Rough", "Tree", "Wall", "Water"}
TERRAIN_LISTS = {"TerrainTypes", "AllowedTerrainTypes", "LandableTerrainTypes"}
# An actor carrying one of these is a cyber-warfare item with nothing left to do.
HOLLOW = {"CyberPower", "CyberCommand", "CyberUpgradeHost", "CyberUpgrade", "CyberDecoy"}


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


def countries():
    result = []
    for path in mod_files("Rules"):
        result += [n.key.split("@")[1] for n in miniyaml.parse(path.read_text()).walk()
                   if n.key.startswith("Faction@") and n.key != "Faction@random"]
    return list(dict.fromkeys(result))


def simplify(expr, dead):
    """Replace never-granted conditions by false (and ALWAYS by true). Returns True, False or a string."""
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
        if token in ALWAYS:
            return True
        return False if token in dead else token

    return either()


class Converter:
    def __init__(self):
        self.custom = custom_traits()
        self.conditions = set()  # granted only by traits we drop
        self.granted = set()
        self.cyber = set()  # lower-cased actors whose job was cyber warfare
        self.hollow = {}  # actors to make unbuildable, {lower-cased: as written}
        self.powers = []  # stock support powers rescued from hollow actors
        self.drone_weapons = set()
        self.notes = []

    def lose(self, node):
        for field in node.children:
            if field.key.endswith("Condition") and field.key not in ("RequiresCondition", "PauseOnCondition"):
                self.conditions.add(field.value)

    def prerequisites(self, value):
        parts = []
        for part in (p.strip() for p in value.split(",")):
            bare = part.lstrip("~!")
            if bare in RANKS:
                part = part.replace(bare, RANKS[bare])
            if part and part not in parts:
                parts.append(part)
        return ", ".join(parts)

    def traits(self, actor, node):
        kept = []
        keys = {trait(c.key) for c in node.children}
        if actor in self.cyber:
            self.powers += [c for c in node.children
                            if re.fullmatch(r"(?!Cyber)\w+Power", trait(c.key)) and not c.key.startswith("-")]
        if "LaunchDrone" in keys:
            self.drone_weapons.update(n.value for c in node.children if trait(c.key) == "Armament"
                                      for n in c.children if n.key == "Weapon")
        for child in node.children:
            name = trait(child.key)
            if name in self.custom:
                self.lose(child)
                continue
            if actor in ("^baseworld", "world") and name in ("Faction", "StartingUnits", "MapStartingLocations"):
                continue
            # Countries come from HQ buildings, not from the lobby faction.
            if actor == "player" and name == "ProvidesPrerequisite" and child.get("Factions"):
                continue
            if child.key.startswith("PaletteFromFile@terrain"):
                continue
            if name == "Buildable":
                wanted = child.get("Prerequisites")
                if wanted and any(p.strip().lstrip("~!") in RANKS for p in wanted.value.split(",")):
                    self.hollow[actor] = node.key
            for field in [child, *child.walk()]:
                if field.key == "Prerequisites":
                    field.value = self.prerequisites(field.value)
                elif field.key in TERRAIN_LISTS:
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
        node.children = kept

    def scan(self, root):
        for node in root.children:
            if {trait(c.key) for c in node.children} & HOLLOW:
                self.cyber.add(node.key.lower())
                self.hollow[node.key.lower()] = node.key

    def rules(self, root):
        for node in root.children:
            self.traits(node.key.lower(), node)
        return root

    def conditions_pass(self, root):
        dead = (self.conditions - self.granted) | ALWAYS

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


def hq(country):
    return f"ezhq.{country}"


def unit_cameo(actors, country):
    """Cameo file of the first unit only that country builds."""
    for actor in actors:
        buildable = actor.get("Buildable")
        wanted = buildable and buildable.get("Prerequisites")
        if wanted and re.search(rf"~bonus\.{country}\b", wanted.value):
            icon = sequence_files(actor.key.lower()).get("icon")
            if icon:
                return icon
    return None


def hq_content(names, factories, actors, messages):
    """Rules, sequences and fluent of one headquarters per country, plus their cameo files."""
    flags = Image.open(MOD / "uibits" / "ezflags.png").convert("RGBA")
    order = names + ["random"]
    national = {}
    for power in factories:
        wanted, icon = power.get("Prerequisites"), power.get("Icon")
        match = wanted and re.search(r"~bonus\.(\w+)", wanted.value)
        if match and icon:
            national[match[1]] = icon.value
    cameos = sequence_files("eznational")
    rules, sequences, texts, files = [], [], [], {}
    template = (OVERLAY / "hq.yaml").read_text()
    for i, country in enumerate(names):
        rules.append(template.replace("{actor}", hq(country)).replace("{country}", country)
                     .replace("{order}", str(5 + i)).replace("{id}", country))
        picture = cameos.get(national.get(country)) or unit_cameo(actors, country)
        icon = (Image.open(MOD / "bits" / picture).convert("RGBA") if picture
                else Image.new("RGBA", (64, 48), (40, 44, 52, 255)))
        draw = ImageDraw.Draw(icon)
        draw.rectangle((0, 37, 63, 47), fill=(12, 12, 12, 255))
        label = f"{'UK' if country == 'england' else country.upper()} HQ"
        font = ImageFont.load_default()
        draw.text((32 - draw.textlength(label, font) / 2, 37), label, font=font, fill=(240, 232, 200, 255))
        icon.alpha_composite(flags.crop((0, order.index(country) * 16, 30, order.index(country) * 16 + 15)), (2, 2))
        files[f"ezhq-{country}-icon.shp"] = icon
        sequences.append(f"{hq(country)}:\n\tInherits: fcom\n\ticon:\n\t\tFilename: ezhq-{country}-icon.shp\n")
        description = messages.get(f"country-{country}-description", "").split("\n")[2:]
        if country not in national:
            # The last line names the national power, and this one is a cyber power.
            description = description[:-1]
        title = messages.get(f"country-{country}-name", f"= {country.title()}").split("=", 1)[1].strip()
        texts.append(f"actor-ezhq-{country} =\n    .name = {title} HQ\n    .description =\n"
                     + "\n".join(["        One headquarters per player."]
                                 + ["        " + line.strip() for line in description]))
    return "\n".join(rules), "\n".join(sequences), "\n\n".join(texts) + "\n", files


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


def bot_rules(names):
    lines = ["Player:"]
    for plan in ("rush", "normal", "turtle", "naval"):
        lines += [f"\tBaseBuilderBotModule@{plan}:", "\t\tBuildingLimits:"]
        lines += [f"\t\t\t{hq(c)}: 1" for c in names] + ["\t\t\tezhub: 1", "\t\t\tatek: 1"]
        lines += ["\t\tBuildingFractions:"]
        lines += [f"\t\t\t{hq(c)}: 3" for c in names] + ["\t\t\tezhub: 5", "\t\t\tatek: 2", "\t\t\tafld: 3"]
    return "\n".join(lines) + "\n"


def build(names):
    converter = Converter()
    parsed = {f"ezd-{p.stem}.yaml": miniyaml.parse(p.read_text()) for p in mod_files("Rules")}
    for root in parsed.values():
        converter.scan(root)
    rule_files = {name: converter.rules(root) for name, root in parsed.items()}
    overlay = {f"ezd-map-{p.name}": p.read_text() for p in sorted(OVERLAY.glob("rules*.yaml"))}
    weapons = {f"ezd-weapons-{p.stem}.yaml": p.read_text() for p in mod_files("Weapons")}
    weapons["ezd-weapons-map.yaml"] = (OVERLAY / "weapons.yaml").read_text()
    sequences = {f"ezd-seq-{p.stem}.yaml": p.read_text() for p in mod_files("Sequences")}
    messages = {}
    for path in mod_files("FluentMessages"):
        messages.update(fluent(path.read_text()))
    messages.update(fluent((OVERLAY / "map.ftl").read_text()))

    converter.collect_grants(miniyaml.Node("", "", [n for r in rule_files.values() for n in r.children]))
    for text in overlay.values():
        converter.collect_grants(miniyaml.parse(text))
    for root in rule_files.values():
        converter.conditions_pass(root)

    countries_ = countries()
    powers = [n for r in rule_files.values() for actor in r.children for n in actor.children
              if trait(n.key).endswith("Power") and n.get("Prerequisites")]
    actors = [a for r in rule_files.values() for a in r.children]
    hq_rules, hq_sequences, hq_text, cameos = hq_content(countries_, powers, actors, messages)
    messages.update(fluent(hq_text))
    generated = [hq_rules, bot_rules(countries_), starting_units()]
    if converter.powers:
        # The construction yard cannot be switched off.
        for power in converter.powers:
            pause = power.get("PauseOnCondition")
            if pause:
                pause.value = "build-incomplete"
        converter.conditions_pass(Node("", "", [Node("FACT", "", converter.powers)]))
        generated.append(miniyaml.dump(Node("", "", [Node("FACT", "", converter.powers)])))
    generated.append("".join(f"{actor}:\n\tBuildable:\n\t\tPrerequisites: ~disabled\n"
                             for _, actor in sorted(converter.hollow.items())))
    overlay.update({f"ezd-map-generated{i}.yaml": text for i, text in enumerate(generated)})
    sequences["ezd-seq-hq.yaml"] = hq_sequences

    defined = {n.key: n for text in weapons.values() for n in miniyaml.parse(text).children}

    def flies(name, seen=()):
        nodes = [n for text in weapons.values() for n in miniyaml.parse(text).children if n.key == name]
        return any(c.key == "Projectile" or (trait(c.key) == "Inherits" and c.value not in seen
                   and flies(c.value, (*seen, name))) for n in nodes for c in n.children)

    lost = sorted(w for w in converter.drone_weapons if w in defined and not flies(w))
    assert not lost, f"Drone carriers would fire nothing; give these a projectile in overlay/weapons.yaml: {lost}"

    # Sprites: every PNG a sequence names, converted to SHP.
    palette = shp.Converter(PALETTE)
    sprites = {name: palette.indexed(image) for name, image in cameos.items()}
    for name, text in sequences.items():
        for png in set(re.findall(r"[\w.-]+\.png", text)):
            target = png[:-4] + ".shp"
            sprites[target] = palette.convert(MOD / "bits" / png)
        sequences[name] = re.sub(r"([\w.-]+)\.png\b", r"\1.shp", text)

    rules = {name: miniyaml.dump(root) for name, root in rule_files.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        package(name, rules, overlay, weapons, sequences, sprites, messages)
    print(f"disabled: {', '.join(sorted(converter.hollow))}")
    print(f"powers moved to the construction yard: {[p.key for p in converter.powers]}")
    for note in converter.notes:
        print("note:", note)


def package(name, rules, overlay, weapons, sequences, sprites, messages):
    world = terrain.Map(MOD / "maps" / name)
    world.convert()

    local = miniyaml.parse((world.folder / "rules.yaml").read_text())
    local.children = [n for n in local.children if n.key != "World"]
    ordered = dict(rules)
    ordered["ezd-map-local.yaml"] = miniyaml.dump(local)
    ordered.update(overlay)

    used = "\n".join([*ordered.values(), *weapons.values(), *sequences.values()])
    names_file = world.folder / "names.ftl"
    texts = dict(messages)
    if names_file.exists():
        texts.update(fluent(names_file.read_text()))
    tokens = {t.split(".")[0] for t in re.findall(r"[a-z][\w.-]*", used)}
    ftl = "\n".join(text for key, text in sorted(texts.items()) if key in tokens) + "\n"

    header = world.yaml.split("\nActors:")[0]
    header = header.replace("RequiresMod: ezd", "RequiresMod: ra")
    header = re.sub(r"(?m)^(Title: .*)$", r"\1 (map edition)", header)
    lines = [header, "", "Actors:"]
    for i, (kind, x, y) in enumerate(world.actors):
        lines += [f"\tActor{i}: {kind}", "\t\tOwner: Neutral", f"\t\tLocation: {x},{y}"]
    lines += ["", f"Rules: {', '.join(ordered)}",
              "", f"Sequences: {', '.join(sequences)}",
              "", f"Weapons: {', '.join(weapons)}",
              "", "FluentMessages: ezd-text.ftl", ""]

    preview = io.BytesIO()
    world.preview().save(preview, "PNG")
    files = {"map.yaml": "\n".join(lines), "map.bin": world.map_bin(), "map.png": preview.getvalue(),
             "ezd-text.ftl": ftl, **ordered, **weapons, **sequences, **sprites}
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
    build(sys.argv[1:] or ["europe", "central-europe"])
