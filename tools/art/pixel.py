"""A tiny pixel-art rasteriser for sprites too small for Blender renders: soldiers and effects.

Shapes are capsules in a local frame measured in sprite pixels (x right, y forward, z up), depth tested
per sample, shaded with a short colour ramp and outlined. Output is game palette indices.
"""
import math

from build import nearest

SAMPLES = 3
LIGHT = (-0.55, 0.62, 0.56)  # screen space: from the upper left, towards the viewer
OUTLINE = (22, 20, 18)
SHADOW = 4


def ramp(rgb):
    """Four palette shades of one colour, darkest first."""
    return [nearest(tuple(max(0, min(255, int(v * f))) for v in rgb)) for f in (0.58, 0.82, 1.06, 1.34)]


# The player's colours are indices 80 (lightest) to 95.
TEAM = [90, 87, 84, 81]
# The same, darker, for cloth: shoulders, packs and helmet marks in TEAM still stand out from it.
TEAM_CLOTH = [92, 88, 85, 82]


class Scene:
    def __init__(self, facing=0, elevation=40, scale=1.0, offset=(0, 0)):
        a = math.radians(facing)
        self.cos, self.sin = math.cos(a), math.sin(a)
        e = math.radians(elevation)
        self.se, self.ce = math.sin(e), math.cos(e)
        self.scale, self.offset = scale, offset
        self.shapes = []

    def world(self, p):
        x, y, z = (v * self.scale for v in p)
        ox, oy = self.offset
        return x * self.cos - y * self.sin + ox, x * self.sin + y * self.cos + oy, z

    def project(self, p):
        x, y, z = p
        return x, -(y * self.se + z * self.ce), z * self.se - y * self.ce

    def capsule(self, colour, a, b, r, r2=None, flat=False, shadow=True):
        r2 = r if r2 is None else r2
        self.shapes.append((self.world(a), self.world(b), r * self.scale, r2 * self.scale, colour, flat, shadow))

    def ball(self, colour, p, r, **kw):
        self.capsule(colour, p, p, r, **kw)

    def render(self, size, ground, outline=True, shadows=True):
        """size x size list of palette indices; ground is the pixel of the local origin."""
        gx, gy = ground
        n = size * SAMPLES
        depth = [-1e9] * (n * n)
        sample = [0] * (n * n)
        cast = bytearray(n * n)

        def cover(a, b, r0, r1, visit):
            ax, ay = (a[0] + gx) * SAMPLES, (a[1] + gy) * SAMPLES
            bx, by = (b[0] + gx) * SAMPLES, (b[1] + gy) * SAMPLES
            r0, r1 = r0 * SAMPLES, r1 * SAMPLES
            big = max(r0, r1)
            dx, dy = bx - ax, by - ay
            length = dx * dx + dy * dy
            for py in range(max(0, int(min(ay, by) - big)), min(n, int(max(ay, by) + big) + 2)):
                for px in range(max(0, int(min(ax, bx) - big)), min(n, int(max(ax, bx) + big) + 2)):
                    cx, cy = px + 0.5, py + 0.5
                    t = 0.0 if not length else max(0.0, min(1.0, ((cx - ax) * dx + (cy - ay) * dy) / length))
                    r = r0 + (r1 - r0) * t
                    ex, ey = cx - ax - dx * t, cy - ay - dy * t
                    d = ex * ex + ey * ey
                    if d <= r * r:
                        visit(py * n + px, t, ex / r, ey / r, r / SAMPLES)

        for a, b, r0, r1, colour, flat, shadow in self.shapes:
            pa, pb = self.project(a), self.project(b)

            def paint(i, t, ex, ey, r, pa=pa, pb=pb, colour=colour, flat=flat):
                nz = math.sqrt(max(0.0, 1 - ex * ex - ey * ey))
                z = pa[2] + (pb[2] - pa[2]) * t + nz * r
                if z > depth[i]:
                    depth[i] = z
                    if isinstance(colour, int):
                        sample[i] = colour
                    elif flat:
                        sample[i] = colour[2]
                    else:
                        lit = ex * LIGHT[0] - ey * LIGHT[1] + nz * LIGHT[2]
                        sample[i] = colour[0 if lit < 0.05 else 1 if lit < 0.45 else 2 if lit < 0.86 else 3]

            cover(pa, pb, r0, r1, paint)
            if shadow and shadows:
                # The sun stands to the west: cast eastwards onto the ground.
                flat_a, flat_b = ((x + z * 0.55, y + z * 0.18, 0) for x, y, z in (a, b))
                cover(self.project(flat_a), self.project(flat_b), r0, r1,
                      lambda i, *_: cast.__setitem__(i, 1))

        out = [0] * (size * size)
        need = SAMPLES * SAMPLES * 0.42
        for y in range(size):
            for x in range(size):
                hits, shaded = [], 0
                for sy in range(SAMPLES):
                    row = (y * SAMPLES + sy) * n + x * SAMPLES
                    for sx in range(SAMPLES):
                        if sample[row + sx]:
                            hits.append((depth[row + sx], sample[row + sx]))
                        shaded += cast[row + sx]
                if len(hits) >= need:
                    counts = {}
                    for d, c in hits:
                        counts[c] = counts.get(c, 0) + 1
                    out[y * size + x] = max(counts, key=lambda c: (counts[c], c))
                elif shaded >= need:
                    out[y * size + x] = SHADOW
        if outline:
            ink = nearest(OUTLINE)
            body = [v > SHADOW for v in out]
            for y in range(size):
                for x in range(size):
                    i = y * size + x
                    if not body[i] and ((x and body[i - 1]) or (x < size - 1 and body[i + 1])
                                        or (y and body[i - size]) or (y < size - 1 and body[i + size])):
                        out[i] = ink
        return out
