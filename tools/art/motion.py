#!/usr/bin/env python3
"""Small shared animations drawn in code: rotors, engine glow, wakes, dust, wrecks and the jammer's dish.

Usage: motion.py. Index 4 is the game's translucent shadow, used here for motion blur and smoke.
"""
import math
import random

from PIL import Image

from build import BITS, nearest, save_sheet
from pixel import SHADOW, Scene, ramp

# The camera looks down at 58 degrees, so a level disc is squashed by this much.
SQUASH = math.sin(math.radians(58))


def canvas(size):
    image = Image.new("P", (size, size), 0)
    return image, image.load()


def rotor(radius, blades, angle, blur):
    """A turning main rotor: the blades over a faint disc."""
    size = radius * 2 + 4
    image, pixels = canvas(size)
    centre = size / 2
    dark, light = nearest((52, 54, 58)), nearest((150, 156, 164))

    def put(x, y, colour):
        px, py = int(centre + x), int(centre - y * SQUASH)
        if 0 <= px < size and 0 <= py < size:
            pixels[px, py] = colour

    for k in range(blades):
        a = angle + k * 360 / blades
        for r in range(3, radius + 1):
            # A thin trail of blur behind each blade.
            for back in range(2, blur):
                if (r + back) % 3 == 0:
                    t = math.radians(a - back * 4)
                    put(r * math.cos(t), r * math.sin(t), SHADOW)
            t = math.radians(a)
            put(r * math.cos(t), r * math.sin(t), light if r >= radius - 2 else dark)
            if 4 < r < radius - 2:
                put(r * math.cos(t) - math.sin(t), r * math.sin(t) + math.cos(t), dark)
    return image


def glow(i):
    """Jet exhaust: a flickering hot spot."""
    image, pixels = canvas(12)
    hot, warm, edge = nearest((255, 244, 200)), nearest((255, 168, 40)), nearest((200, 80, 30))
    size = (2.6, 3.4, 2.9, 3.8)[i]
    for y in range(12):
        for x in range(12):
            d = math.hypot(x - 5.5, y - 5.5)
            if d <= size * 0.45:
                pixels[x, y] = hot
            elif d <= size * 0.72:
                pixels[x, y] = warm
            elif d <= size and (x + y + i) % 2:
                pixels[x, y] = edge
    return image


def wake(i, frames=9):
    """Foam left behind a hull: a ring that widens and breaks up."""
    image, pixels = canvas(24)
    rng = random.Random(3)
    white, pale = nearest((226, 236, 240)), nearest((150, 190, 210))
    t = i / (frames - 1)
    radius = 3 + 8 * t
    for k in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = radius * (rng.uniform(0.75, 1.0) if k % 4 else rng.uniform(0, 0.7) * (1 - t))
        keep = rng.random()
        if keep > 1 - t * 0.95:
            continue
        x, y = int(12 + r * math.cos(a)), int(12 + r * math.sin(a) * SQUASH)
        pixels[x, y] = white if keep < 0.45 * (1 - t) else pale
    return image


def dust(i, frames=8):
    """A puff kicked up by wheels and tracks."""
    image, pixels = canvas(20)
    tones = [nearest(c) for c in ((182, 160, 120), (150, 130, 98), (116, 102, 78))]
    rng = random.Random(8)
    t = i / (frames - 1)
    for blob in range(5):
        cx, cy = 10 + rng.uniform(-4, 4) * (0.5 + t), 11 + rng.uniform(-3, 2) - 3 * t
        r = 1.6 + 2.4 * t * rng.uniform(0.6, 1.0)
        for y in range(20):
            for x in range(20):
                if math.hypot(x - cx, y - cy) <= r and rng.random() < 0.85 * (1 - t) ** 0.8:
                    pixels[x, y] = tones[min(2, (blob + (y > cy) + (x > cx)) % 3)]
    return image


