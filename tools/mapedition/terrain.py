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
ROADS = [227, 228]
TREES = ["t01", "t02", "t03", "t05", "t06", "t07", "t08", "t10", "t12", "t15", "t16", "t17"]
PASSABLE = {"Clear", "Rough", "Road", "Beach", "Ore", "Gems", "Bridge"}
TREE_SHARE = 0.045


def templates():
    """{id: (width, height, {index: terrain}, image)} of stock TEMPERAT."""
    text = (ROOT / "engine/mods/ra/tilesets/temperat.yaml").read_text()
    result = {}
    for block in re.split(r"(?m)^\tTemplate@", text.split("\nTemplates:\n")[1])[1:]:
        tid = int(re.search(r"(?m)^\t\tId: (\d+)", block)[1])
        w, h = map(int, re.search(r"(?m)^\t\tSize: (\d+),(\d+)", block).groups())
        kinds = {int(i): k for i, k in re.findall(r"(?m)^\t\t\t(\d+): (\w+)", block)}
        result[tid] = (w, h, kinds, re.search(r"(?m)^\t\tImages: ([^,\n]+)", block)[1].strip())
    return result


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

        forest, out = [], {}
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
                new = CLEAR
            elif tid == RIDGE:
                new = rng.choice(ROCKS)
            elif ROAD <= tid < ROAD + 16:
                new = rng.choice(ROADS)
            elif RIVER <= tid < RIVER + 16:
                new = 1
            if new is not None:
                out[p] = (new, rng.randrange(16) if new == CLEAR else 0)
            else:
                out[p] = (tid - SNOW_OFFSET if tid >= SNOW_OFFSET else tid, index)
        self.tiles = out
        table = templates()
        bad = {t for t in out.values() if t[0] != CLEAR and (t[0] not in table or t[1] not in table[t[0]][2])}
        assert not bad, f"Tiles stock RA lacks: {sorted(bad)[:5]}"
        self.terrain = {p: "Clear" if t == CLEAR else table[t][2][i] for p, (t, i) in out.items()}
        self.plant(forest, shapes, used, near_start, rng)
        self.check(shapes, starts)

    def plant(self, forest, shapes, used, near_start, rng):
        """Forest is its own terrain in the mod; here it becomes scattered stock trees."""
        blocked = set(used)
        roads = {p for p, k in self.terrain.items() if k in ("Road", "Bridge")}
        count = 0
        rng.shuffle(forest)
        for x, y in forest[:int(len(forest) * TREE_SHARE * 3)]:
            if count >= len(forest) * TREE_SHARE:
                break
            kind = rng.choice(TREES)
            cells = [(x + i, y + j) for i, j in shapes[kind]]
            around = {(a + i, b + j) for a, b in cells for i in (-1, 0, 1) for j in (-1, 0, 1)}
            if (around & (blocked | roads) or near_start(x, y, 22)
                    or not all(3 <= a < self.width - 3 and 3 <= b < self.height - 3 and not self.resource(a, b)
                               and self.terrain[a, b] == "Clear" for a, b in cells)):
                continue
            self.actors.append((kind, x, y))
            blocked.update(cells)
            count += 1

    def check(self, shapes, starts):
        """Every start reaches the others on foot."""
        blocked = {(x + i, y + j) for k, x, y in self.actors if k != "mpspawn" for i, j in shapes[k.lower()]}
        blocked -= {(x + i, y + j) for x, y in starts for i in range(-3, 4) for j in range(-3, 4)}
        seen, queue = {starts[0]}, deque([starts[0]])
        while queue:
            x, y = queue.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = x + dx, y + dy
                    if n not in seen and n not in blocked and self.terrain.get(n) in PASSABLE:
                        seen.add(n)
                        queue.append(n)
        cut = [s for s in starts if s not in seen]
        assert not cut, f"Starts cut off from the rest: {cut}"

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
            if kind in TREES or kind.startswith("tc"):
                image.putpixel((x, y), colours["Tree"])
        return image
