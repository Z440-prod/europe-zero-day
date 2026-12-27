#!/usr/bin/env python3
"""Check saved EZD map packages without rebuilding the maps or starting OpenRA."""
import math
import re
import struct
import sys
from collections import Counter, deque

from PIL import Image

import build
import tileset


def require(test, message):
    if not test:
        raise ValueError(message)


def reachable(start, allowed, diagonals=False):
    moves = tileset.EDGES + (((1, 1), (-1, 1), (1, -1), (-1, -1)) if diagonals else ())
    require(start in allowed, f"Blocked start at {start}")
    queue, seen = deque([start]), {start}
    while queue:
        x, y = queue.popleft()
        for dx, dy in moves:
            p = x + dx, y + dy
            if p not in seen and p in allowed:
                seen.add(p)
                queue.append(p)
    return seen


def check(name):
    region = build.REGIONS[name]
    folder = build.MAPS / name
    text = (folder / "map.yaml").read_text()
    data = (folder / "map.bin").read_bytes()
    w, h = region["size"]
    resource_offset = 17 + 3 * w * h
    require(struct.unpack_from("<BHHIII", data) == (2, w, h, 17, 0, resource_offset)
            and len(data) == 17 + 5 * w * h, "Bad map.bin header or length")
    require(f"MapSize: {w},{h}\n" in text and f"Bounds: 1,1,{w-2},{h-2}\n" in text, "Map bounds mismatch")
    with Image.open(folder / "map.png") as preview:
        require(preview.size == (w, h), "Map preview dimensions mismatch")
        preview.verify()
    cells = {(i // h, i % h): pair for i, pair in enumerate(struct.iter_unpack("<HB", data[17:resource_offset]))}
    resources = {(i // h, i % h): pair for i, pair in enumerate(struct.iter_unpack("<BB", data[resource_offset:]))
                 if pair != (0, 0)}
    table = tileset.terrain_table()
    terrain = {p: table[tile] for p, tile in cells.items()}
    for p, resource in resources.items():
        require(resource in {(1, 12), (2, 3)} and terrain[p] in {"Clear", "Road", "Snow", "Highland"},
                f"Invalid or unharvestable resource at {p}")

    bridges = set()
    for (x, y), (tid, index) in cells.items():
        # Match LegacyBridgeLayer's conversion from subtile index back to the origin.
        if tid in (133, 520, 531):
            width = {133: 5, 520: 3, 531: 2}[tid]
            bridges.add((x - index % width, y - index // width, tid, width))
        for base, connects in ((tileset.ROAD, ("Road", "Bridge")), (tileset.RIVER, ("River", "Water"))):
            if base <= tid < base + 16:
                mask = sum(1 << i for i, n in enumerate(build.neighbours(x, y)) if terrain.get(n) in connects)
                require(tid - base == mask, f"Broken road or river junction at {(x, y)}")
    require(bridges, "Map has no bridges")
    for x, y, tid, width in bridges:
        for kind, i in table:
            if kind == tid:
                require(cells.get((x + i % width, y + i // width)) == (tid, i), f"Partial bridge at {(x, y)}")

    actors = re.findall(r"^\tActor\d+: ([\w.]+)\n\t\tOwner: Neutral\n\t\tLocation: (\d+),(\d+)$", text, re.M)
    require(len(actors) == text.count("\n\tActor"), "Malformed map actor")
    local = (folder / "rules.yaml").read_text()
    shapes = build.footprints(local[:local.index("World:")])
    starts, blocked, mines = [], set(), set()
    for kind, sx, sy in actors:
        x, y = int(sx), int(sy)
        require(kind in shapes, f"Unknown map actor {kind}")
        if kind == "mpspawn":
            starts.append((x, y))
            continue
        if kind in {"mine", "gmine"}:
            mines.add((x, y))
        if kind in {"ezport", "lhus"}:
            require(any(terrain.get((x + i + dx, y + j + dy)) == "Water" for i, j in shapes[kind]
                        for dx in range(-5, 6) for dy in range(-5, 6)), f"Inland {kind} at {(x, y)}")
        for dx, dy in shapes[kind]:
            p = x + dx, y + dy
            require(0 < p[0] < w-1 and 0 < p[1] < h-1 and p not in blocked
                    and terrain[p] in build.PASSABLE - {"Bridge", "Road"}
                    and (p not in resources or p in mines), f"Bad footprint for {kind} at {p}")
            blocked.add(p)

    countries = ["england" if k == "uk" else k for k in region["starts"]]
    require(len(starts) == len(set(starts)) == len(countries) == text.count("Playable: True")
            and f"Homelands: {', '.join(countries)}\n" in (folder / "rules.yaml").read_text(), "Start slots mismatch")
    roads = {p for p, t in terrain.items() if t == "Road"}
    decks = {p for p, t in terrain.items() if t == "Bridge"}
    require(set(starts) <= reachable(starts[0], roads | decks), "Roads do not connect all starts")
    land = {(x, y) for (x, y), t in terrain.items() if t in build.PASSABLE and 0 < x < w-1 and 0 < y < h-1} - blocked
    seen = reachable(starts[0], land)
    require(decks <= seen, "Bridge lacks a land approach")
    if name == "europe":
        channel = {p for p, (tid, _) in cells.items() if tid == 133}
        require(channel and starts[1] not in reachable(starts[0], land - channel, True), "Dover has a land bypass")

    yields = set()
    for start in starts:
        require(all(p in land and terrain[p] in build.BUILDABLE and p not in resources
                    for x in range(-2, 3) for y in range(-2, 3)
                    for p in [(start[0] + x, start[1] + y)]), f"Blocked deployment at {start}")
        near = {p for p in resources if math.dist(p, start) <= 22}
        require(Counter(resources[p][0] for p in near) == {1: 135, 2: 13} and near - mines <= seen,
                f"Missing or unreachable opening resources at {start}")
        # RA ResourceLayer.WorldLoaded interpolates density from the eight neighbours
        # with denominator nine. Mine actors themselves occupy unharvestable cells.
        units = [0, 0]
        for x, y in near - mines:
            kind, maximum = resources[x, y]
            adjacent = sum((dx or dy) != 0 and resources.get((x + dx, y + dy), (0,))[0] == kind
                           for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            units[kind - 1] += max(1, maximum * adjacent // 9)
        yields.add(tuple(units))
    require(len(yields) == 1, f"Unequal starting ore and gem density: {sorted(yields)}")
    print(f"{name}: {len(starts)} connected starts, {len(actors)} actors, {len(roads)} road tiles, "
          f"{len(bridges)} bridges, equal opening ore and gems")


if __name__ == "__main__":
    for region_name in sys.argv[1:] or build.REGIONS:
        check(region_name)
