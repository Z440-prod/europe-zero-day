#!/usr/bin/env python3
"""Equal-cost fights across the Europe Zero Day roster, many battles per map.

  tools/balance-test.py --static            cost, build and prerequisite checks (no game)
  tools/balance-test.py --list              show the battles and army sizes (no game)
  tools/balance-test.py [--only REGEX]      run the battles in OpenRA and print the table

Every battle is fought twice with the sides swapped. A side attack-moves unless its armed
units are buildings or it is marked as holding. In a "shore" battle the ships' half of the
arena is water and the other half land. "left" is the share of an army's value that
is still standing at the end, weighted by remaining health. Set GAMELOCK to take the shared
game lock around every launch."""
import argparse
import concurrent.futures
import importlib.util
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods/ezd"
_spec = importlib.util.spec_from_file_location("duel", ROOT / "tools/duel-test.py")
duel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(duel)

COUNTRIES = "england france germany italy spain poland ukraine russia turkey sweden usa china eu india japan brazil".split()
COLUMNS, ROWS, CELL_W, CELL_H = 5, 6, 48, 40
PER_MAP = COLUMNS * ROWS
RESULT_TICK = 2000
BUDGET = 4200

# Family -> (shared unit, national replacements, common opponents). Each member meets the same opponents.
FAMILIES = {
    "tank": ("ezmbt", ("ezchallenger", "ezleopard", "ezcentauro", "ezabrams", "ez99a", "ezarjun", "eztype10"), ("ezmbt", "e3", "ezifv", "arty", "gun")),
    "ifv": ("ezifv", ("ezpizarro", "ezborsuk", "ezcv90", "ezguarani"), ("ezifv", "e3", "ezmbt", "e1")),
    "artillery": ("arty", ("ezcaesar", "ezkrab"), ("e3", "gun", "ezmbt", "ezifv")),
    "flak": ("ftrk", ("ezskyranger",), ("heli", "ezloiter", "e1")),
    "rocket": ("ezhvmlrs", ("eztos", "ezbrahmos"), ("e1", "ezmbt", "gun")),
    "carrier": ("ezswarm", ("ezfpvtruck", "ezlancet", "ezwingswarm"), ("ezmbt", "e3", "ezmbt+ftrk")),
    "helicopter": ("heli", ("ezmangusta", "ezatak", "eztucano"), ("ezmbt", "ftrk", "sam")),
    "uav": ("ezstrike", ("eztb2", "ezreaper"), ("ezmbt", "ftrk")),
    "jet": ("ezhvfighter", ("ezrafale", "ezgripen"), ("ezmbt", "sam", "heli")),
    "laser": ("ezlaser", ("ezdragonfire",), ("ezfpv", "ezloiter", "ezswarm")),
    "seadrone": ("ezsea", ("ezmagura",), ("dd",)),
    "destroyer": ("dd", ("ezaegis",), ("dd", "ss", "ezsea", "heli", "ca")),
    "submarine": ("ss", ("ezs80",), ("dd",)),
}

