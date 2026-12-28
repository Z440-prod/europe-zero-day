"""The mod's maps in stock TEMPERAT templates only. Reads map.bin and map.yaml, never writes to the mod."""
import random
import re
import struct
import sys
from collections import deque
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "mapgen"))
import build as mapgen  # noqa: E402

CLEAR = 255
SNOW_OFFSET = 1000
HIGHLAND, MARSH, URBAN, FOREST, FOREST_SNOW, HIGHLAND_SNOW, RIDGE = range(2001, 2008)
ROAD, RIVER = 2010, 2030
ROCKS = [216, 217, 218, 219, 220, 221, 222, 57, 97, 103, 104, 105, 106, 505, 506, 508]
ROUGH = [580, 581, 582, 584, 585, 586, 587, 588]
# Cells of stock road templates whose dirt runs out to the given edges (north 1, east 2, south 4, west 8,
# the mod's own order). The 1x1 road tiles 227 and 228 are loose patches and leave a dashed line.
NS, EW = [(215, 3), (195, 1), (178, 2)], [(189, 0), (191, 5), (228, 0), (191, 3)]
ROADS = {0: EW, 1: NS, 4: NS, 5: NS, 2: EW, 8: EW, 10: EW,
         3: [(192, 3)], 6: [(214, 2), (205, 2)], 12: [(194, 4)], 9: [(186, 7)],
         7: [(212, 0)], 11: [(188, 5), (181, 4)], 13: [(186, 5)], 14: [(207, 2), (187, 2)], 15: [(188, 4), (191, 4)]}
TREES = ["t01", "t02", "t03", "t05", "t06", "t07", "t08", "t10", "t12", "t15", "t16", "t17"]
CLUMPS = ["tc01", "tc02", "tc03", "tc04", "tc05"]
HOUSES = ["v01", "v02", "v03", "v04", "v07", "v08", "v09", "v10", "v11", "v14", "v15", "v17", "v18"]
PASSABLE = {"Clear", "Rough", "Road", "Beach", "Ore", "Gems", "Bridge"}
# Share of a forest's cells under trees, and of a city's cells under houses.
TREE_SHARE = 0.041
HOUSE_SHARE = 0.05
STREET_SPACING = 7


def templates(path=ROOT / "engine/mods/ra/tilesets/temperat.yaml"):
    """{id: (width, height, {index: terrain}, image)} of a tileset, stock TEMPERAT unless told otherwise."""
    text = path.read_text()
    result = {}
    for block in re.split(r"(?m)^\tTemplate@", text.split("\nTemplates:\n")[1])[1:]:
        tid = int(re.search(r"(?m)^\t\tId: (\d+)", block)[1])
        w, h = map(int, re.search(r"(?m)^\t\tSize: (\d+),(\d+)", block).groups())
        kinds = {int(i): k for i, k in re.findall(r"(?m)^\t\t\t(\d+): (\w+)", block)}
        result[tid] = (w, h, kinds, re.search(r"(?m)^\t\tImages: ([^,\n]+)", block)[1].strip())
    return result


def flood(start, allowed):
    """Every cell connected to `start`, diagonals included."""
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = x + dx, y + dy
                if n not in seen and allowed(n):
                    seen.add(n)
                    queue.append(n)
    return seen


