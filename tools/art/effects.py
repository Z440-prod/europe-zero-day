#!/usr/bin/env python3
"""Small effect and overlay sheets drawn pixel by pixel, without Blender. Usage: effects.py

Writes mods/ezd/bits/ezfx_*.png. Run it again after aircraft.py re-renders the hypersonic warhead.
"""
import math
import random

from PIL import Image, ImageDraw

from build import BITS, nearest

WHITE, YELLOW, ORANGE = nearest((252, 252, 220)), nearest((250, 220, 70)), nearest((240, 130, 30))
RED, DEEP = nearest((220, 40, 28)), nearest((130, 20, 16))
CYAN, BLUE = nearest((150, 230, 250)), nearest((60, 130, 230))
GREEN, DARKGREEN = nearest((90, 230, 80)), nearest((30, 130, 40))
LIGHT, GREY, SOOT = nearest((200, 196, 188)), nearest((140, 136, 130)), nearest((80, 76, 72))
BLACK = nearest((20, 18, 18))
SHADOW = 4


def sheet(name, width, height, frames):
    """Frames side by side, up to 8 in a row, as the game reads them."""
    from PIL.PngImagePlugin import PngInfo

    columns = min(8, len(frames))
    image = Image.new("P", (width * columns, height * ((len(frames) + columns - 1) // columns)), 0)
    image.putpalette([v for i in range(256) for v in (i, i, i)])
    for i, frame in enumerate(frames):
        image.paste(frame, (i % columns * width, i // columns * height))
    info = PngInfo()
    info.add_text("FrameSize", f"{width},{height}")
    info.add_text("FrameAmount", str(len(frames)))
    image.save(BITS / f"ezfx_{name}.png", pnginfo=info, transparency=0)


def blank(width, height=None):
    image = Image.new("P", (width, height or width), 0)
    return image, ImageDraw.Draw(image)


def flag():
    """A waving flag in the owner's colour on a short pole; the foot of the pole is the frame centre."""
    frames = []
    for p in range(8):
        image, pen = blank(32, 48)
        foot, top = 24, 3
        pen.line((15, foot, 21, foot - 2), fill=SHADOW)
        for x in range(17):
            wave = math.sin(x / 3.0 - p * math.tau / 8)
            y = top + 1 + round(wave * min(x, 5) / 3.2)
            slope = math.cos(x / 3.0 - p * math.tau / 8)
            colour = 82 + max(0, min(9, round(3 + slope * 3.5)))
            pen.line((15 + x // 1, y, 15 + x, y + 9), fill=colour)
            image.putpixel((15 + x, y - 1), BLACK)
            image.putpixel((15 + x, y + 10), BLACK)
        pen.line((14, top, 14, foot), fill=LIGHT)
        pen.line((13, top, 13, foot), fill=SOOT)
        pen.rectangle((13, top - 2, 14, top - 1), fill=YELLOW)
        frames.append(image)
    sheet("flag", 32, 48, frames)


def star(pen, cx, cy, reach, core, colours):
    for k in range(8):
        a = math.tau * k / 8
        length = reach if k % 2 == 0 else reach * .55
        pen.line((cx, cy, cx + math.cos(a) * length, cy + math.sin(a) * length), fill=colours[k % 2])
    pen.ellipse((cx - core, cy - core, cx + core, cy + core), fill=colours[2])


def laser():
    frames = []
    for reach, core in ((6, 2), (8, 3), (5, 2), (3, 1)):
        image, pen = blank(24)
        star(pen, 12, 12, reach, core, (RED, ORANGE, WHITE))
        frames.append(image)
    sheet("laserglow", 24, 24, frames)

    rng = random.Random("hit")
    sparks = [(rng.random() * math.tau, rng.uniform(.5, 1)) for _ in range(16)]
    frames = []
    for p in range(6):
        image, pen = blank(32)
        if p < 3:
            star(pen, 16, 16, 7 - p, 3 - p, (ORANGE, YELLOW, WHITE))
        for k, (a, speed) in enumerate(sparks):
            if p > 3 and k % 2:
                continue
            r = 2 + (p + 1) * 2.3 * speed
            x, y = 16 + math.cos(a) * r, 16 + math.sin(a) * r + p * p * .18
            pen.line((x, y, x - math.cos(a) * 2, y - math.sin(a) * 2),
                     fill=(YELLOW, ORANGE, RED)[min(2, p // 2)])
        if p >= 2:
            for dx in (-3, 0, 2):
                pen.point((16 + dx, 14 - p - abs(dx) // 2), fill=GREY)
        frames.append(image)
    sheet("laserhit", 32, 32, frames)


def launch():
    """Missile ignition: flash at the canister mouth, smoke thrown out behind. Eight facings, six frames."""
    frames = []
    for facing in range(8):
        a = math.tau * facing / 8
        fx, fy = -math.sin(a), -math.cos(a) * .8
        rng = random.Random(facing)
        jitter = [(rng.uniform(-3, 3), rng.uniform(-3, 3)) for _ in range(6)]
        for p in range(6):
            image, pen = blank(64)
            for i, (jx, jy) in enumerate(jitter):
                back = (6 + i * 3.2) * min(1.0, (p + 1) / 3)
                r = (1.5 + i * .55) * (.6 + p * .18) * (1 if p < 4 else (6.5 - p) / 2.5)
                x, y = 32 - fx * back + jx * p / 5, 32 - fy * back + jy * p / 5 - p * .8
                colour = ORANGE if p < 2 and i < 2 else (SOOT, GREY, LIGHT)[(i + p // 2) % 3]
                pen.ellipse((x - r, y - r, x + r, y + r), fill=colour)
            if p < 3:
                star(pen, 32 + fx * 4, 32 + fy * 4, 9 - p * 2, 4 - p, (ORANGE, YELLOW, WHITE))
            frames.append(image)
    sheet("launch", 64, 64, frames)


def padlock():
    """Ransomware: a red padlock that blinks, with a jumping shackle."""
    frames = []
    for p in range(8):
        image, pen = blank(24)
        lit = p % 4 < 2
        jump = 1 if p % 4 == 1 else 0
        pen.arc((7, 3 - jump, 16, 14 - jump), 180, 360, fill=LIGHT, width=2)
        pen.line((7, 8 - jump, 7, 11), fill=LIGHT, width=2)
        pen.line((15, 8 - jump, 15, 11), fill=LIGHT, width=2)
        pen.rectangle((5, 11, 18, 20), fill=RED if lit else DEEP, outline=BLACK)
        pen.rectangle((11, 14, 12, 17), fill=YELLOW if lit else BLACK)
        frames.append(image)
    sheet("ransom", 24, 24, frames)


def worm():
    """Worm: green segments crawling over the building."""
    frames = []
    for p in range(8):
        image, pen = blank(48)
        for k, (ox, oy, turn) in enumerate(((10, 14, 1), (30, 30, -1), (16, 36, 1))):
            for i in range(12):
                t = i / 11
                x = ox + t * 16
                y = oy + math.sin(t * math.tau * 1.5 - p * math.tau / 8 + k) * 3 * turn
                size = 2 if i == 11 else 1
                pen.rectangle((x, y + 1, x + size, y + size + 1), fill=BLACK)
                pen.rectangle((x, y, x + size, y + size), fill=YELLOW if i == 11 else GREEN if i % 3 else DARKGREEN)
        frames.append(image)
    sheet("worm", 48, 48, frames)


def blackout():
    """Grid attack: short arcs that jump about."""
    frames = []
    for p in range(8):
        rng = random.Random(f"arc{p}")
        image, pen = blank(48)
        for _ in range(3 if p % 4 != 3 else 1):
            x, y = rng.randint(10, 36), rng.randint(10, 34)
            points = [(x, y)]
            for _ in range(4):
                x, y = x + rng.randint(-5, 5), y + rng.randint(-2, 5)
                points.append((x, y))
            pen.line(points, fill=BLUE, width=2)
            pen.line(points, fill=CYAN)
            pen.point(points[-1], fill=WHITE)
        frames.append(image)
    sheet("blackout", 48, 48, frames)


def ddos():
    """Flooded with traffic: red packets stream in from all sides and a warning triangle blinks."""
    frames = []
    for p in range(8):
        image, pen = blank(48)
        for k in range(10):
            a = math.tau * k / 10 + .3
            for n in range(2):
                r = 22 - ((p + k * 3 + n * 4) % 8) * 1.7
                x, y = 24 + math.cos(a) * r, 24 + math.sin(a) * r * .75
                pen.line((x, y, x + math.cos(a) * 3, y + math.sin(a) * 2.2), fill=DEEP)
                pen.rectangle((x - 1, y - 1, x, y), fill=YELLOW if (k + n) % 5 == 0 else RED)
        if p % 4 < 3:
            pen.polygon(((24, 15), (32, 29), (16, 29)), fill=RED if p % 4 else ORANGE, outline=BLACK)
            pen.line((24, 19, 24, 24), fill=WHITE, width=2)
            pen.rectangle((23, 26, 24, 27), fill=WHITE)
        frames.append(image)
    sheet("ddos", 48, 48, frames)


def hypersonic():
    """The warhead with a flickering plume: below while it climbs, above while it dives."""
    for direction, sign in (("up", 1), ("down", -1)):
        source = Image.open(BITS / f"ezhv_hyper{direction}.png")
        width, height = map(int, source.info["FrameSize"].split(","))
        body = source.crop((0, 0, width, height))
        size = 64
        at = ((size - width) // 2, (size - height) // 2)
        box = body.getbbox()
        tail = at[1] + (box[3] - 3 if sign > 0 else box[1] + 2)
        x = at[0] + (box[0] + box[2]) // 2
        frames = []
        for p, (length, wide) in enumerate(((17, 4), (14, 3), (19, 3), (15, 4))):
            image, pen = blank(size)
            for colour, l, w in ((DEEP, 1.0, 1.0), (ORANGE, .85, .75), (YELLOW, .6, .55), (WHITE, .33, .35)):
                pen.polygon(((x - wide * w, tail), (x + wide * w, tail), (x, tail + sign * length * l)), fill=colour)
            for k in range(5):
                pen.point((x + (k * 5 + p * 3) % 7 - 3, tail + sign * (length + (k * 4 + p * 5) % 11)),
                          fill=(ORANGE, GREY)[k % 2])
            image.paste(body, at, body.point([0] + [255] * 255).convert("1"))
            frames.append(image)
        sheet(f"hyper{direction}", size, size, frames)


def bombfall():
    """The hydrogen bomb's target and the bomb coming down on it: 40 frames, the marker's whole life.
    The centre of the canvas is the target."""
    width, height, frames = 96, 400, []
    cx, cy = width // 2, height // 2
    for i in range(40):
        image, pen = blank(width, height)
        # A radiation warning on the ground, flashing faster as the bomb arrives.
        lit = i % (4 if i < 28 else 2) < (2 if i < 28 else 1)
        ring, spoke = (YELLOW, RED) if lit else (ORANGE, DEEP)
        pen.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=BLACK, width=5)
        pen.ellipse((cx - 21, cy - 21, cx + 21, cy + 21), outline=ring, width=3)
        for k in range(3):
            pen.pieslice((cx - 15, cy - 15, cx + 15, cy + 15), 120 * k - 120, 120 * k - 60, fill=spoke, outline=BLACK)
        pen.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=spoke, outline=BLACK)
        # The bomb shows for the last two thirds, nose first.
        if i >= 12:
            nose = cy - round(190 * (1 - (i - 12) / 27) ** 1.3)
            for colour, length, wide in ((DEEP, 34, 6), (ORANGE, 27, 4), (YELLOW, 19, 3), (WHITE, 10, 2)):
                flicker = (i * 5) % 7
                pen.polygon(((cx - wide, nose - 40), (cx + wide, nose - 40), (cx, nose - 40 - length - flicker)), fill=colour)
            pen.polygon(((cx - 6, nose - 34), (cx - 13, nose - 46), (cx - 13, nose - 30), (cx - 6, nose - 24)), fill=GREY,
                        outline=BLACK)
            pen.polygon(((cx + 6, nose - 34), (cx + 13, nose - 46), (cx + 13, nose - 30), (cx + 6, nose - 24)), fill=SOOT,
                        outline=BLACK)
            pen.ellipse((cx - 9, nose - 40, cx + 9, nose - 4), fill=SOOT, outline=BLACK)
            pen.polygon(((cx - 8, nose - 15), (cx + 8, nose - 15), (cx, nose)), fill=RED, outline=BLACK)
            pen.rectangle((cx - 9, nose - 26, cx + 9, nose - 22), fill=YELLOW)
            pen.line((cx - 5, nose - 35, cx - 5, nose - 17), fill=GREY, width=2)
        frames.append(image)
    sheet("hbombfall", width, height, frames)


def bombcloud():
    """Fireball, shock ring and a mushroom cloud that climbs and fades to smoke. The centre is ground zero."""
    width, height, count, frames = 256, 320, 30, []
    cx, ground = width // 2, height // 2
    rng = random.Random("ezd-hbomb")
    lumps = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.6, 1.4)) for _ in range(46)]
    heat = (WHITE, YELLOW, ORANGE, RED, DEEP, SOOT, GREY, GREY)

    def puff(pen, x, y, r, age):
        level = max(0, min(len(heat) - 1, int(age)))
        pen.ellipse((x - r, y - r * .8, x + r, y + r * .8), fill=heat[level])
        # Lit from above.
        pen.ellipse((x - r * .7, y - r * .7, x + r * .35, y + r * .15), fill=heat[max(0, level - 1)])

    for i in range(count):
        image, pen = blank(width, height)
        t = i / (count - 1)
        grow = 1 - (1 - t) ** 2.4
        # Shock ring running out along the ground.
        if i < 14:
            r = 20 + 108 * (i / 13) ** .7
            pen.ellipse((cx - r, ground - r * .55, cx + r, ground + r * .55), outline=(WHITE, YELLOW, LIGHT)[min(2, i // 4)],
                        width=max(1, 6 - i // 3))
        # Dust rolling at the foot.
        for dx, dy, s in lumps[:18]:
            if t > .08:
                puff(pen, cx + dx * (20 + 62 * grow), ground + dy * (6 + 16 * grow), (5 + 9 * grow) * s * (1 - .5 * t),
                     3 + t * 5 + abs(dy))
        # Stem.
        top = ground - 118 * grow
        for k, (dx, dy, s) in enumerate(lumps[18:30]):
            u = (k + .5) / 12
            y = ground - (ground - top) * u
            puff(pen, cx + dx * (5 + 7 * (1 - u)), y + dy * 4, (8 + 9 * (1 - u) * grow) * s * (1 - .45 * t ** 2),
                 t * 7 - 1.5 + abs(dx) * 1.5)
        # Cap: a ball of fire that widens, rises and darkens from the outside in.
        wide, tall = 22 + 72 * grow, 20 + 34 * grow
        for dx, dy, s in sorted(lumps, key=lambda lump: -abs(lump[0])):
            r = (9 + 17 * grow) * s * (1 - .35 * t ** 2)
            puff(pen, cx + dx * (wide - r * .5), top + dy * (tall - r * .5) * (1 - .4 * abs(dx)), r,
                 t * 8 - 2 + abs(dx) * 2.2 - dy)
        if i < 3:
            r = 26 + 38 * i
            for colour, k in ((ORANGE, 1.0), (YELLOW, .86), (WHITE, .66)):
                pen.ellipse((cx - r * k, ground - r * k, cx + r * k, ground + r * k), fill=colour)
        # Break up as it goes, so the ground shows through at the end.
        if t > .7:
            hole = random.Random(i)
            for _ in range(int((t - .7) * 30000)):
                pen.point((hole.randrange(width), hole.randrange(height)), fill=0)
        frames.append(image)
    sheet("hbombcloud", width, height, frames)


if __name__ == "__main__":
    flag()
    laser()
    launch()
    padlock()
    worm()
    blackout()
    ddos()
    hypersonic()
    bombfall()
    bombcloud()
    print("effect sheets written")
