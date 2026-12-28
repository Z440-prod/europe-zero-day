#!/usr/bin/env python3
"""Refresh the arsenal reference or run mirrored equal-price duels in OpenRA."""
import argparse
from arena import terrain
import functools
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods/ezd"
MOUNTS = {"ezd": MOD, "ra": ROOT / "engine/mods/ra", "common": ROOT / "engine/mods/common"}
SHEET = ROOT / "docs/unit-stats.md"

# Same role, prices within 10%. Mirrors also catch failure to acquire targets or side bias.
PEERS = (("ezchallenger", "ezleopard"), ("ezpizarro", "ezcv90"),
         ("ezmbt", "ezmbt"), ("ezifv", "ezifv"))
RESULT_TICK = 1000
COUNTRIES = "england france germany italy spain poland ukraine russia turkey sweden usa china eu india japan brazil".split()


def parse(path):
    """Read the tab-indented MiniYaml subset used in the pinned actor and weapon rules."""
    root = []
    stack = [root]
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        content = line.partition("#")[0].rstrip()
        if not content:
            continue
        level = len(content) - len(content.lstrip("\t"))
        name, _, value = content.strip().partition(":")
        if level >= len(stack) or not name:
            raise ValueError(f"{path}:{line_no}: unexpected indentation or key")
        children = []
        stack[level].append((name, value.strip(), children))
        stack[level + 1:] = [children]
    return root


def merge(nodes):
    # Keep the first key's position across overrides. A removal followed by a new trait
    # starts a fresh definition, as in MiniYaml.MergePartial.
    positions = {}
    out = []
    for key, value, children in nodes:
        if key.startswith("-"):
            positions.pop(key[1:], None)
        elif key in positions:
            i = positions[key]
            _, old, siblings = out[i]
            out[i] = key, value or old, siblings + children
            continue
        else:
            positions[key] = len(out)
        out.append((key, value, children))
    return out


def files(section):
    entries = next(children for key, _, children in parse(MOD / "mod.yaml") if key == section)
    for entry, _, _ in entries:
        mount, path = entry.split("|")
        yield MOUNTS[mount] / path


def names():
    """Single-line English tooltip names from the installed rules and this mod."""
    titles = {}
    for path in files("FluentMessages"):
        for key, value in re.findall(r"^\s*([a-z0-9.-]+) =[ \t]*(.*)$", path.read_text(encoding="utf-8"), re.M):
            if key.startswith("."):
                key = parent + key
            else:
                parent = key
            titles[key] = value
    return titles


def rules(section):
    """Merge files in manifest order, then resolve trait inheritance and removals."""
    raw = [node for path in files(section) for node in parse(path)]
    tree = {key: children for key, _, children in merge(raw)}

    @functools.lru_cache(None)
    def actor(name):
        return resolve(tree[name], name)

    def resolve(nodes, owner):
        data = {}
        for key, value, children in merge(nodes):
            if key.split("@")[0] == "Inherits":
                additions = actor(value)
            elif key.startswith("-"):
                if key[1:] not in data:
                    raise ValueError(f"{owner}: cannot remove absent {key[1:]}")
                del data[key[1:]]
                continue
            else:
                additions = {key: (value, children)}
            for name, (val, nested) in additions.items():
                prev, old = data.get(name, ("", {}))
                if isinstance(nested, dict):
                    nested = [(k, v, c) for k, (v, c) in nested.items()]
                existing = [(k, v, c) for k, (v, c) in old.items()]
                if existing or nested:
                    # Resolved subtrees may still contain dictionaries at greater depths.
                    combined = expand(existing) + expand(nested)
                    data[name] = val or prev, resolve(combined, owner)
                else:
                    data[name] = val or prev, {}
        return data

    def expand(nodes):
        if isinstance(nodes, dict):
            nodes = [(k, v, c) for k, (v, c) in nodes.items()]
        return [(k, v, expand(c)) for k, v, c in nodes]

    return {name.lower(): actor(name) for name in tree if not name.startswith("^")}


def field(data, *path, default=""):
    for key in path:
        if key not in data:
            return default
        value, data = data[key]
    return value or default


def price(unit):
    return int(field(unit, "Valued", "Cost", default="0"))


def combat_stats(unit, weapons):
    attacks = []
    for trait, (_, arm) in unit.items():
        if trait.split("@")[0] != "Armament":
            continue
        name = field(arm, "Weapon")
        weapon = weapons[name.lower()]
        damage = [field(wh, "Damage") for kind, (_, wh) in weapon.items()
                  if kind.split("@")[0] == "Warhead" and field(wh, "Damage")]
        attacks.append("{} · {} · {}×{} / {}".format(
            name, field(weapon, "Range", default="0"), field(weapon, "Burst", default="1"),
            "+".join(damage) or "effect", field(weapon, "ReloadDelay", default="1")))
    return "<br>".join(attacks) or "—"


