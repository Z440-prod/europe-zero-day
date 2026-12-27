"""Painted-looking scenery behind the cameos: skies, tree lines, ruins, sea, server rooms."""
import random
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Vector, noise

from kit import Builder, material

SKIES = {
    # horizon colour, zenith colour, cloud colour, cloud cover, ambient strength
    "field": ((196, 204, 206), (70, 112, 172), (236, 232, 222), .5, .75),
    "forest": ((150, 160, 148), (90, 112, 134), (200, 200, 188), .55, .7),
    "city": ((206, 184, 160), (86, 112, 158), (232, 214, 196), .48, .75),
    "dusk": ((232, 134, 66), (60, 48, 92), (250, 182, 112), .5, .55),
    "air": ((176, 204, 232), (30, 72, 146), (244, 244, 240), .47, .85),
    "air-dusk": ((240, 168, 98), (48, 66, 130), (252, 206, 156), .48, .75),
    "sea": ((198, 206, 204), (66, 104, 160), (232, 230, 220), .5, .8),
    "space": ((10, 16, 40), (2, 4, 14), (52, 70, 130), .56, .35),
    "night-blue": ((30, 58, 104), (6, 10, 30), (60, 96, 150), .52, .35),
    "night-teal": ((24, 76, 78), (4, 14, 22), (50, 120, 116), .52, .35),
    "night-red": ((96, 28, 24), (18, 6, 12), (150, 52, 34), .52, .3),
    "night-amber": ((108, 68, 28), (22, 12, 10), (164, 112, 48), .52, .35),
}


def linear(c):
    return [(v / 255) ** 2.2 for v in c]


def sky(kind):
    horizon, zenith, cloud, cover, strength = SKIES[kind]
    world = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    coords = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    height = nodes.new("ShaderNodeMapRange")
    height.inputs["From Min"].default_value, height.inputs["From Max"].default_value = -.08, .3
    gradient = nodes.new("ShaderNodeMix")
    gradient.data_type = "RGBA"
    gradient.inputs["A"].default_value = (*linear(horizon), 1)
    gradient.inputs["B"].default_value = (*linear(zenith), 1)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1, 1, 2.6)
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 5.5
    clouds.inputs["Detail"].default_value = 11.0
    clouds.inputs["Roughness"].default_value = 0.68
    edge = nodes.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = cover, cover + .2
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (*linear(cloud), 1)
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = 1.0
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(coords.outputs["Generated"], split.inputs["Vector"])
    links.new(split.outputs["Z"], height.inputs["Value"])
    links.new(height.outputs["Result"], gradient.inputs["Factor"])
    links.new(coords.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], clouds.inputs["Vector"])
    links.new(clouds.outputs["Fac"], edge.inputs["Value"])
    links.new(edge.outputs["Result"], mix.inputs["Factor"])
    links.new(gradient.outputs["Result"], mix.inputs["A"])
    links.new(mix.outputs["Result"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])


def terrain(b, mat, centre, size, floor, bumps, seed):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=110, y_segments=110, size=size / 2)
    for v in bm.verts:
        v.co.z = bumps * noise.noise(Vector((v.co.x * 2.2 + seed, v.co.y * 2.2, 0))) - bumps * .55
    b._add(bm, mat, "set", (centre[0], centre[1], floor))


