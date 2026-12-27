#!/usr/bin/env python3
"""The map edition must offer what the mod offers: compare what can be built and which powers exist.

Usage: audit.py [MAP ...]. Merges stock RA rules with either the mod's or a package's, roughly as the
engine does, and fails if a package offers anything the mod does not (headquarters aside).
"""
import copy
import sys
import zipfile
from pathlib import Path

import miniyaml
from miniyaml import Node

HERE = Path(__file__).parent
ROOT = HERE.parent.parent


def stock_rules():
    manifest = miniyaml.parse((ROOT / "engine/mods/ra/mod.yaml").read_text()).get("Rules")
    return [(ROOT / "engine/mods/ra" / c.key.split("|")[1]).read_text() for c in manifest.children]


def mod_rules():
    manifest = miniyaml.parse((ROOT / "mods/ezd/mod.yaml").read_text()).get("Rules")
    return stock_rules() + [(ROOT / "mods/ezd" / c.key.split("|")[1]).read_text()
                            for c in manifest.children if c.key.startswith("ezd|")]


def package_rules(name):
    with zipfile.ZipFile(ROOT / "dist" / "mapedition" / f"ezd-{name}.oramap") as archive:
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


def audit(name, mod):
    package = Ruleset(package_rules(name))
    ours, theirs = package.buildable(), mod.buildable()
    extra = sorted(a for a in ours - theirs if not a.startswith("ezhq."))
    missing = sorted(theirs - ours)
    print(f"== {name}: {len(ours)} buildable, {len(package.powers())} powers")
    print("  only in the edition (besides HQs):", extra or "nothing")
    print("  only in the mod:", ", ".join(missing) or "nothing")
    print("  powers:", ", ".join(sorted(package.powers())))
    print("  mod powers not carried over:", ", ".join(sorted(set(mod.powers()) - set(package.powers()))) or "none")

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
    return bool(extra or retired)


if __name__ == "__main__":
    mod_ruleset = Ruleset(mod_rules())
    sys.exit(any([audit(n, mod_ruleset) for n in sys.argv[1:] or ["europe", "central-europe"]]))