# Counters, price-class neighbours and drones against their counters. (first, second, options)
DUELS = [
    # variants head to head
    ("ezchallenger", "ezleopard"), ("ezchallenger", "ezcentauro"), ("ezleopard", "ezcentauro"),
    ("ezpizarro", "ezcv90"), ("ezpizarro", "ezborsuk"), ("ezcv90", "ezborsuk"),
    ("ezcaesar", "ezkrab", {"gap": 16}), ("ezrafale", "ezgripen"), ("ezmangusta", "ezatak"),
    ("ezabrams", "ez99a"), ("ezabrams", "ezarjun"), ("ezabrams", "eztype10"), ("ez99a", "ezarjun"),
    ("ez99a", "eztype10"), ("ezarjun", "eztype10"), ("ezabrams", "ezleopard"), ("ezabrams", "ezchallenger"),
    ("ezguarani", "ezborsuk"), ("ezguarani", "ezcv90"), ("ezreaper", "eztb2", {"gap": 16}),
    # infantry
    ("e1", "e3"), ("ezsniper", "e1"), ("ezsniper", "e3"), ("e7", "e1"),
    ("ftrk", "e1"), ("e1", "arty"), ("e1", "ezifv"),
    # vehicles and price classes
    ("ezmbt", "ftrk"), ("ezifv", "ftrk"), ("ezhvmlrs", "arty", {"gap": 16}), ("eztos", "e3"),
    # air
    ("e3", "heli"), ("ftrk", "heli"), ("sam", "heli"), ("ezskyranger", "heli"),
    ("heli", "ezifv"), ("ezhvfighter", "heli"), ("sam", "ezhvfighter"), ("sam", "ezstrike"),
    ("sam", "eztucano"), ("sam", "ezreaper"), ("eztucano", "ezifv"), ("eztucano", "e1"), ("ezhvfighter", "eztucano"),
    ("eztucano", "heli"),
    # static ground defences against attackers
    ("gun", "ezmbt"), ("gun", "ezifv"), ("gun", "e1"), ("gun", "e3"), ("gun", "ezcentauro"), ("gun", "ezfpv"),
    # drones and their counters
    ("ezfpv", "ezmbt"), ("ezfpv", "ezmbt+ftrk"), ("ezfpv", "ezmbt+mrj"), ("ezfpv", "ezmbt+ezlaser"),
    ("ezfpv", "ezmbt+ezdragonfire"), ("ezfpv", "e1"), ("ezfpv", "ezifv"),
    ("ezloiter", "ezmbt"), ("ezloiter", "ezmbt+ftrk"), ("ezloiter", "ezmbt+mrj"), ("ezloiter", "ezmbt+ezlaser"),
    ("ezloiter", "ezmbt+ezskyranger"), ("ezloiter", "ezhvmlrs"),
    ("ezswarm", "ezmbt+mrj"), ("ezswarm", "ezmbt+ezlaser"), ("ezfpvtruck", "ezmbt+mrj"), ("ezlancet", "ezmbt+mrj"),
    ("ezwingswarm", "ezmbt+mrj"), ("ezwingswarm", "ezmbt+ezlaser"), ("ezbrahmos", "ezmbt+mrj"),
    ("ezstrike", "ezmbt+ftrk"), ("ezstrike", "ezmbt+ezlaser"), ("ezstrike", "ezmbt+mrj"),
    ("ezfpv", "ezhvmlrs"), ("ezfpv", "arty"),
    # carriers with room to work, and attacks on a fixed gun
    ("ezswarm", "ezmbt", {"gap": 24}), ("ezfpvtruck", "ezmbt", {"gap": 24}), ("ezlancet", "ezmbt", {"gap": 24}),
    ("ezmbt", "e1"),
]
# National tech centre units, each against what it should beat, equal and lose to.
ELITE_TANKS = ("ezleclerc", "ezpanther", "ezariete", "ezleo2e", "ezk2", "ezarmata", "ezstrv122")
SOLDIERS = ("ezmarine", "ezlegion", "ezpzgren", "ezbersag", "ezmortar", "ezgrom", "ezstugna", "ezflamer", "ezberet", "ezranger")
GROUND_DEFENCES = ("ezfortgun", "ezrailgun", "ezrapid76", "ezmortarbunker", "ezfpvnest", "ezpantsir", "ezkorkut", "ezrbs15")
AIR_DEFENCES = ("ezskysabre", "ezpilica", "ezrapid76", "ezpantsir", "ezkorkut")
DUELS += [(a, b) for a in ELITE_TANKS for b in ("ezmbt", "e3")]
DUELS += [(a, b) for i, a in enumerate(ELITE_TANKS) for b in ELITE_TANKS[i + 1:]]
DUELS += [(a, b) for a in SOLDIERS for b in ("e1", "e3", "ezmbt")]
DUELS += [(a, b) for a in GROUND_DEFENCES for b in ("ezmbt", "e1")]
DUELS += [(a, b) for a in AIR_DEFENCES for b in ("heli", "ezhvfighter", "ezloiter")]
DUELS += [("ezapache", b) for b in ("ezmbt", "ftrk", "sam", "ezifv")] + [("ezapache", "ezkizilelma")]
DUELS += [("ezkizilelma", b) for b in ("ezmbt", "ftrk", "sam", "heli", "ezhvfighter", "ezmbt+mrj")]
DUELS += [("ezneptune", b, {"gap": 20}) for b in ("ezmbt", "gun")]
DUELS += [("ezfpvnest", "ezmbt+mrj"), ("ezarmata", "ezstugna"), ("ezarmata", "ezfpv"), ("ezk2", "heli"), ("ezk2", "ezfpv")]
# Base buildings, as targets for a siege from the sea.
BUILDINGS = ("powr",)
DEFENCES = {"gun", "sam", "ezlaser", "ezdragonfire", "tsla", *BUILDINGS, *GROUND_DEFENCES, *AIR_DEFENCES}
SHIPS = {"ezsea", "ezmagura", "ss", "ezs80", "dd", "ezaegis", "ca", "lst"}