class Map:
    def __init__(self, folder):
        self.folder = Path(folder)
        data = (self.folder / "map.bin").read_bytes()
        _, self.width, self.height, tiles, _, resources = struct.unpack_from("<BHHIII", data)
        self.tiles = {(i // self.height, i % self.height): struct.unpack_from("<HB", data, tiles + 3 * i)
                      for i in range(self.width * self.height)}
        self.resources = data[resources:]
        self.yaml = (self.folder / "map.yaml").read_text()
        self.actors = [(k, int(x), int(y)) for k, x, y in re.findall(
            r"(?m)^\tActor\d+: (\S+)\n\t\tOwner: \w+\n\t\tLocation: (\d+),(\d+)", self.yaml)]
        assert len(self.actors) == len(re.findall(r"(?m)^\tActor\d+:", self.yaml)), "Unexpected actor layout"

    def resource(self, x, y):
        return self.resources[2 * (x * self.height + y)]

    def shapes(self):
        rules = self.folder / "rules.yaml"
        text = rules.read_text() if rules.exists() else ""
        return mapgen.footprints(text.split("World:")[0])

    def convert(self):
        rng = random.Random(11)
        shapes = self.shapes()
        used = {(x + i, y + j) for k, x, y in self.actors for i, j in shapes[k.lower()]}
        starts = [(x, y) for k, x, y in self.actors if k == "mpspawn"]

        def near_start(x, y, r):
            return any((x - a) ** 2 + (y - b) ** 2 <= r * r for a, b in starts)

        forest, city, out = [], [], {}
        table = templates(ROOT / "mods/ezd/tilesets/europe.yaml")
        lands = self.lands({p: "Clear" if t == CLEAR else table[t][2][i] for p, (t, i) in self.tiles.items()},
                           mapgen.PASSABLE, shapes, starts)
        roads = {}  # {cell: edges it must reach}

        def busy_street(p):
            return p in used or self.resource(*p)

        for p, (tid, index) in sorted(self.tiles.items()):
            busy = p in used or self.resource(*p) or near_start(*p, 22)
            new = None
            if tid in (FOREST, FOREST_SNOW):
                forest.append(p)
                new = CLEAR
            elif tid in (HIGHLAND, HIGHLAND_SNOW, MARSH):
                new = CLEAR
                if not busy and rng.random() < (0.35 if tid == MARSH else 0.12):
                    new = rng.choice(ROUGH)
            elif tid == URBAN:
                # Streets on a grid, so a city reads as one from above.
                city.append(p)
                new = CLEAR
                if not busy_street(p) and (p[0] % STREET_SPACING == 0 or p[1] % STREET_SPACING == 0):
                    roads[p] = 0
            elif tid == RIDGE:
                new = rng.choice(ROCKS)
            elif ROAD <= tid < ROAD + 16:
                new = CLEAR
                roads[p] = tid - ROAD
            elif RIVER <= tid < RIVER + 16:
                new = 1
            if new is not None:
                out[p] = (new, rng.randrange(16) if new == CLEAR else 0)
            else:
                out[p] = (tid - SNOW_OFFSET if tid >= SNOW_OFFSET else tid, index)
        for (x, y), mask in sorted(roads.items()):
            for bit, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                if (x + dx, y + dy) in roads:
                    mask |= 1 << bit
            out[x, y] = rng.choice(ROADS[mask])
        self.tiles = out
        table = templates()
        bad = {t for t in out.values() if t[0] != CLEAR and (t[0] not in table or t[1] not in table[t[0]][2])}
        assert not bad, f"Tiles stock RA lacks: {sorted(bad)[:5]}"
        self.terrain = {p: "Clear" if t == CLEAR else table[t][2][i] for p, (t, i) in out.items()}
        blocked = set(used)
        self.scatter(forest, TREES + CLUMPS * 12, TREE_SHARE, shapes, blocked, near_start, rng)
        self.scatter(city, HOUSES, HOUSE_SHARE, shapes, blocked, near_start, rng)
        self.check(shapes, starts, lands)

    def scatter(self, region, kinds, share, shapes, blocked, near_start, rng):
        """Trees over the mod's forest ground, houses over its urban ground, until `share` of it is covered.
        Every one keeps a free cell around it, so they never wall anything in, and roads stay clear."""
        cells_left = len(region) * share
        cells = list(region)
        rng.shuffle(cells)
        for x, y in cells:
            if cells_left <= 0:
                break
            kind = rng.choice(kinds)
            taken = [(x + i, y + j) for i, j in shapes[kind]]
            around = {(a + i, b + j) for a, b in taken for i in (-1, 0, 1) for j in (-1, 0, 1)}
            if (around & blocked or near_start(x, y, 22)
                    or any(self.terrain.get(p) in ("Road", "Bridge") for p in around)
                    or not all(3 <= a < self.width - 3 and 3 <= b < self.height - 3 and not self.resource(a, b)
                               and self.terrain[a, b] == "Clear" for a, b in taken)):
                continue
            self.actors.append((kind, x, y))
            blocked.update(taken)
            cells_left -= len(taken)

    def lands(self, terrain, passable, shapes, starts):
        """[cells that can be reached on foot from each start], the same set for starts on one land."""
        blocked = {(x + i, y + j) for k, x, y in self.actors if k != "mpspawn" for i, j in shapes[k.lower()]}
        blocked -= {(x + i, y + j) for x, y in starts for i in range(-3, 4) for j in range(-3, 4)}
        result = []
        for start in starts:
            known = next((land for land in result if start in land), None)
            result.append(known or flood(start, lambda p: p not in blocked and terrain.get(p) in passable))
        return result

    def check(self, shapes, starts, before):
        """Starts that the mod's map joins by land stay joined. The others each need a beach on one ocean:
        landing craft enter nothing but water and beach."""
        after = self.lands(self.terrain, PASSABLE, shapes, starts)
        cut = [(a, b) for i, a in enumerate(starts) for j, b in enumerate(starts[:i]) if b in before[i] and b not in after[i]]
        assert not cut, f"Starts cut off from each other: {cut}"
        if all(land is after[0] for land in after):
            return
        coasts = []
        for land in after:
            shore = {(x + i, y + j) for x, y in land if self.terrain[x, y] == "Beach" for i in (-1, 0, 1) for j in (-1, 0, 1)}
            coasts.append({p for p in shore if self.terrain.get(p) == "Water"})
        seas = []
        for p in sorted(coasts[0]):
            if not any(p in sea for sea in seas):
                seas.append(flood(p, lambda c: self.terrain.get(c) == "Water"))
        ocean = max(seas, key=lambda sea: (sum(bool(sea & c) for c in coasts), len(sea)), default=set())
        dry = [s for s, coast in zip(starts, coasts) if not coast & ocean]
        assert not dry, f"Starts on other lands, without a beach on the common ocean: {dry}"

    def map_bin(self):
        w, h = self.width, self.height
        data = bytearray(struct.pack("<BHHIII", 2, w, h, 17, 0, 17 + 3 * w * h))
        for x in range(w):
            for y in range(h):
                data += struct.pack("<HB", *self.tiles[x, y])
        return bytes(data + self.resources)

    def preview(self):
        colours = {"Water": (86, 112, 148), "Clear": (40, 68, 40), "Rough": (88, 88, 60), "Road": (136, 116, 80),
                   "Rock": (104, 92, 72), "Tree": (28, 40, 24), "Beach": (176, 156, 120), "River": (90, 120, 160),
                   "Bridge": (150, 150, 150)}
        image = Image.new("RGB", (self.width, self.height))
        for p, kind in self.terrain.items():
            image.putpixel(p, colours.get(kind, (40, 68, 40)))
        for x in range(self.width):
            for y in range(self.height):
                if self.resource(x, y):
                    image.putpixel((x, y), (148, 128, 96) if self.resource(x, y) == 1 else (132, 92, 204))
        for kind, x, y in self.actors:
            if kind in TREES or kind in CLUMPS:
                image.putpixel((x, y), colours["Tree"])
            elif kind in HOUSES:
                image.putpixel((x, y), (176, 156, 140))
        return image
