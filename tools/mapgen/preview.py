#!/usr/bin/env python3
"""Large labelled picture of a region's mask, and figures for each start: preview.py [REGION]. Run geo.py first.

Rivers are drawn for orientation only; build.py paints the real ones.
"""
import heapq
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont

import geo
from regions import REGIONS

ZOOM = 5
COLOURS = {"~": (52, 92, 145), ".": (118, 148, 82), "M": (122, 98, 80), "P": (214, 190, 110)}
LAKE, RIVER = (105, 170, 215), (70, 135, 205)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
STEPS = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1)] + [(x, y, math.sqrt(2)) for x in (1, -1) for y in (1, -1)]


def travel(grid, sea, start, by_sea):
    """Cheapest distance to every land cell: over land only, or land, one sea crossing, land."""
    height, width = len(grid), len(grid[0])
    best = {(*start, 0): 0}
    queue = [(0, *start, 0)]
    while queue:
        d, x, y, leg = heapq.heappop(queue)
        if d > best[x, y, leg]:
            continue
        for dx, dy, cost in STEPS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < width and 0 <= ny < height) or grid[ny][nx] == "M":
                continue
            wet = (nx, ny) in sea
            if grid[ny][nx] == "~" and not wet or wet and (leg == 2 or not by_sea):
                continue
            key = nx, ny, 1 if wet else 2 if leg == 1 else leg
            if d + cost < best.get(key, math.inf):
                best[key] = d + cost
                heapq.heappush(queue, (d + cost, *key))
    return best


def report(grid, starts):
    sea = set(max(geo.components(grid, "~"), key=len))
    land = {c for cells in geo.components(grid, ".") for c in cells}
    print("start   within20 within40 box31 coast  land rivals / sea rivals (path length in cells)")
    for name, (sx, sy) in starts.items():
        near = [sum((x - sx) ** 2 + (y - sy) ** 2 <= r * r for x, y in land) for r in (20, 40)]
        box = sum(abs(x - sx) <= 15 and abs(y - sy) <= 15 for x, y in land)
        coast = min(math.dist((sx, sy), c) for c in sea)
        ways = []
        for by_sea, leg in ((False, 0), (True, 2)):
            best = travel(grid, sea, (sx, sy), by_sea)
            ways.append(sorted((round(best[x, y, leg]), n) for n, (x, y) in starts.items()
                               if n != name and (x, y, leg) in best))
        print(f"{name:8}{near[0]:8}{near[1]:9}{box:6}{coast:6.0f}  "
              + " / ".join(" ".join(f"{n} {d}" for d, n in w[:3]) or "none" for w in ways), flush=True)


def picture(region, grid, starts, path):
    height, width = len(grid), len(grid[0])
    image = Image.new("RGB", (width, height))
    for y in range(height):
        for x in range(width):
            image.putpixel((x, y), COLOURS[grid[y][x]])
    for cells in sorted(geo.components(grid, "~"), key=len)[:-1]:
        for c in cells:
            image.putpixel(c, LAKE)
    image = image.resize((width * ZOOM, height * ZOOM), Image.NEAREST)
    draw = ImageDraw.Draw(image)
    frame = geo.make_frame(region)
    for line in geo.river_lines(region["rivers"]):
        draw.line([(x * ZOOM, y * ZOOM) for x, y in (frame.cell(*p[:2]) for p in line)], fill=RIVER, width=6)
    big, small = ImageFont.truetype(FONT, 38), ImageFont.truetype(FONT, 26)
    for text, (lon, lat) in region.get("labels", {}).items():
        x, y = frame.cell(lon, lat)
        half = small.getlength(max(text.split("\n"), key=len)) / 2 / ZOOM + 2
        x = max(half, min(width - half, x))
        draw.text((x * ZOOM, y * ZOOM), text, font=small, fill=(240, 240, 225), anchor="mm", align="center",
                  stroke_width=3, stroke_fill=(35, 40, 35))
    for name, (x, y) in starts.items():
        x, y = x * ZOOM, y * ZOOM
        r = 15 * ZOOM
        draw.rectangle((x - r, y - r, x + r, y + r), outline=(255, 235, 90), width=4)
        draw.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(225, 35, 35), outline="white", width=4)
        label = region["starts"][name][0]
        draw.text((x, y - 20), name.upper(), font=big, fill="white", anchor="mb", stroke_width=4, stroke_fill="black")
        draw.text((x, y + 20), label, font=small, fill="white", anchor="mt", stroke_width=3, stroke_fill="black")
    image.save(path, optimize=True)
    print(path)


def main():
    region = REGIONS[sys.argv[1] if len(sys.argv) > 1 else "europe"]
    out = geo.OUT / region["out"]
    grid = [list(line) for line in (out / "mask.txt").read_text().splitlines()]
    starts = json.loads((out / "geo.json").read_text())["starts"]
    picture(region, grid, starts, out / "preview.png")
    if "--picture" not in sys.argv:
        report(grid, starts)


if __name__ == "__main__":
    main()
