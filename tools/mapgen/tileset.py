#!/usr/bin/env python3
"""Build the Europe tileset: RA temperate plus snow variants plus four new ground types.

Inputs: the engine's temperat.yaml and snow.yaml, and the two RA palettes extracted into out/art
(see make.sh). Outputs: mods/ezd/tilesets/europe.yaml and the new tiles in mods/ezd/bits.
The new tiles are original noise and shapes; only the palette they index into comes from RA.
"""
import random
import re
import struct
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
ENGINE = ROOT / "engine" / "mods" / "ra" / "tilesets"
ART = HERE / "out" / "art"
BITS = ROOT / "mods" / "ezd" / "bits"
TILESET = ROOT / "mods" / "ezd" / "tilesets" / "europe.yaml"

SNOW_OFFSET = 1000
HIGHLAND, MARSH, URBAN, FOREST, FOREST_SNOW, HIGHLAND_SNOW = range(2001, 2007)
RIDGE, ROAD, RIVER = 2007, 2010, 2030
EDGES = ((0, -1), (1, 0), (0, 1), (-1, 0))
VARIANTS = 12
SIZE = 24

TERRAIN = {  # name: minimap colour
    "Snow": "C8D0D8",
    "Highland": "6E6448",
    "Marsh": "33483A",
    "Urban": "8A8A86",
    "Forest": "17331A",
}


def load_palette(path):
    raw = path.read_bytes()
    return [tuple(min(255, v * 4) for v in raw[i * 3:i * 3 + 3]) for i in range(256)]


def save_tmpra(path, tiles):
    header = bytearray(40)
    index_start = 40 + len(tiles) * SIZE * SIZE
    struct.pack_into("<HHH", header, 0, SIZE, SIZE, len(tiles))
    struct.pack_into("<I", header, 16, 40)
    struct.pack_into("<H", header, 26, 0x2C73)
    struct.pack_into("<i", header, 28, index_start + len(tiles))
    struct.pack_into("<i", header, 36, index_start)
    path.write_bytes(bytes(header) + b"".join(bytes(t) for t in tiles) + bytes(range(len(tiles))))


class Painter:
    def __init__(self, palette):
        self.palette = palette
        # Skip transparency, shadows, player remap and the animated water entries.
        self.usable = [i for i in range(5, 256) if not 80 <= i < 112]
        self.cache = {}

    def nearest(self, rgb):
        rgb = tuple(max(0, min(255, int(v))) for v in rgb)
        if rgb not in self.cache:
            self.cache[rgb] = min(self.usable, key=lambda i: sum((a - b) ** 2 for a, b in zip(self.palette[i], rgb)))
        return self.cache[rgb]

    def tile(self, ground, shade, rng):
        """Our own speckled ground in the given (mean, spread) colour, then the feature drawn over it."""
        mean, spread = ground
        px = []
        for _ in range(SIZE * SIZE):
            light = rng.gauss(0, spread)
            px.append([v + light + rng.gauss(0, 2) for v in mean])
        shade(px, rng)
        return [self.nearest(p) for p in px]


def put(px, x, y, rgb, mix=1.0):
    p = px[(y % SIZE) * SIZE + x % SIZE]
    for i in range(3):
        p[i] = p[i] * (1 - mix) + rgb[i] * mix


def tint(px, rgb, mix):
    for p in px:
        for i in range(3):
            p[i] = p[i] * (1 - mix) + rgb[i] * mix


def blob(px, cx, cy, radius, rgb, mix, rng):
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if d <= radius * radius and (d < (radius - 1) ** 2 or rng.random() < 0.6):
                put(px, x, y, rgb, mix)


def highland(rock, lit):
    def shade(px, rng):
        tint(px, rock, 0.30)
        for _ in range(rng.randint(3, 6)):
            x, y = rng.randrange(SIZE), rng.randrange(SIZE)
            r = rng.randint(1, 2)
            blob(px, x + 1, y + 1, r, (30, 28, 22), 0.55, rng)
            blob(px, x, y, r, lit, 0.75, rng)
    return shade


def marsh(px, rng):
    tint(px, (38, 62, 44), 0.45)
    for _ in range(rng.randint(2, 4)):
        blob(px, rng.randrange(SIZE), rng.randrange(SIZE), rng.randint(2, 4), (40, 60, 78), 0.8, rng)
    for _ in range(14):
        x, y = rng.randrange(SIZE), rng.randrange(SIZE)
        for d in range(3):
            put(px, x, y - d, (140, 140, 70), 0.7)


