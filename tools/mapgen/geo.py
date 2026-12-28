#!/usr/bin/env python3
"""Rasterise Natural Earth data (public domain) into a region's text mask.

Mask cells: '~' water, '.' land, 'M' mountain, 'P' mountain without a cliff edge (a pass).
Also writes geo.json with the projected cell of every place the map builder needs.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from regions import REGIONS

HERE = Path(__file__).parent
DATA = HERE / "data"
OUT = HERE / "out"

SS = 3  # supersampling


def laea(lon, lat, centre):
    p, l = math.radians(lat), math.radians(lon - centre[0])
    p0 = math.radians(centre[1])
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    x = k * math.cos(p) * math.sin(l)
    y = k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    return x, -y


class Frame:
    """Equal-area projection around the region's centre, scaled to hold its frame points."""

    def __init__(self, region):
        width, height = region["size"]
        margin = region["margin"]
        self.centre = region["centre"]
        self.lon_range, self.lat_range = region["clamp"]
        pts = [laea(*p, self.centre) for p in region["frame"]]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.scale = min((width - margin) / (max(xs) - min(xs)), (height - margin) / (max(ys) - min(ys)))
        self.ox = width / 2 - self.scale * (max(xs) + min(xs)) / 2
        self.oy = height / 2 - self.scale * (max(ys) + min(ys)) / 2
        self.width, self.height = width, height

    def cell(self, lon, lat):
        x, y = laea(lon, lat, self.centre)
        return x * self.scale + self.ox, y * self.scale + self.oy

    def lonlat(self, x, y):
        px = (x - self.ox) / self.scale
        py = -(y - self.oy) / self.scale
        rho = math.hypot(px, py)
        p0 = math.radians(self.centre[1])
        if rho == 0:
            return self.centre
        c = 2 * math.asin(min(1, rho / 2))
        lat = math.asin(math.cos(c) * math.sin(p0) + py * math.sin(c) * math.cos(p0) / rho)
        lon = math.atan2(px * math.sin(c), rho * math.cos(p0) * math.cos(c) - py * math.sin(p0) * math.sin(c))
        return self.centre[0] + math.degrees(lon), math.degrees(lat)

    def pixel(self, coords):
        # Far-away vertices only need to stay on the correct side of the frame.
        (west, east), (south, north) = self.lon_range, self.lat_range
        out = []
        for lon, lat in (c[:2] for c in coords):
            x, y = self.cell(max(west, min(east, lon)), max(south, min(north, lat)))
            out.append((x * SS, y * SS))
        return out


def interpolate(knots, v):
    """Piecewise-linear through (from, to) knots; the end segments run on past the ends."""
    i = 1
    while i < len(knots) - 1 and v > knots[i][0]:
        i += 1
    (a, fa), (b, fb) = knots[i - 1], knots[i]
    return fa + (v - a) * (fb - fa) / (b - a)


def inside(ring, x, y):
    odd = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            odd = not odd
    return odd


class BandFrame(Frame):
    """Every longitude band and latitude band has its own cells per degree, scaled together to fill the map.

    Island groups can be enlarged on top. Their outline runs through open sea, so no land is torn.
    """

    def __init__(self, region):
        self.width, self.height = region["size"]
        self.scale, self.ox, self.oy = 1, 0, 0
        self.lons = self.knots(region["lon_bands"], self.width)
        self.lats = [(-lat, y) for lat, y in self.knots(region["lat_bands"], self.height)]
        self.islands = []
        for ring, centre, (sx, sy), (dx, dy) in region["islands"].values():
            cx, cy = self.band_cell(*centre)
            self.islands.append((ring, [self.enlarge(self.band_cell(*p), cx, cy, sx, sy, dx, dy) for p in ring],
                                 (cx, cy, sx, sy, dx, dy)))

    @staticmethod
    def knots(bands, size):
        """bands: (edge, cells per degree up to the next edge), the last with None."""
        out, at = [(bands[0][0], 0)], 0
        for (a, rate), (b, _) in zip(bands, bands[1:]):
            at += abs(b - a) * rate
            out.append((b, at))
        return [(edge, v * size / at) for edge, v in out]

    @staticmethod
    def enlarge(p, cx, cy, sx, sy, dx, dy):
        return cx + (p[0] - cx) * sx + dx, cy + (p[1] - cy) * sy + dy

    def band_cell(self, lon, lat):
        return interpolate(self.lons, lon), interpolate(self.lats, -lat)

    def cell(self, lon, lat):
        p = self.band_cell(lon, lat)
        for ring, _, change in self.islands:
            if inside(ring, lon, lat):
                return self.enlarge(p, *change)
        return p

    def lonlat(self, x, y):
        for _, cells, (cx, cy, sx, sy, dx, dy) in self.islands:
            if inside(cells, x, y):
                x, y = cx + (x - dx - cx) / sx, cy + (y - dy - cy) / sy
                break
        return (interpolate([(b, a) for a, b in self.lons], x), -interpolate([(b, a) for a, b in self.lats], y))

    def pixel(self, coords):
        return [(x * SS, y * SS) for x, y in (self.cell(*c[:2]) for c in coords)]


def make_frame(region):
    return BandFrame(region) if "lon_bands" in region else Frame(region)


def features(name):
    return json.loads((DATA / f"{name}.geojson").read_text())["features"]


def polygons(geometry):
    if geometry["type"] == "Polygon":
        yield geometry["coordinates"]
    elif geometry["type"] == "MultiPolygon":
        yield from geometry["coordinates"]


