#!/usr/bin/env python3
"""Full computer matches with the countries rotated around the start positions.

  tools/match-test.py [--map europe] [--ticks 30000] [--rotations 0,3,7] [--jobs 2]

Match k gives the first start position to an idle player of country k and deals the other
countries, in order, to the computer players on the remaining positions. The table averages
each country over the matches it played: whether it was still alive at the end, money
harvested and the value of its standing buildings. A country far above the rest is suspect;
these are bot games, so only large gaps mean anything."""
import argparse
import concurrent.futures
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "mods/ezd/maps"
sys.path.insert(0, str(ROOT / "tools"))
_spec = importlib.util.spec_from_file_location("duel", ROOT / "tools/duel-test.py")
duel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(duel)

COUNTRIES = "england france germany italy spain poland ukraine russia turkey sweden".split()


def build(name, shift, ticks):
    """A copy of the map with bots. Returns the folder and country -> bot name."""
    out = MAPS / f"zz-test-match-{name}-{shift}"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(MAPS / name, out)
    text = (out / "map.yaml").read_text()
    rules = (out / "rules.yaml").read_text()
    starts = re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\S+)", text)
    homes = re.search(r"Homelands: (.+)", rules)[1].split(", ")
    order = [homes[(i + shift) % len(homes)] for i in range(len(starts))]
    bots = {order[i]: f"Bot{i}" for i in range(1, len(starts))}
    players, actors = [], []
    for i in range(1, len(starts)):
        enemies = ", ".join(b for b in bots.values() if b != f"Bot{i}") + ", Creeps, Multi0"
        players.append(f"\tPlayerReference@Bot{i}:\n\t\tName: Bot{i}\n\t\tBot: normal\n"
                       f"\t\tFaction: {order[i]}\n\t\tEnemies: {enemies}\n")
        actors.append(f"\tBotMcv{i}: mcv\n\t\tOwner: Bot{i}\n\t\tLocation: {starts[i]}\n")
    text = text.replace("Name: Multi0\n", "Name: Multi0\n\t\tLockSpawn: True\n\t\tSpawn: 1\n", 1)
    text = text.replace("Faction: Random\n\t\tEnemies: Creeps",
                        f"Faction: {order[0]}\n\t\tLockFaction: True\n\t\tEnemies: Creeps, {', '.join(bots.values())}", 1)
    text = text.replace("Title: ", "Title: TEST ").replace("Actors:\n", "".join(players) + "\nActors:\n" + "".join(actors))
    if "Rules: rules.yaml" not in text:
        text += "\nRules: rules.yaml\n"
    (out / "map.yaml").write_text(text)
    (out / "rules.yaml").write_text(
        rules + f"\tTestHarness:\n\t\tExitTick: {ticks}\n\t\tReportInterval: 3000\n"
        f"Player:\n\tBotReport:\n\t\tFinalTick: {ticks - 1}\n\t\tTimestep: 1\n")
    return out, bots


def play(job):
    name, shift, ticks, seconds = job
    folder, bots = build(name, shift, ticks)
    try:
        run = subprocess.run([ROOT / "tools/run-test.sh", folder.name, str(seconds)],
                             capture_output=True, text=True, errors="replace")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return shift, bots, run.returncode, run.stdout


def summarise(log, bots, prices):
    out = {}
    for country, bot in bots.items():
        reports = re.findall(rf"^BOT {bot} {country} tick=(\d+) state=(\w+) cash=\d+ earned=(\d+)", log, re.M)
        has = re.findall(rf"^BOT {bot} has (.*)$", log, re.M)
        if not reports or not has:
            continue
        tick, state, earned = reports[-1]
        value = sum(prices.get(n, 0) * int(c) for n, c in (p.split(":") for p in has[-1].split(",") if ":" in p))
        out[country] = {"tick": int(tick), "state": state, "earned": int(earned), "buildings": value}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", default="europe", choices=("europe", "central-europe"))
    parser.add_argument("--ticks", type=int, default=30000)
    parser.add_argument("--rotations", default="0,3,7")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=1500)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    prices = {n: duel.price(u) for n, u in duel.rules("Rules").items()}
    jobs = [(args.map, int(s), args.ticks, args.timeout) for s in args.rotations.split(",")]
    matches, failed = {}, False
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for shift, bots, status, log in pool.map(play, jobs):
            result = summarise(log, bots, prices)
            matches[shift] = result
            if status or "HARNESS exit" not in log:
                failed = True
                print(f"rotation {shift}: run failed ({status})\n{log[-2000:]}", file=sys.stderr)
            print(f"rotation {shift}: " + ", ".join(
                f"{c} {r['state'][:1]} {r['earned'] // 1000}k/{r['buildings'] // 1000}k" for c, r in result.items()),
                flush=True)
    if args.json:
        args.json.write_text(json.dumps(matches, indent=1))
    print("\n| Country | Matches | Not eliminated | Harvested | Standing buildings |")
    print("|---|---:|---:|---:|---:|")
    for country in COUNTRIES:
        rows = [m[country] for m in matches.values() if country in m]
        if rows:
            print(f"| {country} | {len(rows)} | {sum(r['state'] != 'Lost' for r in rows)} "
                  f"| {sum(r['earned'] for r in rows) // len(rows)} | {sum(r['buildings'] for r in rows) // len(rows)} |")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