def urban(px, rng):
    for y in range(SIZE):
        for x in range(SIZE):
            road = x % 12 < 2 or y % 12 < 2
            base = (78, 78, 76) if road else (122, 118, 108)
            noise = rng.randint(-9, 9)
            put(px, x, y, tuple(v + noise for v in base), 0.85)


def ridge(px, rng):
    tint(px, (65, 54, 41), 0.8)
    for cy in range(0, SIZE, 6):
        for cx in range(0, SIZE, 8):
            x, y = cx + rng.randrange(4), cy + rng.randrange(3)
            for h in range(7):
                for i in range(-h, h + 1):
                    light = (125 if i <= -h // 3 else 64 if i < h // 2 else 41) - 3 * h + rng.randint(-7, 7)
                    put(px, x + i, y + h, (light + 9, light, light - 10))


def junction(mask, river):
    # Bit order is north, east, south, west. Curve elbows through a quarter circle.
    corners = {3: (24, 0), 6: (24, 24), 12: (0, 24), 9: (0, 0)}

    def shade(px, rng):
        for y in range(SIZE):
            for x in range(SIZE):
                u, v = x + 0.5, y + 0.5
                if mask in corners:
                    d = abs(((u - corners[mask][0]) ** 2 + (v - corners[mask][1]) ** 2) ** 0.5 - 12)
                else:
                    u, v = u - 12, v - 12
                    d = (u * u + v * v) ** 0.5
                    for i, (dx, dy) in enumerate(EDGES):
                        if mask & (1 << i) and dx * u + dy * v >= 0:
                            d = min(d, abs(dx * v - dy * u))
                if river:
                    d += rng.uniform(-0.7, 0.7)
                    if d > 10:
                        continue
                    if d > 7:
                        colour = (97, 88, 59) if d > 8 else (134, 139, 119)
                    else:
                        colour = (58, 84, 121) if d < 5 else (76, 110, 142)
                else:
                    if d > 9:
                        continue
                    colour = (94, 78, 53) if d > 8 else (151, 148, 123) if d > 7 else (70, 70, 70)
                    if d < 1 and (x + y) % 8 < 4 and mask.bit_count() < 3:
                        colour = (206, 179, 105)
                noise = rng.randint(-9, 9)
                put(px, x, y, tuple(c + noise for c in colour))
    return shade


def forest(leaf, lit):
    def shade(px, rng):
        tint(px, (20, 34, 18), 0.35)
        for _ in range(rng.randint(7, 10)):
            x, y, r = rng.randrange(SIZE), rng.randrange(SIZE), rng.randint(2, 4)
            blob(px, x + 2, y + 2, r, (8, 16, 8), 0.75, rng)
            blob(px, x, y, r, leaf, 0.9, rng)
            blob(px, x - 1, y - 1, max(1, r - 2), lit, 0.8, rng)
    return shade


def make_tiles():
    BITS.mkdir(parents=True, exist_ok=True)
    temperate = Painter(load_palette(ART / "temperat.pal"))
    snow = Painter(load_palette(ART / "snow.pal"))
    # Average colour of RA's temperate and snow ground, so the new tiles sit well beside it.
    grass = ((43, 54, 43), 10)
    white = ((227, 216, 227), 4)
    jobs = {
        "ezhigh.tem": (temperate, grass, highland((110, 92, 62), (150, 136, 100))),
        "ezmarsh.tem": (temperate, grass, marsh),
        "ezurban.tem": (temperate, grass, urban),
        "ezforest.tem": (temperate, grass, forest((34, 70, 30), (66, 104, 44))),
        "ezfsnow.tem": (snow, white, forest((48, 76, 60), (196, 208, 214))),
        "ezhsnow.tem": (snow, white, highland((120, 120, 128), (214, 220, 228))),
        "ezridge.tem": (temperate, grass, ridge),
    }
    for name, (painter, base, shade) in jobs.items():
        rng = random.Random(name)
        save_tmpra(BITS / name, [painter.tile(base, shade, rng) for _ in range(VARIANTS)])
    for name in ("ezroad.tem", "ezriver.tem"):
        rng = random.Random(name)
        save_tmpra(BITS / name, [temperate.tile(grass, junction(mask, name == "ezriver.tem"), rng)
                                 for mask in range(16)])


def templates(text):
    """Split a tileset file into its header and {id: block} templates."""
    head, _, body = text.partition("\nTemplates:\n")
    body = body.split("\nMultiBrushCollections:")[0]
    blocks = {}
    for block in re.split(r"(?m)^(?=\tTemplate@)", body):
        match = re.search(r"(?m)^\t\tId: (\d+)", block)
        if match:
            blocks[int(match.group(1))] = block.rstrip() + "\n"
    return head, blocks


def size_of(block):
    return re.search(r"(?m)^\t\tSize: (\S+)", block).group(1)


def snow_variant(tid, block):
    """A snow copy of a template, or None if the snow art has no matching file."""
    block = re.sub(r"(?m)^\tTemplate@\S+:", f"\tTemplate@{tid + SNOW_OFFSET}:", block)
    block = re.sub(r"(?m)^\t\tId: \d+", f"\t\tId: {tid + SNOW_OFFSET}", block)
    block = re.sub(r"(?m)^\t\tCategories: .*", "\t\tCategories: Snow", block)
    block = re.sub(r"(?m)^(\t\t\t\d+): Clear$", r"\1: Snow", block)
    return block.replace("\t\tSize:", "\t\tPalette: terrain-snow\n\t\tSize:")


def own_template(tid, image, terrain, palette=None):
    lines = [f"\tTemplate@{tid}:", f"\t\tId: {tid}", f"\t\tImages: {image}"]
    if palette:
        lines.append(f"\t\tPalette: {palette}")
    lines += ["\t\tSize: 1,1", "\t\tPickAny: True", "\t\tCategories: Terrain", "\t\tTiles:"]
    lines += [f"\t\t\t{i}: {terrain}" for i in range(VARIANTS)]
    return "\n".join(lines) + "\n"


def make_tileset():
    head, temperate = templates((ENGINE / "temperat.yaml").read_text())
    _, snow = templates((ENGINE / "snow.yaml").read_text())

    types = "".join(
        f"\tTerrainType@{name}:\n\t\tType: {name}\n\t\tTargetTypes: Ground\n"
        f"\t\tAcceptsSmudgeType: Crater, Scorch\n\t\tColor: {colour}\n"
        for name, colour in TERRAIN.items())
    head = head.replace("\nTerrain:\n", "\nTerrain:\n" + types, 1)
    head = re.sub(r"(?m)^(\tEditorTemplateOrder: .*)$", r"\1, Snow", head)

    blocks = dict(temperate)
    for tid, block in snow.items():
        if tid < SNOW_OFFSET and tid in temperate and size_of(temperate[tid]) == size_of(block):
            blocks[tid + SNOW_OFFSET] = snow_variant(tid, block)
    blocks[HIGHLAND] = own_template(HIGHLAND, "ezhigh.tem", "Highland")
    blocks[MARSH] = own_template(MARSH, "ezmarsh.tem", "Marsh")
    blocks[URBAN] = own_template(URBAN, "ezurban.tem", "Urban")
    blocks[FOREST] = own_template(FOREST, "ezforest.tem", "Forest")
    blocks[FOREST_SNOW] = own_template(FOREST_SNOW, "ezfsnow.tem", "Forest", "terrain-snow")
    blocks[HIGHLAND_SNOW] = own_template(HIGHLAND_SNOW, "ezhsnow.tem", "Highland", "terrain-snow")
    blocks[RIDGE] = own_template(RIDGE, "ezridge.tem", "Rock")
    # PickAny would randomise the junction orientations on load.
    for base, terrain in ((ROAD, "Road"), (RIVER, "River")):
        for frame in range(16):
            tid = base + frame
            blocks[tid] = (f"\tTemplate@{tid}:\n\t\tId: {tid}\n\t\tImages: ez{terrain.lower()}.tem\n"
                           f"\t\tFrames: {frame}\n\t\tSize: 1,1\n\t\tCategories: {terrain}\n"
                           f"\t\tTiles:\n\t\t\t0: {terrain}\n")

    TILESET.parent.mkdir(parents=True, exist_ok=True)
    TILESET.write_text("# Generated by tools/mapgen/tileset.py from the engine's temperat and snow tilesets.\n"
                       + head + "\nTemplates:\n" + "".join(blocks[k] for k in sorted(blocks)))
    return blocks


def terrain_table():
    """{(template id, index): terrain type name} of the generated tileset."""
    _, blocks = templates(TILESET.read_text())
    table = {}
    for tid, block in blocks.items():
        for index, name in re.findall(r"(?m)^\t\t\t(\d+): (\w+)", block.split("\t\tTiles:")[1]):
            table[tid, int(index)] = name
    return table


if __name__ == "__main__":
    make_tiles()
    print(len(make_tileset()), "templates")