def backdrop(kind, name, centre, s, floor):
    """centre: middle of the subject; s: its width; floor: the ground level under it."""
    sky(kind)
    rng = random.Random(name)
    b = Builder()
    cx, cy = centre[0], centre[1]
    at = lambda x, y, z=0.0: (cx + x * s, cy + y * s, floor + z * s)
    haze = (SKIES[kind][0], 2.6 * s, 11 * s)
    mat = lambda n, rgb, **kw: material(f"bg-{n}", rgb, 0.95, haze=haze, **kw)

    if kind in ("air", "air-dusk", "space"):
        if kind == "space":
            star = material("bg-star", (230, 236, 255), glow=2.5)
            for _ in range(130):
                b.ball(star, s * rng.choice((.006, .008, .014)), at(rng.uniform(-3.4, 3.4), rng.uniform(4, 6), rng.uniform(-2, 3)), group="set")
        else:
            tone = SKIES[kind][2]
            puff = material("bg-puff", tone, 1.0, vary=.1, scale=2)
            for i in range(46):
                x, y = rng.uniform(-4.5, 4.5), rng.uniform(1.6, 7)
                b.ball(puff, s * rng.uniform(.22, .6), at(x, y, rng.uniform(-1.9, -1.25)), group="set",
                       scale=(1.7, 1, .55), rough=.42, seed=i, smooth=True)
        return

    if kind.startswith("night"):
        floor_mat = material("bg-floor", tuple(int(v * .7) for v in SKIES[kind][0]), 0.25, 0.4, vary=.25)
        b.box(floor_mat, (40 * s, 40 * s, .02), at(0, 0, -.012), group="set", bevel=0)
        shell = mat("rack", (30, 36, 50))
        colours = {"night-red": ((255, 70, 40), (255, 160, 60)), "night-amber": ((255, 184, 60), (255, 120, 30))}.get(
            kind, ((70, 200, 255), (90, 240, 170)))
        lamps = [material(f"bg-led{i}", c, glow=2.2) for i, c in enumerate(colours)]
        for i in range(-6, 7):
            x, y = i * .5 + rng.uniform(-.06, .06), rng.uniform(2.1, 3.0)
            h = rng.uniform(.7, 1.7)
            b.box(shell, (.4 * s, .2 * s, h * s), at(x, y, h / 2), group="set", bevel=0)
            for k in range(int(h * 9)):
                if rng.random() < .55:
                    b.box(rng.choice(lamps), (rng.uniform(.04, .2) * s, .01 * s, .018 * s),
                          at(x + rng.uniform(-.09, .09), y - .11, .08 + k * .105), group="set", bevel=0)
        return

    ground = {"field": (80, 68, 40), "forest": (56, 58, 36), "city": (84, 76, 68), "dusk": (72, 52, 38),
              "sea": (30, 74, 104)}[kind]
    if kind == "sea":
        water = material("bg-water", ground, 0.12, 0.35, vary=.2, scale=1.4, haze=haze)
        terrain(b, water, (cx, cy + 8 * s), 30 * s, floor + .03 * s, .12 * s, rng.random())
        for i in range(10):
            x = -5 + i * 1.1 + rng.uniform(-.4, .4)
            b.ball(mat("coast", (86, 96, 92)), s * rng.uniform(.5, .9), at(x, rng.uniform(11, 13), -.1),
                   group="set", scale=(1.6, 1, rng.uniform(.3, .6)), rough=.4, seed=i)
        return

    soil = material("bg-soil", ground, 0.95, camo=(tuple(int(v * .7) for v in ground), tuple(min(255, int(v * 1.25)) for v in ground)),
                    scale=2.2 / s, haze=haze)
    terrain(b, soil, (cx, cy + 6 * s), 24 * s, floor + .025 * s, .07 * s, rng.random())
    stones = mat("stone", tuple(int(v * 1.15) for v in ground))
    for _ in range(90):
        b.ball(stones, s * rng.uniform(.012, .04), at(rng.uniform(-1.6, 1.6), rng.uniform(-1.3, 1.6)), group="set",
               rough=.5, seed=rng.randrange(99), smooth=False)
    if kind in ("field", "forest"):
        greens = [(48, 68, 34), (70, 88, 40), (38, 54, 36), (92, 96, 48)]
        leaves = [mat(f"leaf{i}", c, camo=(tuple(int(v * .55) for v in c), tuple(int(v * 1.4) for v in c)), scale=11 / s)
                  for i, c in enumerate(greens)]
        trunk = mat("trunk", (90, 74, 52))
        dense = kind == "forest"
        for i in range(100 if dense else 66):
            x = rng.uniform(-4.2, 4.2)
            y = rng.uniform(1.5 if dense else 2.6, 6.5)
            if rng.random() < .45:
                h = rng.uniform(.7, 1.5)
                for k in range(5):
                    b.cyl(rng.choice(leaves[::2]), s * (.3 - k * .048), s * h * .3, at(x, y, h * (.22 + k * .16)),
                          radius2=0, group="set", segments=9)
            else:
                r = rng.uniform(.2, .46)
                b.ball(rng.choice(leaves), s * r, at(x, y, r * rng.uniform(.6, 1.5)), group="set", rough=.5,
                       seed=i, smooth=False)
        for i in range(8 if dense else 3):
            x = rng.uniform(-2.5, 2.5)
            b.rod(trunk, at(x, 2.4, 0), at(x + rng.uniform(-.1, .1), 2.5, 2.2), s * .03, group="set")
        grass = leaves[3]
        for _ in range(240):
            x, y = rng.uniform(-1.8, 1.8), rng.uniform(-.6, 2.2)
            b.cyl(grass, s * .012, s * rng.uniform(.04, .11), at(x, y, .02), radius2=0, group="set", segments=5,
                  rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), 0))
    else:
        walls = [mat("wall0", (124, 104, 90)), mat("wall1", (146, 130, 108)), mat("wall2", (98, 92, 96))]
        hole = mat("hole", (40, 34, 36))
        lit = material("bg-window", (255, 196, 92), glow=1.8)
        for i in range(32):
            x, y = rng.uniform(-4.4, 4.4), rng.uniform(2.6, 7)
            w, h = rng.uniform(.42, .85), rng.uniform(.5, 1.7)
            wall = rng.choice(walls)
            b.box(wall, (w * s, .4 * s, h * s), at(x, y, h / 2), group="set", bevel=0)
            b.box(wall, (w * s * .45, .4 * s, .2 * s), at(x + rng.choice((-1, 1)) * w * .26, y, h + .06), group="set", bevel=0)
            for row in range(int(h / .2)):
                for col in range(int(w / .16)):
                    glow_now = kind == "dusk" and rng.random() < .18
                    b.box(lit if glow_now else hole, (.07 * s, .02 * s, .09 * s),
                          at(x - w / 2 + .11 + col * .16, y - .21, .14 + row * .2), group="set", bevel=0)
        for _ in range(60):
            b.box(rng.choice(walls), (s * rng.uniform(.05, .18), s * rng.uniform(.05, .18), s * rng.uniform(.03, .1)),
                  at(rng.uniform(-2.6, 2.6), rng.uniform(1.0, 2.4), .02), group="set",
                  rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, 90)), bevel=0)