def sheet(actors, weapons):
    rows = []
    titles = names()
    for name, unit in actors.items():
        queue = field(unit, "Buildable", "Queue")
        prereqs = field(unit, "Buildable", "Prerequisites")
        if not queue or "~disabled" in prereqs or "Health" not in unit:
            continue
        if not any(t in unit for t in ("Mobile", "Aircraft", "Building")):
            continue
        speed = field(unit, "Mobile", "Speed") or field(unit, "Aircraft", "Speed", default="—")
        power = field(unit, "Power", "Amount", default="—")
        # A country's own unit asks for its bonus; one that two countries share rules out all the others.
        country = re.findall(r"~(?:bonus|tek)\.(\w+)", prereqs) or \
            [c for c in COUNTRIES if f"~!bonus.{c}" not in prereqs]
        key = field(unit, "Tooltip", "Name") or field(unit, "DisguiseTooltip", "Name")
        title = f"{titles[key]} (`{name}`)"
        rows.append((queue, title, ", ".join(country) if len(country) < 3 else "—", price(unit), field(unit, "Health", "HP"),
                     field(unit, "Armor", "Type", default="None"), speed, power, combat_stats(unit, weapons)))
    text = [
        "# Unit and structure reference", "",
        "Regenerate with `python3 tools/duel-test.py --write-stats`. These are base values from the",
        "active mod manifest and its pinned engine rules. Each row represents one queue entry",
        "with hit points, including scenario-only unlocks. Scripted payloads, disabled legacy",
        "units and research purchases are excluded.", "",
        "Speed is the base movement value before the shared 155% pace modifier. Prices, armour",
        "and weapons omit bonuses, upgrades, veterancy, terrain, and conditional modifiers.",
        "Range uses cells with 1,024 subunits per cell. Weapon entries give range, burst × raw",
        "damage per shot and reload in ticks at 25 ticks per second. Armour, splash, projectile",
        "travel, burst gaps and reload modifiers affect actual damage. Effect weapons can trigger",
        "secondary attacks. A dash in Country means no positive country prerequisite.", "",
        "Run `python3 tools/duel-test.py` in a built checkout for mirrored peer fights.",
        "The provisional limit is a 25 percentage point average remaining-health gap.",
        "Use `--max-gap 20` to tighten it. Any missing result or untouched pair fails.",
        "Dedicated counter matchups are covered separately by `tools/drone-test.py`.", "",
        "| Queue | Name (actor) | Country | Price | HP | Armour | Speed | Power | Weapon · range · burst × damage / reload |",
        "|---|---|---|---:|---:|---|---:|---:|---|"]
    text.extend("| " + " | ".join(map(str, row)) + " |" for row in sorted(rows))
    return "\n".join(text) + "\n"


def arena(folder, actors):
    # A flat, empty field removes resource, terrain and starting base effects.
    # Map-owned opponents share the same faction and are exempt from short-game defeat.
    width, height = 112, 32 + 24 * len(PEERS)
    terrain(folder, width, height)
    lines = ["MapFormat: 12", "RequiresMod: ezd", "Title: EZD balance trials",
             "Author: Europe Zero Day", "Tileset: TEMPERAT", f"MapSize: {width},{height}",
             f"Bounds: 1,1,{width - 2},{height - 2}", "Visibility: Lobby", "Categories: Conquest",
             "Players:"]
    for name, foe in [("Neutral", None), ("Creeps", "Multi0, Multi1"),
                      ("Multi0", "Creeps"), ("Multi1", "Creeps"), ("Blue", "Red"), ("Red", "Blue")]:
        player = name.startswith("Multi")
        lines += [f"\tPlayerReference@{name}:", f"\t\tName: {name}",
                  "\t\tPlayable: True" if player else "\t\tNonCombatant: True",
                  "\t\tFaction: Random" if player else "\t\tFaction: england",
                  f"\t\tEnemies: {foe}" if foe else "\t\tOwnsWorld: True"]
    lines.append("Actors:")
    for i, x in enumerate([12, width - 12]):
        lines += [f"\tstart{i}: mpspawn", "\t\tOwner: Neutral", f"\t\tLocation: {x},12"]
    attacks, rounds = [], []
    for i, (a, b) in enumerate(PEERS):
        pa, pb = price(actors[a]), price(actors[b])
        if not pa or abs(pa - pb) > 0.1 * max(pa, pb):
            raise ValueError(f"{a} and {b} no longer have similar costs. Choose a new peer pair.")
        fights = []
        for mirror in (0, 1):
            # Reverse army, actor creation order and map side for the second engagement.
            ids = [f"d{i}_{mirror}_{letter}" for letter in "ab"]
            for side, owner in enumerate(("Blue", "Red")):
                index = side ^ mirror
                x, y = 26 + 56 * mirror + 4 * side, 36 + 24 * i
                lines += [f"\t{ids[index]}: {(a, b)[index]}", f"\t\tOwner: {owner}",
                          f"\t\tLocation: {x},{y}", f"\t\tFacing: {768 if side == 0 else 256}"]
                attacks.append(f"{ids[index]}>{ids[1 - index]}")
            fights.append(ids)
        rounds.append(fights)
    lines.append("Rules: rules.yaml")
    (folder / "map.yaml").write_text("\n".join(lines) + "\n")
    watch = [n for fights in rounds for fight in fights for n in fight]
    (folder / "rules.yaml").write_text(
        "World:\n\tTestHarness:\n"
        f"\t\tAttacks: {', '.join(attacks)}\n\t\tWatch: {', '.join(watch)}\n"
        f"\t\tResultTick: {RESULT_TICK}\n\t\tExitTick: {RESULT_TICK + 10}\n")
    return rounds