def wreck(i, frames=24):
    """What is left of a vehicle: a charred hull that burns, smokes and finally sinks into the ground."""
    size = 48
    scene = Scene(facing=25, elevation=58)
    char, iron, rust = ramp((70, 60, 50)), ramp((104, 98, 94)), ramp((140, 84, 46))
    scene.capsule(char, (-3, -7, 1.5), (-3, 7, 1.5), 3.2, shadow=False)
    scene.capsule(char, (3, -7, 1.5), (3, 7, 1.5), 3.2, shadow=False)
    scene.capsule(rust, (0, -6, 3), (0, 5, 3), 3.4, 2.8, shadow=False)
    scene.ball(char, (1.5, -0.5, 5), 3.4)
    scene.capsule(iron, (2, 0, 6), (9, 7, 4), 0.9)
    scene.capsule(iron, (-7, -3, 0.5), (-10, -8, 0.5), 1.2)
    scene.capsule(rust, (8, -5, 0.5), (10, -3, 0.5), 1.4)
    scene.ball(iron, (-9, 6, 0.5), 1.3)
    scene.ball(char, (6, 10, 0.5), 1.0)
    out = scene.render(size, (24, 28))
    image, pixels = canvas(size)
    image.putdata(out)

    rng = random.Random(100 + i)
    life = i / (frames - 1)
    flames = [nearest(c) for c in ((180, 52, 16), (236, 118, 24), (255, 190, 50), (255, 236, 140))]
    strength = max(0.0, 1 - life * 1.25)
    for spot, (fx, fy, height) in enumerate(((22, 25, 11), (28, 28, 7), (19, 31, 5))):
        high = height * strength * rng.uniform(0.6, 1.1)
        for h in range(int(high)):
            width = max(0, round((1 - h / high) * 3))
            lean = int(math.sin(h * 0.8 + i * 1.7 + spot) * 1.2)
            for dx in range(-width, width + 1):
                level = 3 if h < high * 0.3 and not dx else 2 if abs(dx) < width * 0.5 else 1 if h < high * 0.7 else 0
                pixels[fx + dx + lean, fy - h] = flames[level]
    # Smoke rises in translucent puffs, thinning as the fire dies.
    for puff in range(4):
        rise = (i * 2 + puff * 6) % 24
        cx, cy, r = 24 + rise * 0.45 + math.sin(puff * 2.1 + i * 0.5), 20 - rise * 0.75, 2 + rise * 0.16
        for y in range(size):
            for x in range(size):
                if math.hypot(x - cx, y - cy) <= r and pixels[x, y] <= SHADOW and (life < 0.8 or (x + y) % 2):
                    pixels[x, y] = SHADOW
    if life > 0.82:
        keep = 1 - (life - 0.82) / 0.2
        fade = random.Random(5)
        for y in range(size):
            for x in range(size):
                if fade.random() > keep:
                    pixels[x, y] = 0
    return image


def dish(i, frames=6):
    """The jammer's turning antenna array."""
    scene = Scene(facing=i * 180 / frames, elevation=40)
    pale, steel = ramp((208, 208, 200)), ramp((110, 116, 126))
    scene.capsule(steel, (0, 0, 0), (0, 0, 4), 0.8, shadow=False)
    scene.capsule(steel, (-5.5, 0, 4), (5.5, 0, 4), 0.6, shadow=False)
    for x in (-5, 0, 5):
        scene.capsule(pale, (x, 0, 2.6), (x, 0, 6.6), 1.2, shadow=False)
    image, _ = canvas(20)
    image.putdata(scene.render(20, (10, 14), shadows=False))
    return image


def sheet(name, size, frames):
    assert all(f.getbbox() for f in frames[:-1]), name
    save_sheet(BITS / f"ez{name}.png", size, frames)
    print(f"built ez{name}: {len(frames)} frames of {size}")


def main():
    # Four fast frames, then eight slow ones for a helicopter on the ground.
    for name, radius, blades in (("rotor", 24, 4), ("rotor5", 26, 5), ("rotor3", 18, 3), ("rotorl", 23, 3)):
        step = 360 / blades
        fast = [rotor(radius, blades, 20 + k * step / 4, 9) for k in range(4)]
        slow = [rotor(radius, blades, 20 + k * step / 8, 2) for k in range(8)]
        sheet(name, radius * 2 + 4, fast + slow)
    sheet("glow", 12, [glow(i) for i in range(4)])
    sheet("wake", 24, [wake(i) for i in range(9)])
    sheet("dust", 20, [dust(i) for i in range(8)])
    sheet("wreck", 48, [wreck(i) for i in range(24)])
    sheet("dish", 20, [dish(i) for i in range(6)])


if __name__ == "__main__":
    main()
