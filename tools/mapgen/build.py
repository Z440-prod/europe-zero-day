#!/usr/bin/env python3
"""Turn the tiled coastlines into a finished map.

Usage: build.py [REGION], see regions.py. Run geo.py, tile.sh and tileset.py first. Adds climate and ground types, resources, starts and
capturable cities, then checks that every start can reach the others on foot.
"""
import json
import heapq
import math
import random
import re
import struct
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import geo
import tileset
from landmarks import LANDMARKS
from regions import REGIONS

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = HERE / "out"
MAPS = ROOT / "mods" / "ezd" / "maps"

LAND_TILE = 255
ORE, GEMS = 1, 2
PASSABLE = {"Clear", "Rough", "Road", "Beach", "Ore", "Gems", "Snow", "Highland", "Marsh", "Urban", "Forest", "Bridge"}
BUILDABLE = {"Clear", "Road", "Snow", "Highland", "Urban"}
SNOWLINE = 62.0

def footprints(extra=""):
    """{actor: occupied cell offsets} of the static map actors, plus map-local types from `extra` rules."""
    rules = ROOT / "engine/mods/ra/rules"
    files = [rules / f"{name}.yaml" for name in ("decoration", "misc", "civilian", "structures")]
    files.append(ROOT / "mods/ezd/rules/civic.yaml")
    bodies = {}
    for text in [path.read_text() for path in files] + [extra]:
        for name, body in re.findall(r"^([\w.-]+):\n((?:\t.*\n)*)", text, re.M):
            bodies[name.lower()] = bodies.get(name.lower(), "") + body

    def footprint(name):
        body = bodies[name]
        rows = re.search(r"^\t\tFootprint: (.+)$", body, re.M)
        if rows:
            return [(x, y) for y, row in enumerate(rows[1].split()) for x, ch in enumerate(row) if ch != "_"]
        parent = re.search(r"^\tInherits: (\S+)$", body, re.M)
        return footprint(parent[1].lower()) if parent and parent[1].lower() in bodies else [(0, 0)]

    return {name: footprint(name) for name in bodies}


def neighbours(x, y):
    for dx, dy in tileset.EDGES:
        yield x + dx, y + dy


class Noise:
    def __init__(self, seed, scale):
        self.rng = random.Random(seed)
        self.scale = scale
        self.values = {}

    def at(self, x, y):
        x, y = x / self.scale, y / self.scale
        ix, iy = math.floor(x), math.floor(y)
        fx, fy = x - ix, y - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

        def v(a, b):
            if (a, b) not in self.values:
                self.values[a, b] = random.Random(f"{a}:{b}:{self.scale}").random()
            return self.values[a, b]

        top = v(ix, iy) * (1 - fx) + v(ix + 1, iy) * fx
        bottom = v(ix, iy + 1) * (1 - fx) + v(ix + 1, iy + 1) * fx
        return top * (1 - fy) + bottom * fy


