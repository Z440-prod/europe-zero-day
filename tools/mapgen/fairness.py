#!/usr/bin/env python3
"""Compare the start positions of saved maps: distance to enemies, income, ore and room to build.

Usage: fairness.py [--maps DIR] [MAP ...]. Reads the saved package only, so it also measures older versions.

Distances are walking distances in cells: eight directions, a diagonal costs 1.41, buildings block.
Income is what every capturable place within reach pays together, in credits a minute at normal speed.
Ore counts cells within 30 of the start, gems included; room counts free buildable cells within 20.
Houses are garrison houses within 40, 60 and 90 steps, and the way to the nearest three.
On maps with oceans the last columns give the nearest enemy by landing craft (to a beach, over water, and on by land)
and the straight distance to the nearest shipyard site and landing beach.
"""
import argparse
import heapq
import math
import re
import struct
from pathlib import Path

import build
import tileset
from build import INCOME, distances, reach


def by_landing(start, land, sea):
    """Shortest way to every land cell with exactly one voyage: walk, sail, walk."""
    best, queue = {(start, 0): 0}, [(0, start, 0)]
    while queue:
        d, (x, y), leg = heapq.heappop(queue)
        if d > best[(x, y), leg]:
            continue
        for dx, dy, step in build.MOVES:
            p = x + dx, y + dy
            if p in sea and leg < 2:
                key = p, 1
            elif p in land:
                key = p, 2 if leg else 0
            else:
                continue
            if d + step < best.get(key, math.inf):
                best[key] = d + step
                heapq.heappush(queue, (d + step, *key))
    return {p: d for (p, leg), d in best.items() if leg == 2}


def measure(folder, region):
    text, data = (folder / "map.yaml").read_text(), (folder / "map.bin").read_bytes()
    w, h = struct.unpack_from("<HH", data, 1)
    table = tileset.terrain_table()
    terrain = {(i // h, i % h): table[tile]
               for i, tile in enumerate(struct.iter_unpack("<HB", data[17:17 + 3 * w * h]))}
    ore = {(i // h, i % h) for i, pair in enumerate(struct.iter_unpack("<BB", data[17 + 3 * w * h:])) if pair[0]}
    local = (folder / "rules.yaml").read_text()
    shapes = build.footprints(local[:local.index("World:")])
    actors = [(kind, int(x), int(y)) for kind, x, y in
              re.findall(r"^\tActor\d+: ([\w.]+)\n\t\tOwner: \w+\n\t\tLocation: (\d+),(\d+)$", text, re.M)]
    starts = [(x, y) for kind, x, y in actors if kind == "mpspawn"]
    used = {(x + i, y + j) for kind, x, y in actors if kind != "mpspawn" for i, j in shapes[kind]}
    land = {p for p, t in terrain.items() if t in build.PASSABLE and 0 < p[0] < w - 1 and 0 < p[1] < h - 1} - used
    rows = {}
    sea = region.get("by_sea") and build.connected(
        {p for p, t in terrain.items() if t == "Water" and 0 < p[0] < w - 1 and 0 < p[1] < h - 1})
    for name, start in zip(region["starts"], starts):
        cost = distances(start, land.__contains__)
        enemies = sorted((cost.get(s, math.inf), n) for n, s in zip(region["starts"], starts) if n != name)
        sites = [(reach(cost, x, y, shapes[kind]), kind) for kind, x, y in actors if kind in INCOME]
        rows[name] = dict(
            start=start, enemies=enemies,
            income={r: sum(INCOME[kind] for d, kind in sites if d <= r) for r in (40, 60)},
            sites={r: sum(d <= r for d, _ in sites) for r in (40, 60)},
            houses=sorted(reach(cost, x, y, shapes[kind]) for kind, x, y in actors if kind in build.GARRISONS),
            ore=sum(p in cost and math.dist(p, start) <= 30 for p in ore),
            room=sum(p in cost and terrain[p] in build.BUILDABLE and p not in ore and math.dist(p, start) <= 20
                     for p in land))
        if sea:
            ways = by_landing(start, land, sea)
            rows[name]["landing"] = sorted((ways.get(s, math.inf), n) for n, s in zip(region["starts"], starts) if n != name)
            rows[name]["yard"], rows[name]["beach"] = build.sea_access(start, terrain, sea, cost)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=Path, default=build.MAPS)
    parser.add_argument("names", nargs="*", default=list(build.REGIONS))
    args = parser.parse_args()
    for name in args.names:
        sea = build.REGIONS[name].get("by_sea")
        print(f"{name}\n{'start':9}{'cell':>9} {'nearest enemy':>20}{'second':>16}"
              f"{'income 40':>11}{'income 60':>11}{'ore 30':>8}{'room 20':>9}{'houses 40/60/90':>17}{'nearest':>12}"
              + (f"{'by sea':>16}{'second':>16}{'yard':>6}{'beach':>6}" if sea else ""))
        for country, r in measure(args.maps / name, build.REGIONS[name]).items():
            (d1, n1), (d2, n2) = r["enemies"][:2]
            print(f"{country:9}{'%d,%d' % r['start']:>9} {f'{n1} {d1:.0f}':>20}{f'{n2} {d2:.0f}':>16}"
                  f"{r['income'][40]:>7} ({r['sites'][40]}){r['income'][60]:>7} ({r['sites'][60]})"
                  f"{r['ore']:>8}{r['room']:>9}"
                  f"{'/'.join(str(sum(d <= within for d in r['houses'])) for within in (40, 60, 90)):>17}"
                  f"{' '.join(f'{d:.0f}' for d in r['houses'][:3]):>12}"
                  + ("".join(f"{f'{n} {d:.0f}':>16}" for d, n in r["landing"][:2])
                     + f"{r['yard']:>6.0f}{r['beach']:>6.0f}" if sea else ""))


if __name__ == "__main__":
    main()
