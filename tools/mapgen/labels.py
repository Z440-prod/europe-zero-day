#!/usr/bin/env python3
"""Each start's flag and country name on a map's lobby picture. build.py and tools/mapedition/build.py call annotate.

Usage: labels.py MAP...   draws them on a map.png that has none yet, without rebuilding the map.

The lobby squeezes the picture into 172 pixels, one map cell per pixel of the file: a bigger file would move the start
markers. So the lettering is drawn in blocks of as many cells as one lobby pixel covers.
"""
import re
import sys
from itertools import product
from math import hypot
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "art"))
import font  # noqa: E402
import national  # noqa: E402

LOBBY = 172  # pixels
MARKER = 10  # radius of a start's marker in the lobby, its soft rim aside
NAMES = {"england": "Britain"}


def label(country, unit, row=False):
    """Flag over name, or name beside flag in a row; outlined, in blocks of unit cells."""
    name = NAMES.get(country, country.title())
    width = font.width(name) + 2
    text = Image.new("RGBA", (width, 7))
    pen = ImageDraw.Draw(text)
    for dx, dy in product((-1, 0, 1), repeat=2):
        font.centred(pen, name, width // 2 + dx, 1 + dy, (0, 0, 0, 255))
    font.centred(pen, name, width // 2, 1, (255, 255, 255, 255))
    text = text.resize((width * unit, 7 * unit), Image.NEAREST)
    whole = 17 + width if row else max(17, width)
    left = 0 if row else (whole - 17) // 2 * unit
    picture = Image.new("RGBA", (whole * unit, (12 if row else 18) * unit))
    picture.paste((0, 0, 0, 255), (left, 0, left + 17 * unit, 12 * unit))
    picture.paste(national.flat(country, 15 * unit, 10 * unit), (left + unit, unit))
    picture.paste(text, (17 * unit, 3 * unit) if row else ((whole - width) // 2 * unit, 11 * unit))
    return picture


def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def annotate(image, starts, countries):
    """starts: cells; countries: their owners in the same order. Countries without a drawn flag get no label."""
    if not set(countries) <= set(national.FLAGS):
        return image
    image = image.convert("RGB")
    scale = max(image.size) / LOBBY
    unit = max(1, round(scale))
    radius = MARKER * scale
    markers = [(x - radius, y - radius, x + radius, y + radius) for x, y in starts]
    # {start: [(picture, corner)]}, the preferred places first.
    choices = []
    for (x, y), country in zip(starts, countries):
        found = []
        for picture in (label(country, unit), label(country, unit, True)):
            w, h = picture.size
            gap = radius + unit
            spots = [(x - w / 2, y + gap), (x - w / 2, y - gap - h), (x + gap, y - h / 2), (x - gap - w, y - h / 2)]
            spots += [(x + i * w * .4 - w / 2, y + (gap if j > 0 else -gap - h)) for i in (-1, 1) for j in (-1, 1)]
            found += [(picture, (round(min(max(a, 1), image.width - w - 1)), round(min(max(b, 1), image.height - h - 1))))
                      for a, b in spots]
        choices.append(found)

    def box(i, k):
        picture, (a, b) = choices[i][k]
        return a, b, a + picture.width, b + picture.height

    def gap_to(here, start):
        """From the label's edge to the middle of a marker."""
        return hypot(max(here[0] - start[0], 0, start[0] - here[2]), max(here[1] - start[1], 0, start[1] - here[3]))

    def cost(i, k, placed):
        here = box(i, k)
        # A label as near to a neighbour's marker as to its own would name the wrong start.
        doubt = max(0, 1.4 * gap_to(here, starts[i]) - min(gap_to(here, s) for j, s in enumerate(starts) if j != i))
        return doubt * unit * 40 + (sum(overlap(here, m) for m in markers) + sum(overlap(here, box(j, n)) for j, n in enumerate(placed) if j != i)) * 10 + k

    def settle(first):
        """Improve one label at a time until none moves."""
        placed = [first] * len(starts)
        for _ in range(20):
            before = list(placed)
            for i in range(len(starts)):
                placed[i] = min(range(len(choices[i])), key=lambda k: cost(i, k, placed))
            if placed == before:
                break
        return placed

    best = min(map(settle, range(len(choices[0]))), key=lambda placed: sum(cost(i, k, placed) for i, k in enumerate(placed)))
    for i, k in enumerate(best):
        picture, corner = choices[i][k]
        image.paste(picture, corner, picture)
    return image


def main(names):
    for name in names:
        folder = ROOT / "mods" / "ezd" / "maps" / name
        starts = [tuple(map(int, s)) for s in re.findall(r": mpspawn\n\t\tOwner: \w+\n\t\tLocation: (\d+),(\d+)",
                                                       (folder / "map.yaml").read_text())]
        homes = re.search(r"Homelands: (.+)", (folder / "rules.yaml").read_text())[1].split(", ")
        annotate(Image.open(folder / "map.png"), starts, homes).save(folder / "map.png")


if __name__ == "__main__":
    main(sys.argv[1:])