def lines(geometry):
    if geometry["type"] == "LineString":
        yield geometry["coordinates"]
    elif geometry["type"] == "MultiLineString":
        yield from geometry["coordinates"]


def fill(frame, size, feats):
    """Union of polygon features, holes respected per polygon."""
    out = Image.new("L", size, 0)
    for f in feats:
        for poly in polygons(f["geometry"]):
            one = Image.new("L", size, 0)
            draw = ImageDraw.Draw(one)
            for i, ring in enumerate(poly):
                pts = frame.pixel(ring)
                if len(pts) > 2:
                    draw.polygon(pts, fill=255 if i == 0 else 0)
            out = ImageChops.lighter(out, one)
    return out


def stroke(frame, image, coords, width, value):
    draw = ImageDraw.Draw(image)
    pts = frame.pixel(coords)
    r = width * SS / 2
    draw.line(pts, fill=value, width=round(width * SS), joint="curve")
    for x, y in pts:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=value)


def components(grid, value):
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    for sy in range(h):
        for sx in range(w):
            if seen[sy][sx] or grid[sy][sx] != value:
                continue
            seen[sy][sx] = True
            cells = [(sx, sy)]
            for x, y in cells:  # grows while iterating
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and grid[ny][nx] == value:
                        seen[ny][nx] = True
                        cells.append((nx, ny))
            yield cells


def natural_land(region, frame, size):
    land = fill(frame, size, features("ne_10m_land") + features("ne_10m_minor_islands"))
    water = fill(frame, size, [f for f in features("ne_10m_lakes") + features("ne_10m_lakes_europe")
                               if (f["properties"].get("scalerank") or 9) <= region["lake_rank"]
                               or f["properties"].get("name") in region.get("lake_names", ())])
    return ImageChops.subtract(land, water)


def river_lines(names):
    # One dataset only: the supplementary European one repeats courses a cell apart.
    for f in features("ne_10m_rivers_lake_centerlines"):
        if f["properties"].get("name") in names and f["geometry"]:
            yield from lines(f["geometry"])


def build(region):
    width, height = region["size"]
    frame = make_frame(region)
    size = (width * SS, height * SS)
    land = natural_land(region, frame, size)

    # Rivers are not carved here: the coast tiler would break them into ponds. build.py paints them.
    before_rivers = land.copy()

    for line in region["straits"].values():
        stroke(frame, land, line, region.get("strait_width", 6), 0)
    for line, w in region["crossings"].values():
        stroke(frame, land, line, w, 255)

    # Dry land around every start.
    draw = ImageDraw.Draw(land)
    for _, lon, lat in region["starts"].values():
        x, y = frame.cell(lon, lat)
        r = region["start_land"]
        blob = Image.new("L", size, 0)
        ImageDraw.Draw(blob).ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=255)
        land = ImageChops.lighter(land, ImageChops.multiply(blob, before_rivers))

    small = land.resize((width, height), Image.BOX)
    grid = [["." if small.getpixel((x, y)) > 115 else "~" for x in range(width)] for y in range(height)]

    # Remove specks the coast tiler cannot draw.
    for cells in list(components(grid, ".")):
        if len(cells) < region["min_land"]:
            for x, y in cells:
                grid[y][x] = "~"
    for cells in list(components(grid, "~")):
        if len(cells) < region["min_water"]:
            for x, y in cells:
                grid[y][x] = "."

    ranges = fill(frame, size, [f for f in features("ne_10m_geography_regions_polys")
                                if f["properties"].get("NAME") in region["mountains"]])
    core = ranges.filter(ImageFilter.MinFilter(9)).resize((width, height), Image.BOX)
    passes = Image.new("L", size, 0)
    for line in region["passes"].values():
        stroke(frame, passes, line, region["pass_width"], 255)
    passes = passes.resize((width, height), Image.BOX)

    starts = {k: [round(v) for v in frame.cell(lon, lat)] for k, (_, lon, lat) in region["starts"].items()}
    for y in range(height):
        for x in range(width):
            if grid[y][x] != "." or core.getpixel((x, y)) < 128:
                continue
            if any((x - sx) ** 2 + (y - sy) ** 2 < region["start_clear"] ** 2 for sx, sy in starts.values()):
                continue
            grid[y][x] = "P" if passes.getpixel((x, y)) > 60 else "M"

    return frame, grid, starts


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "europe"
    region = REGIONS[name]
    out = OUT / region["out"]
    out.mkdir(parents=True, exist_ok=True)
    width, height = region["size"]
    frame, grid, starts = build(region)
    (out / "mask.txt").write_text("".join("".join(r) + "\n" for r in grid))
    (out / "geo.json").write_text(json.dumps({
        "region": name, "width": width, "height": height, "starts": starts,
        "scale": frame.scale, "ox": frame.ox, "oy": frame.oy,
    }))

    colours = {"~": (60, 90, 140), ".": (90, 120, 60), "M": (150, 130, 110), "P": (200, 180, 90)}
    preview = Image.new("RGB", (width, height))
    for y in range(height):
        for x in range(width):
            preview.putpixel((x, y), colours[grid[y][x]])
    draw = ImageDraw.Draw(preview)
    for name, (x, y) in starts.items():
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 40, 40))
        draw.text((x + 4, y - 4), name, fill=(255, 255, 255))
    preview.resize((width * 3, height * 3), Image.NEAREST).save(out / "mask.png")
    print(width, height, starts)


if __name__ == "__main__":
    main()