class Builder:
    def __init__(self, name):
        self.region = REGIONS[name]
        self.out = OUT / self.region["out"]
        self.info = json.loads((self.out / "geo.json").read_text())
        assert self.info["region"] == name, "geo.json was made for another region"
        self.width, self.height = self.info["width"], self.info["height"]
        for country, (dx, dy) in self.region.get("offsets", {}).items():
            x, y = self.info["starts"][country]
            self.info["starts"][country] = [x + dx, y + dy]
        self.frame = geo.Frame(self.region)
        flat = [tuple(map(int, line.split())) for line in (self.out / "tiles.txt").read_text().split("\n") if line]
        assert len(flat) == self.width * self.height, "tiles.txt does not match geo.json"
        self.tiles = [flat[y * self.width:(y + 1) * self.width] for y in range(self.height)]
        # make.sh generates the shared tileset. Do not silently rewrite it on a regional rebuild.
        _, self.blocks = tileset.templates(tileset.TILESET.read_text())
        self.types = tileset.terrain_table()
        self.resources = {}
        self.actors = []  # (type, x, y)
        self.shapes = footprints()
        self.local = {}  # map-local actor type: (base actor, name)
        self.used = set()
        self.towns = {self.region["starts"][name][0]: tuple(p) for name, p in self.info["starts"].items()}
        self.roads = set()
        self.bridges = []
        self.fair = {}
        self.rng = random.Random(7)

    def inside(self, x, y, margin=2):
        return margin <= x < self.width - margin and margin <= y < self.height - margin

    def terrain(self, x, y):
        return self.types[self.tiles[y][x]]

    def cell(self, lon, lat):
        return tuple(round(v) for v in self.frame.cell(lon, lat))

    def lonlat(self, x, y):
        px = (x - self.frame.ox) / self.frame.scale
        py = -(y - self.frame.oy) / self.frame.scale
        rho = math.hypot(px, py)
        p0 = math.radians(geo.LAT0)
        if rho == 0:
            return geo.LON0, geo.LAT0
        c = 2 * math.asin(min(1, rho / 2))
        lat = math.asin(math.cos(c) * math.sin(p0) + py * math.sin(c) * math.cos(p0) / rho)
        lon = math.atan2(px * math.sin(c), rho * math.cos(p0) * math.cos(c) - py * math.sin(p0) * math.sin(c))
        return geo.LON0 + math.degrees(lon), math.degrees(lat)

    def near_start(self, x, y, radius):
        return any((x - sx) ** 2 + (y - sy) ** 2 <= radius ** 2 for sx, sy in self.info["starts"].values())

    def paint_lines(self, cells, base, ends):
        for x, y in cells:
            mask = sum(1 << i for i, n in enumerate(neighbours(x, y))
                       if n in cells or self.terrain(*n) in ends)
            self.tiles[y][x] = (base + mask, 0)

    def bridge(self, template, x, y):
        # Complete native templates are converted to repairable bridges by LegacyBridgeLayer.
        width = int(tileset.size_of(self.blocks[template]).split(",")[0])
        for tid, index in self.types:
            if tid == template:
                self.tiles[y + index // width][x + index % width] = (tid, index)
        self.bridges.append((x, y))

    def waterways(self):
        # The coast tiler needs broad inlets. Replace their inland parts with single-cell rivers.
        size = (self.width, self.height)
        inland = geo.natural_land(self.region, self.frame, (self.width * geo.SS, self.height * geo.SS))
        inland = inland.resize(size, Image.BOX).filter(ImageFilter.MinFilter(5))
        courses = Image.new("L", size)
        draw = ImageDraw.Draw(courses)
        for line in geo.river_lines(self.region["rivers"] | {"Rhin", "Dnipro", "Dnepre"}):
            points = [self.cell(*p[:2]) for p in line]
            # Long straight reaches: fewer kinks, and somewhere for a bridge to stand.
            cells = [points[0]]
            for p in points[1:-1]:
                if math.dist(p, cells[-1]) >= 8:
                    cells.append(p)
            cells.append(points[-1])
            for (x, y), (a, b) in zip(cells, cells[1:]):
                corner = (a, y) if abs(a - x) >= abs(b - y) else (x, b)
                draw.line([(x, y), corner, (a, b)], fill=255)
        valleys = courses.filter(ImageFilter.MaxFilter(13))
        mountain = (self.out / "mask.txt").read_text().splitlines()
        passes = Image.new("L", size)
        # Keep the mouths of the passes open where the tiler extends a cliff beyond its mask.
        for line in [*self.region["passes"].values(), [(7.9, 46.7), (8.3, 45.6)], [(2.1, 42.1), (2.8, 43.25)]]:
            ImageDraw.Draw(passes).line([self.cell(*p) for p in line], fill=255, width=4)
        river = set()
        for y in range(2, self.height - 2):
            for x in range(2, self.width - 2):
                p = (x, y)
                if valleys.getpixel(p) and inland.getpixel(p) > 160 and self.terrain(x, y) in {"Water", "Beach", "River"}:
                    self.tiles[y][x] = (LAND_TILE, self.rng.randrange(16))
                if (mountain[y][x] == "P" or passes.getpixel(p)) and self.terrain(x, y) == "Rock":
                    self.tiles[y][x] = (tileset.HIGHLAND, self.rng.randrange(tileset.VARIANTS))
                if self.near_start(x, y, self.region["start_open"]):
                    continue
                if courses.getpixel(p) and self.terrain(x, y) in PASSABLE:
                    river.add(p)
                elif mountain[y][x] == "M" and not passes.getpixel(p) and self.tiles[y][x][0] == LAND_TILE:
                    if any(mountain[b][a] == "." for a, b in neighbours(x, y)):
                        self.tiles[y][x] = (tileset.RIDGE, self.rng.randrange(tileset.VARIANTS))

        # Drop the stubs left where a course runs into a coast, a cliff or a start.
        left = set(river)
        while left:
            reach = [left.pop()]
            for p in reach:
                for n in neighbours(*p):
                    if n in left:
                        left.remove(n)
                        reach.append(n)
            if len(reach) < 10 and not any(self.terrain(*n) == "Water" for p in reach for n in neighbours(*p)):
                river.difference_update(reach)

        # Only bridge stretches with dry approaches on both banks.
        for x, y in sorted(river):
            if not self.inside(x, y, 4) or any(math.hypot(x - a, y - b) < 14 for a, b in self.bridges):
                continue
            for dx, dy, tid in ((1, 0, 520), (0, 1, 531)):
                if (x + dx, y + dy) not in river or (x - dx, y - dy) not in river:
                    continue
                approaches = [(x + dy * n, y + dx * n) for n in (-2, -1, 2, 3)]
                if any(p in river or self.terrain(*p) != "Clear" for p in approaches):
                    continue
                footprint = {(x + i * dx + j * dy, y + i * dy + j * dx) for i in (-1, 0, 1) for j in (0, 1)}
                if any(self.terrain(*p) != "Clear" for p in footprint):
                    continue
                self.bridge(tid, x - dx, y - dy)
                river.difference_update(footprint)
                break
        self.paint_lines(river, tileset.RIVER, {"River", "Water"})
        if self.region["map"] == "europe":
            # Cut through the tiler's Dover–Calais isthmus, leaving the deck as the only land route.
            x, y = self.cell(1.31, 51.12)
            for a, b in [(x - 3, y + 1), (x - 2, y + 1), (x - 4, y + 2), (x - 3, y + 2), (x - 2, y + 2),
                         (x + 2, y - 1), (x + 3, y - 1), (x + 4, y - 1), (x + 5, y - 1)]:
                self.tiles[b][a] = (1, 0)
            self.bridge(133, x - 1, y)
            self.roads.update([(x, y - 1), (x + 2, y + 2)])

    def paint_ground(self):
        wood, high, wet, snow = Noise(1, self.region["forest_scale"]), Noise(2, 9), Noise(3, 4), Noise(4, 11)
        cover = sorted((wood.at(x, y) for y in range(0, self.height, 3) for x in range(0, self.width, 3)))
        ranges = geo.fill(self.frame, (self.width * geo.SS, self.height * geo.SS), [
            f for f in geo.features("ne_10m_geography_regions_polys")
            if f["properties"].get("REGION") == "Europe"
            and f["properties"].get("FEATURECLA") in ("Range/mtn", "Plateau")
            and f["properties"].get("NAME") != "PENÍNSULA IBÉRICA"]).resize((self.width, self.height), Image.BOX)

        cities = [(*self.cell(*p), 24) for p in self.region["capitals"].values()]
        cities += [(*self.cell(*p), 14) for p in self.region["exchanges"].values()]
        cities += [(*p, 18) for p in self.info["starts"].values()]
        cities += [(*p, 8) for p in self.landmark_anchors().values()]
        for y in range(self.height):
            for x in range(self.width):
                if self.tiles[y][x][0] != LAND_TILE:
                    continue
                lon, lat = self.lonlat(x, y)
                new = None
                d = min((x - cx) ** 2 + (y - cy) ** 2 - r for cx, cy, r in cities)
                if d <= 16 * wet.at(x * 3, y * 3) or (
                        any(a <= lon <= c and b <= lat <= e for a, b, c, e in self.region["urban_areas"])
                        and wet.at(x * 2, y * 2) > 0.3):
                    new = tileset.URBAN
                elif self.near_start(x, y, self.region["start_open"]):
                    pass
                elif any(a <= lon <= c and b <= lat <= e for a, b, c, e in self.region["marshes"]) and wet.at(x, y) > 0.35:
                    new = tileset.MARSH
                elif ranges.getpixel((x, y)) > 128 and high.at(x, y) > self.region["high_cut"]:
                    new = tileset.HIGHLAND
                else:
                    share = next(s for a, b, c, e, s in self.region["forests"] if a <= lon <= c and b <= lat <= e)
                    if wood.at(x, y) > cover[int((1 - share) * (len(cover) - 1))]:
                        new = tileset.FOREST
                if new:
                    self.tiles[y][x] = (new, self.rng.randrange(tileset.VARIANTS))

        # Snow in the far north and on the highest ground, with a ragged edge.
        frozen = {tileset.FOREST: tileset.FOREST_SNOW, tileset.HIGHLAND: tileset.HIGHLAND_SNOW}
        for y in range(self.height):
            for x in range(self.width):
                tid, index = self.tiles[y][x]
                _, lat = self.lonlat(x, y)
                if lat + (snow.at(x, y) - 0.5) * 6 < SNOWLINE:
                    continue
                if tid in frozen:
                    self.tiles[y][x] = (frozen[tid], index)
                elif (tid + tileset.SNOW_OFFSET, index) in self.types:
                    self.tiles[y][x] = (tid + tileset.SNOW_OFFSET, index)

    def clear_patch(self, x, y, w, h, gap=1):
        for yy in range(y - gap, y + h + gap):
            for xx in range(x - gap, x + w + gap):
                if not self.inside(xx, yy) or (xx, yy) in self.used or (xx, yy) in self.resources:
                    return False
                if self.terrain(xx, yy) not in BUILDABLE or (x <= xx < x + w and y <= yy < y + h and (xx, yy) in self.roads):
                    return False
        return True

    def find_patch(self, x, y, w, h, reach=18, gap=1, coastal=False):
        for r in range(reach):
            ring = [(x + dx, y + dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
                    if max(abs(dx), abs(dy)) == r]
            self.rng.shuffle(ring)
            for px, py in ring:
                if not self.clear_patch(px, py, w, h, gap):
                    continue
                if coastal and not any(self.inside(a, b) and self.terrain(a, b) == "Water"
                                       for a in range(px - 5, px + w + 5) for b in range(py - 5, py + h + 5)):
                    continue
                return px, py
        return None

    def place(self, kind, x, y, w=1, h=1, reach=18):
        spot = self.find_patch(x, y, w, h, reach, coastal=kind in {"ezport", "lhus"})
        if spot is None:
            return None
        self.add_actor(kind, *spot)
        return spot

    def field(self, x, y, kind, radius):
        for yy in range(y - radius, y + radius + 1):
            for xx in range(x - radius, x + radius + 1):
                if (xx - x) ** 2 + (yy - y) ** 2 > radius ** 2 + self.rng.randint(-2, 2):
                    continue
                if (self.inside(xx, yy) and (xx, yy) not in self.used and (xx, yy) not in self.roads
                        and not self.near_start(xx, yy, 22) and self.terrain(xx, yy) in BUILDABLE - {"Urban"}):
                    self.resources[xx, yy] = (kind, 12 if kind == ORE else 3)

    def size(self, kind):
        cells = self.shapes[kind]
        return max(x for x, _ in cells) + 1, max(y for _, y in cells) + 1

    def add_actor(self, kind, x, y, base=None):
        self.actors.append((kind, x, y))
        self.used.update((x + i, y + j) for i, j in self.shapes[base or kind])

    def landmark_anchors(self):
        """{key: cell near which the landmark goes} for those inside this map."""
        anchors = {}
        for key, (_, at, _) in LANDMARKS.items():
            if isinstance(at, str):
                if at not in self.info["starts"]:
                    continue
                sx, sy = self.info["starts"][at]
                anchors[key] = (sx + 15, sy + 4)
            else:
                x, y = self.cell(*at)
                if self.inside(x, y, 8):
                    anchors[key] = (x, y)
        return anchors

    def find_plot(self, x, y, w, h, reach, margin=1):
        for r in range(reach):
            for px, py in ((x + dx, y + dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
                           if max(abs(dx), abs(dy)) == r):
                if (self.open_ground(px - margin, py - margin, w + 2 * margin, h + 2 * margin)
                        and not self.near_start(px + w // 2, py + h // 2, 8)):
                    return px, py
        return None

    def add_landmarks(self):
        for key, (x, y) in self.landmark_anchors().items():
            title, at, parts = LANDMARKS[key]
            w = max(dx + self.size(k)[0] for k, dx, _ in parts)
            h = max(dy + self.size(k)[1] for k, _, dy in parts)
            if isinstance(at, str):
                # Outside the deployment area, on whichever side of the start has room.
                sx, sy = self.info["starts"][at]
                spots = [self.find_plot(sx + dx - w // 2, sy + dy - h // 2, w, h, reach=7) for dx, dy in
                         ((17, 3), (-17, 3), (3, -17), (3, 17), (13, -13), (-13, 13), (13, 13), (-13, -13))]
                # A narrow peninsula may only have room further along it.
                spots += [self.find_plot(sx - w // 2, sy - h // 2 + d, w, h, reach=1) or
                          self.find_plot(sx - w // 2 + d, sy - h // 2 + d, w, h, reach=9) for d in range(14, 34, 4)]
                spot = next((p for p in spots if p), None) or self.find_plot(sx - w // 2, sy - h // 2, w, h, 30, margin=0)
            else:
                spot = self.find_plot(x - w // 2, y - h // 2, w, h, reach=22)
            if not spot:
                print(f"  skipped landmark {title}: no room")
                continue
            for a in range(spot[0] - 1, spot[0] + w + 1):
                for b in range(spot[1] - 1, spot[1] + h + 1):
                    self.clear_ground(a, b)
            kind, dx, dy = parts[0]
            self.local[f"lm.{key}"] = (kind, title)
            self.add_actor(f"lm.{key}", spot[0] + dx, spot[1] + dy, kind)
            for kind, dx, dy in parts[1:]:
                self.add_actor(kind, spot[0] + dx, spot[1] + dy)
            self.towns.setdefault(f"lm.{key}", (spot[0] + w // 2, spot[1] + h))

    def walk(self, start):
        """Walking distance in cells from a start to everywhere reachable on foot."""
        blocked = self.used.copy()
        blocked.difference_update((x, y) for x in range(start[0] - 3, start[0] + 4)
                                  for y in range(start[1] - 3, start[1] + 4))
        steps = {start: 0}
        queue = deque([start])
        while queue:
            here = queue.popleft()
            for n in neighbours(*here):
                if n not in steps and n not in blocked and self.inside(*n) and self.terrain(*n) in PASSABLE:
                    steps[n] = steps[here] + 1
                    queue.append(n)
        return steps

    def own_side(self, name, p, reach):
        """Whether p is at least `reach` cells further from every other start than from this one."""
        mine = math.dist(p, self.info["starts"][name])
        return all(math.dist(p, s) >= mine + reach for n, s in self.info["starts"].items() if n != name)

    def open_ground(self, x, y, w, h):
        """Whether woods, marsh or grass here can be cleared into a plot."""
        return all(self.inside(a, b) and (a, b) not in self.used and (a, b) not in self.resources
                   and (a, b) not in self.roads and self.terrain(a, b) in BUILDABLE | {"Forest", "Marsh"}
                   for a in range(x, x + w) for b in range(y, y + h))

    def clear_ground(self, x, y):
        if self.terrain(x, y) in {"Forest", "Marsh", "Urban"}:
            self.tiles[y][x] = (LAND_TILE, self.rng.randrange(16))

    def add_fair_sites(self):
        """A second ore field, an oil derrick and a hospital for every start, at similar walking distances."""
        for name, start in self.info["starts"].items():
            steps = self.walk(tuple(start))
            ring = sorted(p for p, d in steps.items() if 28 <= d <= 70 and self.own_side(name, p, 3))
            self.rng.shuffle(ring)
            for kind, target in (("expansion", 40), ("oilb", 36), ("hosp", 36)):
                for x, y in sorted(ring, key=lambda p: abs(steps[p] - target) // 3):
                    if math.dist((x, y), start) < 28:
                        continue
                    if kind == "expansion":
                        disc = [(x + a, y + b) for a in range(-4, 5) for b in range(-4, 5) if a * a + b * b <= 14]
                        if any(not self.open_ground(*p, 1, 1) or p not in steps for p in disc):
                            continue
                        self.add_actor("mine", x, y)
                        for p in disc:
                            self.clear_ground(*p)
                            self.resources[p] = (ORE, 12)
                    else:
                        w, h = self.size(kind)
                        if not self.open_ground(x - 1, y - 1, w + 2, h + 2):
                            continue
                        for a in range(x - 1, x + w + 1):
                            for b in range(y - 1, y + h + 1):
                                self.clear_ground(a, b)
                        self.add_actor(kind, x, y)
                    self.fair.setdefault(name, []).append((kind, x, y, steps[x, y]))
                    break
                else:
                    raise ValueError(f"No fair {kind} site for {name}")

    def add_starts(self):
        # ResourceLayer recalculates in-game density from all eight neighbours.
        # Equal-sized fields touching at their edges would yield more ore.
        reserved = {ORE: set(), GEMS: set()}
        for name, (x, y) in self.info["starts"].items():
            self.actors.append(("mpspawn", x, y))
            self.used.update((x + i, y + j) for i in range(-3, 4) for j in range(-3, 4))
        for name, (x, y) in self.info["starts"].items():
            # A crowded coast can leave no room for the fourth field: turn the ring and try again.
            for attempt in range(40):
                plan = self.plan_start(x, y, self.rng.random() * math.tau, reserved)
                if plan:
                    break
            else:
                raise ValueError(f"No resource positions for {name}")
            for kind, mx, my, ore, field in plan:
                self.add_actor(kind, mx, my)
                for px, py in field:
                    reserved[ore].update((px + dx, py + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                    if self.terrain(px, py) not in BUILDABLE - {"Urban"}:
                        self.tiles[py][px] = (LAND_TILE, self.rng.randrange(16))
                    self.resources[px, py] = (ore, 12 if ore == ORE else 3)

    def plan_start(self, x, y, turn, reserved):
        plan, taken, mines = [], {ORE: set(reserved[ORE]), GEMS: set(reserved[GEMS])}, set()
        for i, (kind, dist, ore, radius) in enumerate([("mine", 12, ORE, 4)] * 3 + [("gmine", 19, GEMS, 2)]):
            for step in range(72):
                angle = turn + i * math.pi / 2 + step * math.tau / 72
                mx, my = round(x + dist * math.cos(angle)), round(y + dist * math.sin(angle))
                field = [(mx + a, my + b) for a in range(-radius, radius + 1) for b in range(-radius, radius + 1)
                         if a * a + b * b <= (14 if ore == ORE else 4)]
                if any(not self.inside(*p) or self.terrain(*p) not in BUILDABLE | {"Forest", "Marsh"}
                       or p in self.used or p in mines or p in self.resources or p in self.roads
                       or p in taken[ore] for p in field) or any((mx, my) in f for *_, f in plan):
                    continue
                plan.append((kind, mx, my, ore, field))
                mines.add((mx, my))
                for px, py in field:
                    taken[ore].update((px + dx, py + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                break
            else:
                return None
        return plan

    def add_cities(self):
        region = self.region
        for kind, group in (("capital", region["capitals"]), ("exchange", region["exchanges"]),
                            ("airport", region["airports"]), ("ezport", region["ports"]), ("ezbank", region["banks"]),
                            ("oilb", region["oil"]), ("powr", region["power"])):
            for name, pos in group.items():
                x, y = self.cell(*pos)
                w, h = self.size(kind)
                spot = self.place(kind, x, y, w, h)
                if not spot:
                    print(f"  skipped {kind} {name}: no room at {x},{y}")
                    continue
                a, b = spot
                self.towns.setdefault(name, (a + w // 2, b + h))
                if kind == "ezport":
                    self.place("lhus", a - 2, b, reach=6)
        places = {**region["capitals"], **region["exchanges"], **region["airports"]}
        for name in region["city_mines"]:
            x, y = self.cell(*places[name])
            self.ore_mine(x + 8, y + 2)
        for pos in region["extra_mines"].values():
            self.ore_mine(*self.cell(*pos))

    def ore_mine(self, x, y):
        spot = self.inside(x, y, 6) and self.find_patch(x, y, 1, 1, reach=10)
        if spot and not self.near_start(*spot, 22):
            self.actors.append(("mine", *spot))
            self.field(*spot, ORE, 4)
            self.used.add(spot)

    def connect(self, start, end, blocked):
        # A* prefers existing roads and passes, and penalises sharp turns and long detours.
        queue = [(0, 0, start)]
        costs = {start: 0}
        previous = {start: None}
        sx, sy = start
        ex, ey = end
        length = max(1, math.dist(start, end))
        while queue:
            _, cost, here = heapq.heappop(queue)
            if here == end:
                while here:
                    if self.terrain(*here) != "Bridge":
                        self.roads.add(here)
                    here = previous[here]
                return
            if cost != costs[here]:
                continue
            for p in neighbours(*here):
                if p in blocked or not self.inside(*p):
                    continue
                terrain = self.terrain(*p)
                if terrain not in PASSABLE:
                    continue
                x, y = p
                before = previous[here]
                turn = before and before[0] != x and before[1] != y
                detour = abs((x - sx) * (ey - sy) - (y - sy) * (ex - sx)) / length
                step = 6 if p in self.roads or terrain == "Bridge" else 15 if terrain in {"Marsh", "Beach"} else 10
                new_cost = cost + step + min(8, int(detour)) + (5 if turn else 0)
                if new_cost >= costs.get(p, math.inf):
                    continue
                previous[p], costs[p] = here, new_cost
                estimate = 6 * (abs(x - ex) + abs(y - ey))
                heapq.heappush(queue, (new_cost + estimate, new_cost, p))
        raise ValueError(f"No road between {start} and {end}")

    def add_roads(self):
        for name, pos in self.region.get("waypoints", {}).items():
            self.towns[name] = self.find_patch(*self.cell(*pos), 1, 1, gap=0)
        blocked = self.used | self.resources.keys()
        for sx, sy in self.info["starts"].values():
            blocked.difference_update((x, y) for x in range(sx - 3, sx + 4) for y in range(sy - 3, sy + 4))
        for route in self.region["routes"]:
            towns = route.split()
            for a, b in zip(towns, towns[1:]):
                self.connect(self.towns[a], self.towns[b], blocked)
        self.paint_lines(self.roads, tileset.ROAD, {"Bridge"})

    def add_house(self, x, y, reach=2, rural=False):
        kinds = ["v02", "v03", "v04", "v08", "v09", "v10", "v11"] + (["v05", "v06", "v07"] * 3 if rural else [])
        kind = self.rng.choice(kinds)
        return self.place(kind, x, y, *self.size(kind), reach=reach)

    def add_district(self, x, y, count, inner, outer):
        """Houses on a loose street grid, with lanes wide enough for armour."""
        plots = [(x + a, y + b) for a in range(-outer, outer + 1, 3) for b in range(-outer, outer + 1, 3)
                 if inner <= math.hypot(a, b) <= outer]
        self.rng.shuffle(plots)
        # One church to a town.
        for px, py in plots:
            if self.place("v01", px, py, 2, 2, reach=1):
                count -= 1
                break
        for px, py in plots:
            if not count:
                break
            count -= bool(self.add_house(px, py, reach=1))

    def add_settlements(self):
        region = self.region
        for name, (x, y) in list(self.towns.items()):
            if name in region["oil"] or name in region["power"] or name.startswith("lm."):
                continue
            if self.near_start(x, y, 5):
                # Home cities ring the deployment area and leave room for a base.
                self.add_district(x, y, 16, 15, 22)
            else:
                count = 22 if name in region["capitals"] else 14 if name in region["exchanges"] else 8
                self.add_district(x, y, count, 2, 11)

        # Villages between the cities.
        villages = []
        candidates = sorted(self.roads)
        self.rng.shuffle(candidates)
        for x, y in candidates:
            if len(villages) >= region["villages"]:
                break
            if (self.near_start(x, y, 26) or any(math.hypot(x - a, y - b) < 24 for a, b in villages)
                    or any(math.hypot(x - a, y - b) < 16 for a, b in self.towns.values())):
                continue
            villages.append((x, y))
            for dx, dy in ((-3, -3), (1, -3), (-3, 2), (2, 2), (5, -1)):
                self.add_house(x + dx, y + dy, rural=True)

        # Fields sit off the road with room for a windmill and a clear vehicle lane.
        farms = []
        self.rng.shuffle(candidates)
        for x, y in candidates:
            if len(farms) >= region["farms"]:
                break
            if self.near_start(x, y, 20) or any(math.hypot(x - a, y - b) < 22 for a, b in farms):
                continue
            if not self.clear_patch(x - 2, y + 2, 5, 2):
                continue
            farms.append((x, y))
            yard = ("windmill", "v06", "v12")[len(farms) % 3]
            self.place(yard, x + 2, y + 2, *self.size(yard), reach=1)
            crop = f"v{self.rng.randint(14, 18)}"
            for a in range(x - 2, x + 1):
                for b in (y + 2, y + 3):
                    self.add_actor(crop, a, b)

    def add_trees(self):
        """Single trees and copses in the woods, and boulders' worth of scrub on high ground."""
        singles = ["t01", "t02", "t03", "t05", "t06", "t07", "t08", "t10", "t12", "t15", "t16", "t17"]
        copses = ["tc01", "tc02", "tc03", "tc04", "tc05"]
        for y in range(4, self.height - 4):
            for x in range(4, self.width - 4):
                tile = self.tiles[y][x][0]
                chance = {tileset.FOREST: 0.022, tileset.FOREST_SNOW: 0.015, tileset.HIGHLAND: 0.006}.get(tile, 0)
                if self.rng.random() >= chance or (x, y) in self.roads or self.near_start(x, y, 22):
                    continue
                kind = self.rng.choice(copses if tile == tileset.FOREST and self.rng.random() < 0.3 else singles)
                cells = [(x + i, y + j) for i, j in self.shapes[kind]]
                around = {(a + dx, b + dy) for a, b in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
                if (around & (self.used | self.roads) or any(p in self.resources for p in cells)
                        or any(self.terrain(*p) not in PASSABLE - {"Road", "Bridge", "Beach"} for p in cells)):
                    continue
                self.add_actor(kind, x, y)

    def reachable(self):
        starts = list(self.info["starts"].items())
        blocked = self.used.copy()
        for name, (sx, sy) in starts:
            blocked.difference_update((x, y) for x in range(sx - 3, sx + 4) for y in range(sy - 3, sy + 4))
            nearby = [kind for p, (kind, _) in self.resources.items() if math.dist(p, (sx, sy)) <= 22]
            assert nearby.count(ORE) == 135 and nearby.count(GEMS) == 13, f"Unequal resources at {name}"
        first = tuple(starts[0][1])
        seen = {first}
        queue = deque([first])
        while queue:
            x, y = queue.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = (x + dx, y + dy)
                if n not in seen and n not in blocked and self.inside(*n, 1) and self.terrain(*n) in PASSABLE:
                    seen.add(n)
                    queue.append(n)
        return {name: tuple(p) in seen for name, p in starts}, len(seen)

    def save(self):
        target = MAPS / self.region["map"]
        target.mkdir(parents=True, exist_ok=True)
        w, h = self.width, self.height
        data = bytearray(struct.pack("<BHHIII", 2, w, h, 17, 0, 17 + 3 * w * h))
        for x in range(w):
            for y in range(h):
                data += struct.pack("<HB", *self.tiles[y][x])
        for x in range(w):
            for y in range(h):
                data += struct.pack("<BB", *self.resources.get((x, y), (0, 0)))
        (target / "map.bin").write_bytes(data)

        names = [f"Multi{i}" for i in range(len(self.info["starts"]))]
        lines = ["MapFormat: 12", "", "RequiresMod: ezd", "", f"Title: {self.region['title']}", "",
                 "Author: Europe Zero Day", "", "Tileset: TEMPERAT", "", f"MapSize: {w},{h}", "",
                 f"Bounds: 1,1,{w - 2},{h - 2}", "", "Visibility: Lobby", "", "Categories: Conquest", "",
                 "Players:",
                 "\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True",
                 "\t\tNonCombatant: True", "\t\tFaction: england",
                 "\tPlayerReference@Creeps:", "\t\tName: Creeps", "\t\tNonCombatant: True",
                 "\t\tFaction: england", f"\t\tEnemies: {', '.join(names)}"]
        for n in names:
            lines += [f"\tPlayerReference@{n}:", f"\t\tName: {n}", "\t\tPlayable: True",
                      "\t\tFaction: Random", "\t\tEnemies: Creeps"]
        lines += ["", "Actors:"]
        for i, (kind, x, y) in enumerate(self.actors):
            lines += [f"\tActor{i}: {kind}", "\t\tOwner: Neutral", f"\t\tLocation: {x},{y}"]
        lines += ["", "Rules: rules.yaml"]
        if self.local:
            lines += ["", "FluentMessages: names.ftl"]
        (target / "map.yaml").write_text("\n".join(lines) + "\n")
        # Spawn points are in the same order as the region's starts.
        homelands = ["england" if n == "uk" else n for n in self.info["starts"]]
        rules, names = [], []
        for kind, (base, title) in self.local.items():
            key = f"actor-{kind.replace('.', '-')}-name"
            cells = self.shapes[base]
            w, h = self.size(base)
            footprint = " ".join("".join("x" if (i, j) in cells else "_" for i in range(w)) for j in range(h))
            # Always civilian scenery, whichever building the art comes from.
            rules.append(f"{kind}:\n\tInherits: V01\n\tRenderSprites:\n\t\tImage: {base}\n"
                         f"\tBuilding:\n\t\tFootprint: {footprint}\n\t\tDimensions: {w},{h}\n"
                         f"\tTooltip:\n\t\tName: {key}\n")
            names.append(f"{key} = {title}\n")
        # testmap.py appends to the last node, so World stays at the end.
        rules.append(f"World:\n\tHomelandStartingLocations:\n\t\tHomelands: {', '.join(homelands)}\n")
        (target / "rules.yaml").write_text("\n".join(rules))
        (target / "names.ftl").write_text("".join(names))
        self.preview().save(target / "map.png")

    def preview(self):
        head = tileset.TILESET.read_text().split("\nTemplates:")[0]
        colours = {}
        for block in head.split("\tTerrainType@")[1:]:
            fields = dict(line.strip().split(": ", 1) for line in block.split("\n") if ": " in line)
            colours[fields["Type"]] = tuple(bytes.fromhex(fields["Color"][:6]))
        image = Image.new("RGB", (self.width, self.height))
        for y in range(self.height):
            for x in range(self.width):
                image.putpixel((x, y), colours[self.terrain(x, y)])
        for x, y in self.resources:
            image.putpixel((x, y), colours["Ore" if self.resources[x, y][0] == ORE else "Gems"])
        return image


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "europe"
    world = Builder(name)
    world.waterways()
    world.paint_ground()
    world.add_starts()
    world.add_cities()
    world.add_landmarks()
    world.add_fair_sites()
    world.add_roads()
    world.add_settlements()
    world.add_trees()
    reach, cells = world.reachable()
    assert all(reach.values()), reach
    world.save()
    big = world.preview()
    big = big.resize((big.width * 3, big.height * 3), Image.NEAREST)
    draw = ImageDraw.Draw(big)
    dots = {"capital": (255, 220, 0), "exchange": (0, 230, 255), "airport": (255, 255, 255),
            "oilb": (20, 20, 20), "powr": (255, 120, 0), "mpspawn": (255, 30, 30),
            "ezbank": (160, 240, 110), "ezport": (40, 120, 255)}
    for kind, x, y in world.actors:
        if kind in dots:
            r = 7 if kind == "mpspawn" else 4
            draw.ellipse((x * 3 - r, y * 3 - r, x * 3 + r, y * 3 + r), fill=dots[kind], outline=(0, 0, 0))
    big.save(world.out / f"{name}.png")
    print(f"actors={len(world.actors)} road_cells={len(world.roads)} bridges={len(world.bridges)} walkable={cells}")
    for name, sites in world.fair.items():
        print(f"  {name}: " + ", ".join(f"{kind} {walk}" for kind, _, _, walk in sites))
    print(f"reachable from {next(iter(reach))}:", reach)
    return 0 if all(reach.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
