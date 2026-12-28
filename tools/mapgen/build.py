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
from collections import Counter, deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import geo
import labels
import tileset
from landmarks import LANDMARKS, image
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
# Credits a minute (1500 ticks) a capturable place pays: amount * 1500 / interval, from civic.yaml and RA's OILB.
# Countries with a national tech centre.
EUROPE = "england france germany italy spain poland ukraine russia turkey sweden".split()
INCOME = {"capital": 900, "ezport": 600, "ezbank": 480, "oilb": 400, "exchange": 360}
# Houses soldiers can hold, and the scenery of the same size they take over. They start one cell above their walls,
# where the soldiers land when they are thrown out (see civic.yaml).
GARRISONS = {"ezchurch": ("v01",), "ezhouse": ("v02", "v03", "v04"), "ezlighthouse": ("lhus",)}
MOVES = [(dx, dy, math.hypot(dx, dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def distances(start, passable):
    """Walking distance from a start to every reachable cell, in eight directions."""
    cost, queue = {start: 0}, [(0, start)]
    while queue:
        d, (x, y) = heapq.heappop(queue)
        if d > cost[x, y]:
            continue
        for dx, dy, step in MOVES:
            p = x + dx, y + dy
            if d + step < cost.get(p, math.inf) and passable(p):
                cost[p] = d + step
                heapq.heappush(queue, (d + step, p))
    return cost


def reach(cost, x, y, cells):
    """Walking distance to a building: to the nearest cell beside it."""
    return min((cost.get((x + i + dx, y + j + dy), math.inf) for i, j in cells
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)), default=math.inf)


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


def connected(cells, start=None):
    """The part of cells joined to start in eight directions, or the largest part."""
    left, best = set(cells), set()
    while left:
        first = start or left.pop()
        part, queue = {first}, [first]
        for x, y in queue:
            for dx, dy, _ in MOVES:
                p = x + dx, y + dy
                if p in left and p not in part:
                    part.add(p)
                    queue.append(p)
        if start:
            return part
        left -= part
        best = max(best, part, key=len)
    return best


def sea_access(start, terrain, sea, land):
    """Distances from a start to the nearest shipyard site and the nearest beach a transport can unload on.

    The yard needs 3x3 open sea with buildable ground 8 cells or nearer, as its rules demand; land is what the start
    reaches on foot.
    """
    sx, sy = start
    yard = min((math.dist(start, (x + 1, y + 1)) for x, y in sea
                if abs(x - sx) <= 40 and abs(y - sy) <= 40
                and all((x + i, y + j) in sea for i in range(3) for j in range(3))
                and any((x + i, y + j) in land and terrain[x + i, y + j] in BUILDABLE
                        for i in range(-7, 10) for j in range(-7, 10))), default=math.inf)
    return yard, min((math.dist(start, p) for p in landings(terrain, sea, land)), default=math.inf)


def landings(terrain, sea, land):
    """Beach cells that touch the sea and lead inland."""
    return [(x, y) for x, y in land if terrain[x, y] == "Beach"
            and any((x + dx, y + dy) in sea for dx, dy, _ in MOVES)]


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
        self.frame = geo.make_frame(self.region)
        flat = [tuple(map(int, line.split())) for line in (self.out / "tiles.txt").read_text().split("\n") if line]
        assert len(flat) == self.width * self.height, "tiles.txt does not match geo.json"
        self.tiles = [flat[y * self.width:(y + 1) * self.width] for y in range(self.height)]
        # make.sh generates the shared tileset. Do not silently rewrite it on a regional rebuild.
        _, self.blocks = tileset.templates(tileset.TILESET.read_text())
        self.types = tileset.terrain_table()
        if self.region.get("forward_bases"):
            self.dry_starts()
        self.resources = {}
        self.actors = []  # (type, x, y)
        self.shapes = footprints()
        self.local = {}  # map-local actor type: (base actor, name)
        self.used = set()
        self.towns = {self.region["starts"][name][0]: tuple(p) for name, p in self.info["starts"].items()}
        self.roads = set()
        self.bridges = []
        self.fair = {}
        self.landmarks = self.region.get("landmarks", LANDMARKS)
        self.forward = []
        self.rng = random.Random(7)

    def dry_starts(self):
        """Nudge a coastal capital inland where the tiled shore reaches into its deployment area."""
        def dry(x, y, r):
            return all(self.inside(a, b) and self.terrain(a, b) not in {"Water", "Beach", "River", "Rock"}
                       for a in range(x - r, x + r + 1) for b in range(y - r, y + r + 1))

        for name, (x, y) in self.info["starts"].items():
            if dry(x, y, 4):
                continue
            near = sorted(((a, b) for a in range(x - 14, x + 15) for b in range(y - 14, y + 15)),
                          key=lambda p: (math.dist(p, (x, y)), p))
            self.info["starts"][name] = list(next((p for p in near if dry(*p, 8)), (x, y)))

    def inside(self, x, y, margin=2):
        return margin <= x < self.width - margin and margin <= y < self.height - margin

    def terrain(self, x, y):
        return self.types[self.tiles[y][x]]

    def cell(self, lon, lat):
        return tuple(round(v) for v in self.frame.cell(lon, lat))

    def lonlat(self, x, y):
        return self.frame.lonlat(x, y)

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
        for line in geo.river_lines(self.region["rivers"] | self.region.get("river_aliases", {"Rhin", "Dnipro", "Dnepre"})):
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

        if self.region.get("by_sea"):
            self.thin(river)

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
            # Two cells thick so no diagonal step slips through, and long enough for a crossing of any width.
            for i in range(2, 20):
                for d in (1, 2):
                    for a, b in [(x - i, y + d + (i - 2) // 3), (x + i, y - d - (i - 2) // 3)]:
                        self.tiles[b][a] = (1, 0)
            self.bridge(133, x - 1, y)
            self.roads.update([(x, y - 1), (x + 2, y + 2)])

    @staticmethod
    def thin(river):
        """Reduce a delta whose arms fill a block of cells to single courses, without cutting any."""
        for x, y in sorted(river):
            if not any(all(p in river for p in ((x + dx, y), (x, y + dy), (x + dx, y + dy)))
                       for dx in (-1, 1) for dy in (-1, 1)):
                continue
            ring = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy} & river
            beside = [p for p in neighbours(x, y) if p in ring]
            joined = [beside[0]]
            for p in joined:
                joined += [n for n in neighbours(*p) if n in ring and n not in joined]
            if set(beside) <= set(joined):
                river.discard((x, y))

    def paint_ground(self):
        wood, high, wet, snow = Noise(1, self.region["forest_scale"]), Noise(2, 9), Noise(3, 4), Noise(4, 11)
        dunes, edge = Noise(5, 13), Noise(6, 7)
        cover = sorted((wood.at(x, y) for y in range(0, self.height, 3) for x in range(0, self.width, 3)))
        ranges = geo.fill(self.frame, (self.width * geo.SS, self.height * geo.SS), [
            f for f in geo.features("ne_10m_geography_regions_polys")
            if (f["properties"].get("REGION") == "Europe" or self.region.get("highland_all"))
            and f["properties"].get("FEATURECLA") in ("Range/mtn", "Plateau")
            and (f["properties"].get("NAME") != "PENÍNSULA IBÉRICA" if not self.region.get("highland_all") else
                 f["properties"].get("FEATURECLA") == "Range/mtn" or f["properties"].get("NAME") == "PLATEAU OF TIBET")]).resize((self.width, self.height), Image.BOX)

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
                elif dunes.at(x, y * 2) > 0.45 and any(
                        a <= lon + edge.at(x, y) * 9 - 4.5 <= c and b <= lat + edge.at(y, x) * 9 - 4.5 <= e
                        for a, b, c, e in self.region.get("deserts", ())):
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
                lon, lat = self.lonlat(x, y)
                white = tid == tileset.HIGHLAND and any(a <= lon <= c and b <= lat <= e
                                                        for a, b, c, e in self.region.get("snow_peaks", ()))
                if not white and lat + (snow.at(x, y) - 0.5) * 6 < SNOWLINE:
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

    def place_abroad(self, kind, x, y, reach=10):
        """Like place, but fells woods and never strays far: the nearest open ground may be another island."""
        w, h = self.size(kind)
        ring = sorted(((x + dx, y + dy) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)),
                      key=lambda p: (math.dist(p, (x, y)), p))
        for gap in (1, 0):
            for px, py in ring:
                if self.open_ground(px - gap, py - gap, w + 2 * gap, h + 2 * gap) and (kind != "ezport" or any(
                        self.inside(a, b) and self.terrain(a, b) == "Water"
                        for a in range(px - 4, px + w + 4) for b in range(py - 4, py + h + 4))):
                    for a in range(px - 1, px + w + 1):
                        for b in range(py - 1, py + h + 1):
                            if self.terrain(a, b) != "Urban":
                                self.clear_ground(a, b)
                    self.add_actor(kind, px, py)
                    return px, py
        return None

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
        for key, (_, at, _) in self.landmarks.items():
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
            title, at, parts = self.landmarks[key]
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

    def ore_patch(self, x, y, radius, kind, mine, steps):
        """A full disc of ore or gems around a mine, on reachable open ground."""
        disc = [(x + a, y + b) for a in range(-radius, radius + 1) for b in range(-radius, radius + 1)
                if a * a + b * b <= (14 if radius == 4 else 27 if radius == 5 else 4)]
        if any(p not in steps or not self.open_ground(*p, 1, 1) for p in disc):
            return False
        self.add_actor(mine, x, y)
        for p in disc:
            self.clear_ground(*p)
            self.resources[p] = (kind, 12 if kind == ORE else 3)
        return True

    def add_building(self, kind, x, y, reach=10):
        """A capturable building on the nearest open plot."""
        w, h = self.size(kind)
        spot = self.find_plot(x, y, w, h, reach)
        if spot:
            for a in range(spot[0] - 1, spot[0] + w + 1):
                for b in range(spot[1] - 1, spot[1] + h + 1):
                    self.clear_ground(a, b)
            self.add_actor(kind, *spot)
        return spot

    def add_forward_bases(self):
        """Contested ground between neighbouring starts: rich ore and income worth building forward for."""
        starts = list(self.info["starts"].values())
        pairs = set()
        for i, a in enumerate(starts):
            for j in sorted((j for j in range(len(starts)) if j != i), key=lambda j: math.dist(a, starts[j]))[:3]:
                pairs.add((min(i, j), max(i, j)))
        walkable = set(self.walk(tuple(starts[0])))
        sites = []
        for i, j in sorted(pairs):
            (ax, ay), (bx, by) = starts[i], starts[j]
            mx, my = (ax + bx) // 2, (ay + by) // 2
            candidates = sorted((p for p in walkable if abs(p[0] - mx) <= 45 and abs(p[1] - my) <= 45
                                 and p[0] % 3 == 0 and p[1] % 3 == 0), key=lambda p: (math.dist(p, (mx, my)), p))
            for p in candidates:
                if (self.near_start(*p, round(math.dist(starts[i], starts[j]) * 0.3) + 25)
                        or any(math.dist(p, q) < 45 for q in sites)):
                    continue
                if self.forward_base(p, sites, walkable, len(sites) % 2 == 0):
                    break
        self.forward = sites

    def forward_base(self, p, sites, walkable, gems, radius=5):
        if not self.ore_patch(*p, radius, ORE, "mine", walkable):
            return False
        sites.append(p)
        self.towns[f"forward{len(sites)}"] = (p[0], p[1] + 9)
        self.add_building("oilb", p[0] + 8, p[1] - 3)
        self.add_building("ezbank", p[0] - 10, p[1] - 3)
        if gems:
            for dx, dy in ((0, -11), (11, 5), (-11, 5), (0, 12)):
                if self.ore_patch(p[0] + dx, p[1] + dy, 2, GEMS, "gmine", walkable):
                    break
        return True

    def add_riches(self):
        """Forward bases at the region's own places, far from every start, where nobody lives yet."""
        marches = [self.march(tuple(start)) for start in self.info["starts"].values()]
        for name, pos in self.region["riches"].items():
            x, y = self.cell(*pos)
            near = sorted(((a, b) for a in range(x - 14, x + 15) for b in range(y - 14, y + 15) if self.inside(a, b, 8)),
                          key=lambda p: (math.dist(p, (x, y)), p))
            first = next((p for p in near if self.open_ground(*p, 1, 1)), None)
            walkable = set(self.walk(first)) if first else set()
            near = [p for p in near if not self.near_start(*p, 45) and all(m.get(p, math.inf) >= 70 for m in marches)]
            if any(self.forward_base(p, self.forward, walkable, True, radius) for radius in (5, 4, 2) for p in near):
                a, b = self.forward[-1]
                self.add_building("oilb", a + 8, b + 3)
            else:
                print(f"  skipped riches {name}: no room")

    def add_outposts(self):
        """A third ore field for every start, as far out for each, on its own side of the map."""
        far = self.region.get("outpost", round(80 * math.sqrt(self.width / 384)))
        for name, start in self.info["starts"].items():
            steps = self.walk(tuple(start))
            ring = sorted(p for p, d in steps.items() if far - 15 <= d <= far + 30 and self.own_side(name, p, 0))
            self.rng.shuffle(ring)
            # Well on its own side if possible; a start hemmed in by others goes up to the halfway line.
            for x, y in sorted(ring, key=lambda p: (not self.own_side(name, p, 6), abs(steps[p] - far) // 3)):
                if math.dist((x, y), start) >= 40 and self.ore_patch(x, y, 4, ORE, "mine", steps):
                    self.fair[name].append(("outpost", x, y, steps[x, y]))
                    break
            else:
                print(f"  no outpost for {name}")

    def march(self, start):
        """Like walk, but in eight directions as units move."""
        near = {(start[0] + a, start[1] + b) for a in range(-3, 4) for b in range(-3, 4)}
        return distances(start, lambda p: self.inside(*p) and self.terrain(*p) in PASSABLE
                         and (p not in self.used or p in near))

    def level_starts(self):
        """Raise the poorest starts to the region's floors of ore, income and open ground (see fairness.py)."""
        floors = self.region["floors"]
        for name, start in self.info["starts"].items():
            start = tuple(start)
            added = Counter()
            cost = self.march(start)
            ring = sorted((p for p in cost if 27 <= math.dist(p, start) <= 29 and self.own_side(name, p, 0)),
                          key=lambda p: (cost[p], p))
            missing = floors["ore"] - sum(p in cost and math.dist(p, start) <= 30 for p in self.resources)
            while missing > 5:
                # Outside the 22 cells where every start has the same opening fields.
                radius = next((r for r in ((4, 2) if missing > 20 else (2,))
                               if any(self.ore_patch(*p, r, ORE, "mine", cost) for p in ring)), None)
                if not radius:
                    print(f"  no more ore for {name}")
                    break
                missing -= 45 if radius == 4 else 13
                added["ore"] += 1

            for within, nearest in ((40, 22), (60, 42)):
                while True:
                    cost = self.march(start)
                    sites = [(x, y, reach(cost, x, y, self.shapes[k]), INCOME[k]) for k, x, y in self.actors if k in INCOME]
                    missing = floors["income"][within] - sum(pay for *_, d, pay in sites if d <= within)
                    if missing <= 150:
                        break
                    kind = "ezbank" if missing > INCOME["oilb"] else "oilb"
                    if self.region.get("by_sea") and missing >= INCOME["capital"]:
                        kind = "capital"  # An island has no room for the same income in small coins.
                    w, h = self.size(kind)
                    spot = None
                    # A narrow peninsula has to take them closer together.
                    spreads = [(23, 9, nearest, 1), (20, 6, nearest, 1)]
                    if self.region.get("by_sea"):
                        # An island is small: closer together, then wall to wall, then nearer to the base.
                        spreads += [(18, 5, nearest + 1, 1), (18, 4, nearest + 1, 0), (18, 4, nearest - 12, 0)]
                    for clear, apart, least, gap in spreads:
                        ring = sorted(p for p, d in cost.items() if least <= d <= within - (5 if clear > 18 else 2)
                                      and self.own_side(name, p, 3) and not self.near_start(*p, clear)
                                      and all(math.dist(p, s[:2]) >= apart for s in sites))
                        self.rng.shuffle(ring)
                        spot = next((p for p in ring if self.open_ground(p[0] - gap, p[1] - gap, w + 2 * gap, h + 2 * gap)), None)
                        if spot:
                            break
                    if not spot:
                        print(f"  no more income within {within} for {name}")
                        break
                    for a in range(spot[0] - 1, spot[0] + w + 1):
                        for b in range(spot[1] - 1, spot[1] + h + 1):
                            self.clear_ground(a, b)
                    self.add_actor(kind, *spot)
                    added[kind] += 1

            # Fell the nearest woods until there is room for a base.
            disc = sorted((p for p in self.march(start) if math.dist(p, start) <= 20 and p not in self.resources),
                          key=lambda p: (math.dist(p, start), p))
            missing = floors["room"] - sum(self.terrain(*p) in BUILDABLE for p in disc)
            for x, y in [p for p in disc if self.terrain(*p) in {"Forest", "Marsh"}][:max(0, missing)]:
                snowy = self.tiles[y][x][0] == tileset.FOREST_SNOW
                self.tiles[y][x] = (LAND_TILE + tileset.SNOW_OFFSET * snowy, self.rng.randrange(16))
                added["cleared"] += 1
            print(f"  levelled {name}: {dict(added)}")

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
                spot = self.place_abroad(kind, x, y) if region.get("by_sea") else self.place(kind, x, y, w, h)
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
        if self.region.get("by_sea"):
            # A port's doorstep may have been built over since.
            for name, (x, y) in self.towns.items():
                near = ((x + dx, y + dy) for r in range(12) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
                        if max(abs(dx), abs(dy)) == r)
                self.towns[name] = next((p for p in near if self.inside(*p) and p not in blocked
                                         and self.terrain(*p) in PASSABLE - {"Beach", "Bridge"}), (x, y))
        for route in self.region["routes"]:
            towns = route.split()
            for a, b in zip(towns, towns[1:]):
                try:
                    self.connect(self.towns[a], self.towns[b], blocked)
                except ValueError as error:
                    if not self.region.get("by_sea"):
                        raise
                    print(f"  {a} to {b}: {error}")  # check.py still wants roads between starts on one land.
        # A spur from the nearest town to every forward base.
        hubs = {t for route in self.region["routes"] for t in route.split()}
        for n, site in enumerate(self.forward, 1):
            base = self.towns[f"forward{n}"]
            if self.region.get("by_sea"):
                land = self.walk(site)
                hubs = {t for route in self.region["routes"] for t in route.split() if self.towns[t] in land}
                if not hubs:
                    continue  # An island without roads.
            hub = min(hubs, key=lambda t: math.dist(self.towns[t], site))
            spot = self.find_patch(*base, 1, 1, gap=0)
            if spot:
                try:
                    self.connect(self.towns[hub], spot, blocked | self.used | self.resources.keys())
                except ValueError:
                    pass  # A base walled in by its own surroundings goes without a spur.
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
                self.add_district(x, y, round(16 * region.get("house_share", 1)), 15, 22)
            else:
                count = 22 if name in region["capitals"] else 14 if name in region["exchanges"] else 8
                # Every house is an actor the game has to carry: bigger maps build their towns sparser.
                self.add_district(x, y, round(count * region.get("house_share", 1)), 2, 11)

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
                if self.rng.random() >= chance / self.region.get("tree_thinning", 1) or (x, y) in self.roads or self.near_start(x, y, 22):
                    continue
                kind = self.rng.choice(copses if tile == tileset.FOREST and self.rng.random() < 0.3 else singles)
                cells = [(x + i, y + j) for i, j in self.shapes[kind]]
                around = {(a + dx, b + dy) for a, b in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
                if (around & (self.used | self.roads) or any(p in self.resources for p in cells)
                        or any(self.terrain(*p) not in PASSABLE - {"Road", "Bridge", "Beach"} for p in cells)):
                    continue
                self.add_actor(kind, x, y)

    def add_garrisons(self):
        """Houses to garrison: one halfway to each start's nearest enemy, then the same number near every start.

        Bridges and passes come first, then churches, lighthouses and houses of the towns. Town houses already
        on the map are turned into garrison houses, so most of them cost no extra actor.
        """
        wanted = self.region["garrisons"]
        starts = {name: tuple(p) for name, p in self.info["starts"].items()}
        costs = {name: self.march(p) for name, p in starts.items()}
        fixed = set()
        for key, (x, y) in ((k, (x, y)) for k, x, y in self.actors if k.startswith("lm.")):
            fixed.update((x + i, y + j) for i in range(-6, 7) for j in range(-6, 7))
        gates = [(x + 2, y + 2) for x, y in self.bridges]
        for (lon, lat), (east, north) in self.region["passes"].values():
            gates += [self.cell(lon + (east - lon) * t, lat + (north - lat) * t) for t in (0.3, 0.5, 0.7)]

        sites = {}  # (x, y): (kind, rank, scenery it replaces)
        for kind, x, y in self.actors:
            new = next((k for k, old in GARRISONS.items() if kind in old), None)
            if (new and (x, y) not in fixed and (x, y - 1) not in self.used and self.inside(x, y - 1)
                    and self.terrain(x, y - 1) in PASSABLE):
                gate = any(math.dist((x, y), g) <= 7 for g in gates)
                sites[x, y - 1] = new, 0 if gate else 2 if new == "ezhouse" else 1, kind
        for i, (gx, gy) in enumerate(gates):
            plots = [(gx + a, gy + b) for a in range(-6, 6) for b in range(-6, 6)]
            plot = min((p for p in plots if p not in sites and self.open_ground(p[0] - 1, p[1], 4, 4)),
                       key=lambda p: (math.dist(p, (gx, gy)), p), default=None)
            if plot:
                sites[plot] = ("ezhouse", "ezchurch")[i % 2], 0, None
        reaches = {p: {n: reach(cost, *p, self.shapes[kind]) for n, cost in costs.items()}
                   for p, (kind, _, _) in sites.items() if not self.near_start(*p, 20)}
        pairs = sorted({tuple(sorted((n, min((m for m in starts if m != n), key=lambda m: costs[n].get(starts[m], math.inf)))))
                        for n in starts})
        order = sorted(reaches)

        def plan(rng):
            """One random choice of sites, and how uneven it is."""
            taken, missing = {}, 0

            def count(name, within):
                return sum(ds[name] <= within for ds in taken.values())

            def free(p):
                """Clear of the other houses, and no start gets more than its number."""
                return (all(math.dist(p, q) >= 10 for q in taken)
                        and all(count(n, within) < number for n, d in reaches[p].items()
                                for within, number in wanted.items() if d <= within))

            def take(sites_left, cost):
                p = min(sites_left, key=lambda p: cost(p) + 4 * sites[p][1] + rng.uniform(0, 12), default=None)
                if p:
                    taken[p] = reaches[p]
                return bool(p)

            for a, b in rng.sample(pairs, len(pairs)):
                missing += not take([p for p in order if min(reaches[p][a], reaches[p][b]) > min(wanted)
                                     and abs(reaches[p][a] - reaches[p][b]) <= 0.12 * (reaches[p][a] + reaches[p][b]) < math.inf
                                     and free(p)], lambda p: (reaches[p][a] + reaches[p][b]) / 4)
            nearer = 20
            for within, number in sorted(wanted.items()):
                for name in rng.sample(sorted(starts), len(starts)):
                    while count(name, within) < number:
                        if not take([p for p in order if nearer < reaches[p][name] <= within and free(p)],
                                    lambda p: abs(reaches[p][name] - within + 6)):
                            missing += 10 * (number - count(name, within))
                            break
                nearer = within
            nearest = zip(*(sorted(ds[n] for ds in taken.values())[:max(wanted.values())] for n in starts))
            uneven = sum(max(ds) - min(ds) for ds in nearest)
            gain = 2 * sum(sites[p][1] == 0 for p in taken) + 6 * len({sites[p][0] for p in taken})
            return 100 * missing + uneven - gain, sorted(taken)

        # Its own dice, so the rest of the map stays as it was.
        rng = random.Random(1)
        score, taken = min(plan(rng) for _ in range(300))
        for p in taken:
            kind, _, old = sites[p]
            if old:
                self.actors[self.actors.index((old, p[0], p[1] + 1))] = (kind, *p)
                continue
            for a in range(p[0] - 1, p[0] + 3):
                for b in range(p[1], p[1] + 4):
                    self.clear_ground(a, b)
            self.add_actor(kind, *p)
        print("  garrisons:", dict(Counter(k for k, *_ in self.actors if k in GARRISONS)),
              f"{sum(sites[p][1] == 0 for p in taken)} at bridges and passes, score {score:.0f}")

    def reachable(self):
        starts = list(self.info["starts"].items())
        blocked = self.used.copy()
        for name, (sx, sy) in starts:
            blocked.difference_update((x, y) for x in range(sx - 3, sx + 4) for y in range(sy - 3, sy + 4))
            nearby = [kind for p, (kind, _) in self.resources.items() if math.dist(p, (sx, sy)) <= 22]
            assert nearby.count(ORE) == 135 and nearby.count(GEMS) == 13, f"Unequal resources at {name}"
        terrain = {(x, y): self.terrain(x, y) for x in range(1, self.width - 1) for y in range(1, self.height - 1)}
        land = {p for p, t in terrain.items() if t in PASSABLE and p not in blocked}
        first = connected(land, tuple(starts[0][1]))
        if not self.region.get("by_sea"):
            return {name: tuple(p) in first for name, p in starts}, len(first)
        # Joined by water: a shipyard and a landing beach on the same ocean for every start.
        sea = connected({p for p, t in terrain.items() if t == "Water"})
        return {name: max(sea_access(tuple(p), terrain, sea, connected(land, tuple(p)))) <= 22
                for name, p in starts}, len(land)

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
        # Spawn points and slots are in the same order as the region's starts.
        homelands = ["england" if n == "uk" else n for n in self.info["starts"]]
        for n, country in zip(names, homelands):
            faction = [f"\t\tFaction: {country}", "\t\tLockFaction: True"] if self.region.get("lock_countries") else ["\t\tFaction: Random"]
            lines += [f"\tPlayerReference@{n}:", f"\t\tName: {n}", "\t\tPlayable: True", *faction, "\t\tEnemies: Creeps"]
        lines += ["", "Actors:"]
        for i, (kind, x, y) in enumerate(self.actors):
            lines += [f"\tActor{i}: {kind}", "\t\tOwner: Neutral", f"\t\tLocation: {x},{y}"]
        lines += ["", "Rules: rules.yaml"]
        if self.local:
            lines += ["", "FluentMessages: names.ftl"]
        (target / "map.yaml").write_text("\n".join(lines) + "\n")
        rules, names = [], []
        for kind, (base, title) in self.local.items():
            key = f"actor-{kind.replace('.', '-')}-name"
            cells = self.shapes[base]
            w, h = self.size(base)
            footprint = " ".join("".join("x" if (i, j) in cells else "_" for i in range(w)) for j in range(h))
            # Always civilian scenery, whichever building the art comes from.
            rules.append(f"{kind}:\n\tInherits: V01\n\tRenderSprites:\n\t\tImage: {image(kind, base)}\n"
                         f"\tBuilding:\n\t\tFootprint: {footprint}\n\t\tDimensions: {w},{h}\n"
                         f"\tTooltip:\n\t\tName: {key}\n")
            names.append(f"{key} = {title}\n")
        if self.region.get("by_sea"):
            # Air transport across the oceans, see mods/ezd/rules/transport.yaml.
            rules.append("Player:\n\tLobbyPrerequisiteCheckbox@OCEANS:\n\t\tEnabled: True\n")
        if set(homelands) - set(EUROPE):
            # Countries without a national tech centre: mods/ezd/rules/national.yaml.
            nations = "\tLobbyPrerequisiteCheckbox@NATIONS:\n\t\tEnabled: False\n"
            rules.append(nations if rules and rules[-1].startswith("Player:") else "Player:\n" + nations)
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
        starts = [(x, y) for kind, x, y in self.actors if kind == "mpspawn"]
        return labels.annotate(image, starts, ["england" if n == "uk" else n for n in self.info["starts"]])


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "europe"
    world = Builder(name)
    world.waterways()
    world.paint_ground()
    world.add_starts()
    world.add_cities()
    world.add_landmarks()
    world.add_fair_sites()
    if world.region.get("forward_bases"):
        world.add_outposts()
        world.add_forward_bases()
    if world.region.get("riches"):
        world.add_outposts()
        world.add_riches()
    world.level_starts()
    world.add_roads()
    world.add_settlements()
    world.add_trees()
    if world.region.get("garrisons"):
        world.add_garrisons()
    reach, cells = world.reachable()
    assert all(reach.values()), reach
    world.save()
    big = world.preview()
    big = big.resize((big.width * 3, big.height * 3), Image.NEAREST)
    draw = ImageDraw.Draw(big)
    dots = {"capital": (255, 220, 0), "exchange": (0, 230, 255), "airport": (255, 255, 255),
            "oilb": (20, 20, 20), "powr": (255, 120, 0), "mpspawn": (255, 30, 30),
            "ezbank": (160, 240, 110), "ezport": (40, 120, 255), **dict.fromkeys(GARRISONS, (230, 80, 230))}
    for kind, x, y in world.actors:
        if kind in dots:
            r = 7 if kind == "mpspawn" else 4
            draw.ellipse((x * 3 - r, y * 3 - r, x * 3 + r, y * 3 + r), fill=dots[kind], outline=(0, 0, 0))
    big.save(world.out / f"{name}.png")
    print(f"forward_bases={len(getattr(world, 'forward', []))}")
    print(f"actors={len(world.actors)} road_cells={len(world.roads)} bridges={len(world.bridges)} walkable={cells}")
    for name, sites in world.fair.items():
        print(f"  {name}: " + ", ".join(f"{kind} {walk}" for kind, _, _, walk in sites))
    print(f"reachable from {next(iter(reach))}:", reach)
    return 0 if all(reach.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