# Naval fights on open water.
DUELS += [(s, c) for s in ("ss", "ezs80") for c in ("ca", "dd", "ezaegis")]
DUELS += [("dd", "ca", {"gap": 24}), ("ezaegis", "ca", {"gap": 24}), ("ss", "ca", {"gap": 24}),
          ("ezsea", "ca"), ("ezmagura", "ca"), ("ezsea", "ss"), ("ezaegis", "dd")]
# Ships against a shore. (ship, land side, gap)
SHORE = [(s, t) for s in ("dd", "ezaegis", "ca")
         for t in ("ezmbt", "e3", "ezifv", "arty", "gun", "powr", "heli", "ezfpv", "ezloiter")]
SHORE += [("dd", t) for t in ("tsla", "ezcaesar", "ezkrab", "ezhvmlrs", "ezfortgun", "ezrbs15", "ezneptune", "ezrapid76")]
SHORE += [("ca", t, 24) for t in ("tsla", "ezcaesar", "ezkrab", "ezhvmlrs", "eztos", "ezbrahmos",
                                  "ezrailgun", "ezfortgun", "ezrbs15", "ezneptune", "ezhvfighter", "ezstrike")]
# Support units that only shield the side they are added to.
HOLD = {"mrj"}
# Countries whose passive bonus changes a unit's own combat numbers.
UNIT_BONUS = {"germany": "vehicles take 88%", "italy": "ships 85% price", "turkey": "aircraft 112% damage",
              "usa": "aircraft take 88%", "brazil": "ground units 110% speed", "japan": "defences 88% reload"}


class Battle:
    def __init__(self, label, left, right, gap=14, shore=False):
        self.label, self.sides, self.gap, self.shore = label, (left, right), gap, shore
        self.water = any(a in SHIPS for side in self.sides for a, _ in side)


def army(actors, spec, other):
    """Army sizes with nearly equal total price. A '+x' escort is one unit, two if cheap, within the budget."""
    def parts(text):
        main, *escort = text.split("+")
        return main, [(e, 2 if duel.price(actors[e]) <= 700 else 1) for e in escort]

    (a, ea), (b, eb) = parts(spec), parts(other)
    ca, cb = duel.price(actors[a]), duel.price(actors[b])
    xa = sum(duel.price(actors[n]) * c for n, c in ea)
    xb = sum(duel.price(actors[n]) * c for n, c in eb)
    best = None
    for na in range(1, 29):
        for nb in range(1, 29):
            va, vb = na * ca + xa, nb * cb + xb
            score = (abs(va - vb) / max(va, vb), abs((va + vb) / 2 - BUDGET) / BUDGET)
            # Price match within 6% is good enough; then stay close to the budget.
            score = (max(0, score[0] - 0.06), score[1], score[0])
            if best is None or score < best[0]:
                best = score, na, nb
    _, na, nb = best
    return [(a, na)] + ea, [(b, nb)] + eb