def evaluate(log, rounds, gap, report=print):
    values = re.findall(r"^HARNESS result (\w+)=(\d+)\b", log, re.M)
    hp = {name: int(percent) for name, percent in values}
    expected = {unit for fights in rounds for pair in fights for unit in pair}
    if set(hp) != expected or len(values) != len(expected) or "HARNESS exit" not in log:
        raise ValueError(f"Incomplete or duplicate results. Missing {sorted(expected - set(hp))}")
    passed = True
    for (a, b), fights in zip(PEERS, rounds):
        results = [(hp[x], hp[y]) for x, y in fights]
        spread = abs(sum(x - y for x, y in results)) / len(results)
        finished = all(min(x, y) == 0 and max(x, y) < 100 for x, y in results)
        ok = finished and spread <= gap
        report(f"{'PASS' if ok else 'FAIL'} {a} vs {b}: {results}, gap {spread:g} pp"
               + ("" if finished else " (stalled or untouched)"))
        passed &= ok
    return passed


def self_test(folder, actors, rounds):
    """Test arena encoding and scoring on synthetic logs. No game is launched."""
    binary = (folder / "map.bin").read_bytes()
    version, width, height, offset, _, resources = struct.unpack_from("<BHHIII", binary)
    assert (version, offset, resources, len(binary)) == (2, 17, 17 + 3 * width * height, 17 + 5 * width * height)
    assert len(rounds) == len(PEERS) and all(len(r) == 2 for r in rounds)
    assert field(actors["ezchallenger"], "Armament", "Weapon") == "EzSmoothbore"
    assert "Buildable" in actors["ezmbt"] and "ClassicFacingBodyOrientation" not in actors["ezmbt"]

    def sample(x, y):
        return "".join(f"HARNESS result {left}={x}\nHARNESS result {right}={y}\n"
                       for fights in rounds for left, right in fights) + "HARNESS exit\n"

    assert evaluate(sample(25, 0), rounds, 25, report=lambda _: None)
    for result in ((26, 0), (0, 26), (100, 100), (1, 1), (100, 0)):
        assert not evaluate(sample(*result), rounds, 25, report=lambda _: None)
    try:
        evaluate(sample(0, 5).split("\n", 1)[1], rounds, 25)
    except ValueError:
        pass
    else:
        raise AssertionError("Missing result was accepted.")
    print("Arena and scoring checks passed on synthetic results. No game was launched.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write-stats", action="store_true", help="Regenerate docs/unit-stats.md offline.")
    mode.add_argument("--check-stats", action="store_true", help="Check for stale unit stats offline.")
    mode.add_argument("--self-test", action="store_true", help="Check map generation and scoring offline.")
    parser.add_argument("--max-gap", type=float, default=25, help="Maximum mirrored mean HP gap in percentage points.")
    args = parser.parse_args()
    if not 0 <= args.max_gap <= 100:
        parser.error("--max-gap must be from 0 to 100.")
    actors = rules("Rules")
    if args.write_stats or args.check_stats:
        table = sheet(actors, rules("Weapons"))
        if args.write_stats:
            SHEET.write_text(table, encoding="utf-8")
        elif SHEET.read_text(encoding="utf-8") != table:
            sys.exit("Unit stats are stale. Run python3 tools/duel-test.py --write-stats.")
        print(f"{SHEET.relative_to(ROOT)} matches the rule files.")
        return

    with tempfile.TemporaryDirectory(prefix="zz-test-duel-", dir=MOD / "maps") as path:
        folder = Path(path)
        rounds = arena(folder, actors)
        if args.self_test:
            self_test(folder, actors, rounds)
            return
        run = subprocess.run([ROOT / "tools/run-test.sh", folder.name, "250"], capture_output=True, text=True)
        if run.returncode:
            print(run.stdout, run.stderr, file=sys.stderr)
            sys.exit(run.returncode)
        if not evaluate(run.stdout, rounds, args.max_gap):
            sys.exit(1)


if __name__ == "__main__":
    main()
