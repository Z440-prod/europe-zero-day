"""The sheet of an animated building: idle loop, damaged loop, build-up and (for defences) turret facings.

Layout, in frames: [0, 8) idle, [8, 16) damaged idle, [16, 28) make, [28, 60) turret facings if any.
The sequences in mods/ezd/sequences state the same numbers; check_anim.py compares them with the sheets.
"""
import random

from PIL import Image, ImageDraw

IDLE = 8
MAKE = 12

# Flame shapes as (dx, dy, hot) pixels; the loop steps through them so the fires flicker.
FLAMES = (
    ((0, 0, 1), (1, 0, 1), (-1, 0, 0), (0, -1, 2), (1, -1, 1), (0, -2, 1), (0, -3, 0)),
    ((0, 0, 2), (1, 0, 1), (-1, 0, 1), (0, -1, 2), (-1, -1, 0), (-1, -2, 1), (0, -3, 0), (-1, -4, 0)),
    ((0, 0, 1), (1, 0, 0), (-1, 0, 1), (0, -1, 1), (1, -1, 2), (1, -2, 1), (1, -3, 0)),
    ((0, 0, 2), (1, 0, 2), (0, -1, 1), (1, -1, 1), (0, -2, 2), (0, -3, 1), (1, -4, 0), (-1, 0, 0)),
)


def damaged(frames, name, nearest):
    """The idle loop with soot, holes, flickering fires and rising smoke, all fixed in place."""
    rng = random.Random(name)
    size = frames[0].width
    spots = [(x, y) for y in range(size) for x in range(size) if all(f.getpixel((x, y)) > 4 for f in frames)]
    soot = Image.new("L", frames[0].size)
    draw = ImageDraw.Draw(soot)
    big = size > 40
    for _ in range(7 if big else 4):
        x, y = rng.choice(spots)
        for _ in range(9 if big else 4):
            dx, dy = x + rng.randint(-4, 3), y + rng.randint(-3, 2)
            draw.ellipse((dx, dy, dx + rng.randint(1, 3), dy + rng.randint(1, 2)), fill=rng.randrange(1, 4))
    fires = rng.sample(spots, 4 if big else 2)
    stains = [nearest(v) for v in ((24, 20, 18), (48, 40, 34), (76, 64, 52))]
    flame = [nearest(v) for v in ((210, 80, 20), (248, 170, 40), (250, 230, 130))]
    smoke = [nearest(v) for v in ((40, 38, 38), (70, 68, 66), (104, 100, 96))]

    result = []
    for p, frame in enumerate(frames):
        out = frame.copy()
        out.putdata([stains[k - 1] if k and i > 4 else i for i, k in zip(frame.getdata(), soot.getdata())])
        pen = ImageDraw.Draw(out)
        for k, (x, y) in enumerate(fires):
            for dx, dy, hot in FLAMES[(p + k * 3) % len(FLAMES)]:
                pen.point((x + dx, y + dy), fill=flame[hot])
        # Smoke: three puffs per column, one third of a column apart, so the eight frames loop.
        for k, (x, y) in enumerate(fires[:2 if big else 1]):
            for i in range(3):
                s = (i + p / len(frames)) / 3
                cx, cy = x + round(s * 6), y - 4 - round(s * (20 if big else 12))
                r = 1 + round(s * (3 if big else 2))
                for py in range(cy - r, cy + r + 1):
                    for px in range(cx - r, cx + r + 1):
                        inside = (px - cx) ** 2 + (py - cy) ** 2 <= r * r + 1
                        # Older puffs are dithered more thinly.
                        grain = ((px - cx) * 7 + (py - cy) * 13 + i * 5) % 11
                        thin = grain < (4 if s < 0.4 else 6 if s < 0.7 else 8)
                        if inside and not thin and 0 <= px < size and 0 <= py < size:
                            pen.point((px, py), fill=smoke[min(2, int(s * 3))])
        result.append(out)
    return result


def frames_of(name, spec, frame, nearest):
    """frame(stem) turns a render into a sprite frame."""
    idle = [frame(f"body-00-{p:02d}") for p in range(IDLE)]
    frames = idle + damaged(idle, name, nearest) + [frame(f"make-{k:02d}") for k in range(MAKE)]
    if "turret" in spec.get("layers", {}):
        frames += [frame(f"turret-{f:02d}-00") for f in range(32)]
    return frames