def battles(actors):
    out = []
    for family, (shared, variants, opponents) in FAMILIES.items():
        for opponent in opponents:
            for unit in (shared, *variants):
                left, right = army(actors, unit, opponent)
                gap = 16 if family in ("artillery", "rocket") else 14
                out.append(Battle(f"{family}: {unit} vs {opponent}", left, right, gap))
    for entry in DUELS:
        a, b, *options = entry
        out.append(Battle(f"duel: {a} vs {b}", *army(actors, a, b), **(options[0] if options else {})))
    for a, b, *gap in SHORE:
        out.append(Battle(f"shore: {a} vs {b}", *army(actors, a, b), gap[0] if gap else 16, shore=True))
    return out


def value(actors, side):
    return sum(duel.price(actors[a]) * n for a, n in side)


def write_map(folder, actors, chunk, bonus, mirror, extra=("", "")):
    """A grid of isolated arenas. Each side has an unkillable camera, so long-range units have a spotter."""
    width, height = COLUMNS * CELL_W + 2, ROWS * CELL_H + 20
    water = set()
    lines = ["MapFormat: 12", "RequiresMod: ezd", "Title: TEST balance", "Author: Europe Zero Day",
             "Tileset: TEMPERAT", f"MapSize: {width},{height}", f"Bounds: 1,1,{width - 2},{height - 2}",
             "Visibility: Lobby", "Categories: Conquest", "Players:"]
    owners = sorted({bonus, "england"})
    sides = [f"{colour}-{faction}" for colour in ("Blue", "Red") for faction in owners]
    lines += ["\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True", "\t\tNonCombatant: True",
              "\t\tFaction: england"]
    for name in ("Creeps", "Multi0", "Multi1", *sides):
        colour = name.split("-")[0]
        lines += [f"\tPlayerReference@{name}:", f"\t\tName: {name}"]
        if name.startswith("Multi"):
            lines += ["\t\tPlayable: True", "\t\tFaction: Random", "\t\tEnemies: Creeps"]
            continue
        foe = "Multi0, Multi1" if name == "Creeps" else ", ".join(s for s in sides if not s.startswith(colour))
        lines += ["\t\tNonCombatant: True", f"\t\tFaction: {name.split('-')[1] if '-' in name else 'england'}",
                  f"\t\tEnemies: {foe}"]
    lines.append("Actors:")
    for i, x in enumerate((4, width - 5)):
        lines += [f"\tstart{i}: mpspawn", "\t\tOwner: Neutral", f"\t\tLocation: {x},{height - 4}"]

    def place(name, kind, owner, x, y, facing=None):
        lines.extend([f"\t{name}: {kind}", f"\t\tOwner: {owner}", f"\t\tLocation: {x},{y}"])
        if facing is not None:
            lines.append(f"\t\tFacing: {facing}")

    # Power for the defences, far from every arena.
    for s, owner in enumerate(sides):
        for i in range(8):
            place(f"power{s}_{i}", "eznuclear", owner, 10 + 5 * i + 55 * s, height - 9)

    moves, fights = [], []
    for index, battle in enumerate(chunk):
        col, row = index % COLUMNS, index // COLUMNS
        cx, cy = 1 + col * CELL_W + CELL_W // 2, 1 + row * CELL_H + CELL_H // 2
        if battle.shore:
            # The first side is the fleet. Its half is water, from one cell past the middle.
            seaward = -1 if mirror == 0 else 1
            water.update((cx + seaward * x, y) for x in range(1, 21) for y in range(cy - 12, cy + 13))
        elif battle.water:
            water.update((x, y) for x in range(cx - 20, cx + 21) for y in range(cy - 12, cy + 13))
        groups = []
        for s, side in enumerate(battle.sides):
            position = s ^ mirror
            direction = -1 if position == 0 else 1
            units = [kind for kind, count in side for _ in range(count)]
            faction = bonus if s == 0 else "england"
            owner = f"{('Blue', 'Red')[position]}-{faction}"
            names = []
            buildings = [u for u in units if u in DEFENCES]
            mobile = [u for u in units if u not in DEFENCES]
            front = cx + direction * (battle.gap // 2)
            for i, kind in enumerate(mobile):
                name = f"b{index}_{s}_{len(names)}"
                x, y = front + direction * 2 * (i // 7), cy + (i % 7 - min(len(mobile), 7) // 2)
                place(name, kind, owner, x, y, 256 if position == 1 else 768)
                names.append((name, kind))
                # A holding side keeps its ground: defences with an escort, and support units.
                if not buildings and kind not in HOLD:
                    goal = cx - direction * (battle.gap // 2)
                    if battle.shore:
                        # A path into the other terrain fails, so each side goes to its own edge of the shore.
                        goal = cx + (-1 if mirror == 0 else 1) * (s == 0)
                    moves.append(f"{name}>{goal}|{cy}")
            for i, kind in enumerate(buildings):
                name = f"b{index}_{s}_{len(names)}"
                # On a shore, buildings stand near the water so that both sides can reach.
                place(name, kind, owner, (cx + direction * 4 if battle.shore else front - direction) + direction * 3 * (i // 5),
                      cy + 3 * (i % 5) - 3 * (min(len(buildings), 5) // 2))
                names.append((name, kind))
            place(f"cam{index}_{s}", "camera", owner, cx, cy)
            groups.append(names)
        fights.append(groups)
    lines.append("Rules: rules.yaml")
    if extra[1]:
        lines.append("Weapons: weapons.yaml")
    folder.mkdir()
    (folder / "map.yaml").write_text("\n".join(lines) + "\n")
    size = width * height
    header = struct.pack("<BHHIII", 2, width, height, 17, 0, 17 + 3 * size)
    tiles = b"".join(struct.pack("<HB", 1 if (x, y) in water else 255, 0) for x in range(width) for y in range(height))
    (folder / "map.bin").write_bytes(header + tiles + bytes(2 * size))
    watch = [name for groups in fights for group in groups for name, _ in group]
    (folder / "rules.yaml").write_text(
        "World:\n\tMapOptions:\n\t\tGameSpeed: fastest\n\tTestHarness:\n"
        f"\t\tAttackMoves: {', '.join(moves)}\n\t\tWatch: {', '.join(watch)}\n"
        f"\t\tResultTick: {RESULT_TICK}\n\t\tExitTick: {RESULT_TICK + 5}\n\t\tReportInterval: 500\n"
        "CAMERA:\n\tRevealsShroud:\n\t\tRange: 17c0\n" + extra[0])
    if extra[1]:
        (folder / "weapons.yaml").write_text(extra[1])
    return fights



def run_map(job):
    name, fights = job
    command = [str(ROOT / "tools/run-test.sh"), name, "600"]
    if os.environ.get("GAMELOCK"):
        command = ["flock", "-s", "-o", os.environ["GAMELOCK"], *command]
    run = subprocess.run(command, capture_output=True, text=True, errors="replace")
    hp = {n: int(v) for n, v in re.findall(r"^HARNESS result (\w+)=(\d+)", run.stdout, re.M)}
    expected = {n for groups in fights for group in groups for n, _ in group}
    if run.returncode or "HARNESS exit" not in run.stdout or set(hp) != expected:
        print(f"{name}: run failed ({run.returncode}), {len(hp)}/{len(expected)} results\n"
              f"{run.stdout[-3000:]}\n{run.stderr[-1000:]}", file=sys.stderr)
        return name, None
    return name, hp


def run(actors, chosen, jobs, bonus, extra):
    """Returns label -> [[left %, left %] per mirror]."""
    maps, built = [], []
    try:
        for mirror in (0, 1):
            for start in range(0, len(chosen), PER_MAP):
                chunk = chosen[start:start + PER_MAP]
                folder = MOD / "maps" / f"zz-test-balance-{os.getpid()}-{mirror}-{start // PER_MAP}"
                built.append(folder)
                maps.append((folder.name, write_map(folder, actors, chunk, bonus, mirror, extra), chunk))
        results = {b.label: [] for b in chosen}
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for (name, hp), (_, fights, chunk) in zip(pool.map(run_map, [(n, f) for n, f, _ in maps]), maps):
                print(f"finished {name}", file=sys.stderr, flush=True)
                if hp is None:
                    continue
                for battle, groups in zip(chunk, fights):
                    results[battle.label].append([
                        sum(hp[n] * duel.price(actors[k]) for n, k in group) /
                        sum(duel.price(actors[k]) for _, k in group) for group in groups])
        return results
    finally:
        for folder in built:
            shutil.rmtree(folder, ignore_errors=True)


def describe(side):
    return "+".join(f"{n}×{a}" for a, n in side)


def table(actors, chosen, results):
    rows = ["| Battle | First army (value) | Second army (value) | First left % | Second left % | Trade |",
            "|---|---|---|---:|---:|---:|"]
    for battle in chosen:
        runs = results.get(battle.label)
        if not runs:
            rows.append(f"| {battle.label} | no result | | | | |")
            continue
        left, right = (sum(r[i] for r in runs) / len(runs) for i in (0, 1))
        va, vb = (value(actors, s) for s in battle.sides)
        lost_a, lost_b = va * (100 - left), vb * (100 - right)
        # Under 1% lost is rounding, not a loss.
        trade = "-" if lost_a < va and lost_b < vb else "∞" if lost_a < va else f"{lost_b / lost_a:.2f}"
        each = " ".join(f"({r[0]:.0f}/{r[1]:.0f})" for r in runs)
        rows.append(f"| {battle.label} | {describe(battle.sides[0])} ({va}) | {describe(battle.sides[1])} ({vb}) "
                    f"| {left:.0f} | {right:.0f} | {trade} |")
        if len(runs) == 2 and abs((runs[0][0] - runs[0][1]) - (runs[1][0] - runs[1][1])) > 50:
            rows[-1] += f" mirrors differ {each}"
    return "\n".join(rows)


def static(actors):
    """Which actors each country can build at full tech, and the checks that follow from it."""
    units = {n: u for n, u in actors.items()
             if duel.field(u, "Buildable", "Queue") and "Valued" in u and n != "player"}
    providers = []
    for name, actor in actors.items():
        for trait, (_, data) in actor.items():
            if trait.split("@")[0] == "ProvidesPrerequisite":
                split = lambda key: {v.strip() for v in duel.field(data, key).split(",") if v.strip()}
                providers.append((name, duel.field(data, "Prerequisite") or name, split("Factions"),
                                  split("RequiresPrerequisites")))
    result = {}
    for country in COUNTRIES:
        have = {f"techlevel.{t}" for t in ("infonly", "low", "medium", "high", "unrestricted")} | {"anypower", "ez.nations"}
        # The construction yard is deployed, not built.
        owned, built = {"player", "world", "fact"}, set()
        while True:
            before = len(have), len(built)
            for owner, prerequisite, factions, needs in providers:
                if owner in owned and (not factions or country in factions) and needs <= have:
                    have.add(prerequisite.lower())
            for name, unit in units.items():
                text = duel.field(unit, "Buildable", "Prerequisites").lower()
                need = [p.strip().lstrip("~") for p in text.split(",") if p.strip()]
                if all(p in have if not p.startswith("!") else
                       not (p[1:].startswith("bonus.") and p[1:] == f"bonus.{country}") for p in need):
                    built.add(name)
                    owned.add(name)
                    have.add(name)
            if (len(have), len(built)) == before:
                break
        result[country] = built
    return units, result


def static_report(actors):
    units, built = static(actors)
    common = set.intersection(*built.values())
    out = ["| Family | Shared | Replacement | Price | HP | Build prerequisites | Countries with neither / both |",
           "|---|---|---|---|---|---|---|"]
    for family, (shared, variants, _) in FAMILIES.items():
        members = (shared, *variants)
        counts = {c: [m for m in members if m in built[c]] for c in COUNTRIES}
        bad = [f"{c}:{'+'.join(m) or 'none'}" for c, m in counts.items() if len(m) != 1]
        for unit in members:
            data = actors[unit]
            prereq = duel.field(data, "Buildable", "Prerequisites")
            out.append(f"| {family} | {shared} | {unit} ({', '.join(c for c in COUNTRIES if unit in built[c])}) | "
                       f"{duel.price(data)} | {duel.field(data, 'Health', 'HP')} | {prereq} | "
                       f"{'; '.join(bad) if unit == shared and bad else ''} |")
    out += ["", "Buildable only by some countries, outside the families above:"]
    known = {u for s, v, _ in FAMILIES.values() for u in (s, *v)}
    for country in COUNTRIES:
        extra = sorted(n for n in built[country] - common - known)
        out.append(f"- {country}: {', '.join(extra) or '-'}")
    out += ["", "Explicit build durations (everything else takes time in proportion to price):"]
    for name, unit in sorted(units.items()):
        duration = duel.field(unit, "Buildable", "BuildDuration")
        modifier = duel.field(unit, "Buildable", "BuildDurationModifier")
        if (duration or modifier) and any(name in b for b in built.values()):
            out.append(f"- {name}: duration {duration or 'price'}, modifier {modifier or 'default'}, price {duel.price(unit)}")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--static", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--only", help="Run only battles whose label matches this regular expression.")
    parser.add_argument("--jobs", type=int, default=4, help="Games run at once.")
    parser.add_argument("--bonus", default="england", choices=COUNTRIES,
                        help="Country bonus for the first army of each battle (england only adds sight).")
    parser.add_argument("--json", type=Path, help="Also save raw results here.")
    parser.add_argument("--rules", type=Path, help="Trial actor changes (MiniYaml), applied to the test maps only.")
    parser.add_argument("--weapons", type=Path, help="Trial weapon changes, applied the same way.")
    args = parser.parse_args()
    extra = tuple(p.read_text() if p else "" for p in (args.rules, args.weapons))
    actors = duel.rules("Rules")
    # Army sizes follow trial prices.
    for node, _, children in duel.parse(args.rules) if args.rules else []:
        for key, _, values in children:
            for field, amount, _ in values:
                if key == "Valued" and field == "Cost":
                    actors[node.lower()]["Valued"] = ("", {"Cost": (amount, {})})
    if args.static:
        print(static_report(actors))
        return
    chosen = [b for b in battles(actors) if not args.only or re.search(args.only, b.label)]
    if not chosen:
        sys.exit("No battle matches.")
    if args.list:
        for b in chosen:
            print(f"{b.label}: {describe(b.sides[0])} ({value(actors, b.sides[0])}) / "
                  f"{describe(b.sides[1])} ({value(actors, b.sides[1])})")
        print(f"{len(chosen)} battles")
        return
    results = run(actors, chosen, args.jobs, args.bonus, extra)
    if args.json:
        args.json.write_text(json.dumps(results, indent=1))
    print(table(actors, chosen, results))
    if any(len(r) < 2 for r in results.values()):
        sys.exit("Some battles are missing results.")


if __name__ == "__main__":
    main()
