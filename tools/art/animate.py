"""Runs inside Blender: the animation passes of a building (scene.py calls this for specs with anim).

Idle frames rebuild the model with builder.phase going round one loop; the models move their own parts.
Make frames cut the finished model off at a rising height and surround it with scaffolding and a crane.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from kit import PX, Px, material, paints

IDLE = 8
MAKE = 12
PAD = 1.6  # pixels: the foundation is there from the first frame


def rebuild(builder, spec, clear, phase, constructing=False):
    clear(builder)
    builder.phase, builder.constructing = phase, constructing
    spec["build"](builder, material)
    bpy.context.view_layer.update()


def parts(builder):
    return [child for empty in builder.groups.values() for child in empty.children]


def cut(obj, height):
    """Remove everything of a part above height (world units)."""
    world = obj.matrix_world.copy()
    zs = [(world @ v.co).z for v in obj.data.vertices]
    if max(zs) <= height:
        return
    if min(zs) >= height:
        bpy.data.meshes.remove(obj.data)
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(world)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, height),
                           plane_no=(0, 0, 1), clear_outer=True)
    # A scan fill, so a ring stays a ring: the cut of a torus is an annulus, not two discs.
    bmesh.ops.triangle_fill(bm, edges=[e for e in bm.edges if e.is_boundary], use_beauty=True)
    bm.transform(world.inverted())
    bm.to_mesh(obj.data)
    bm.free()


def site(builder):
    """Bounding box in pixels of what stands above the foundation, and the height of the model."""
    low, high = Vector((1e9, 1e9, 0)), Vector((-1e9, -1e9, 0))
    for obj in parts(builder):
        points = [obj.matrix_world @ v.co / PX for v in obj.data.vertices]
        if max(p.z for p in points) > PAD + 2:
            for p in points:
                low.x, low.y = min(low.x, p.x), min(low.y, p.y)
                high.x, high.y, high.z = max(high.x, p.x), max(high.y, p.y), max(high.z, p.z)
    return low, high


def scaffold(v, p, low, high, height, step):
    """Poles and planks round the unfinished walls."""
    xs, ys = (low.x + 1, high.x - 1), (low.y + 1, high.y - 1)
    top = height + 3
    for x in (xs[0], (xs[0] + xs[1]) / 2, xs[1]):
        for y in ys:
            if y == ys[1] and x not in xs:
                continue
            v.rod(p["brass"], (x, y, PAD), (x, y, top), .55, segments=6)
    for x in xs:
        v.rod(p["brass"], (x, ys[0], top - 1), (x, ys[1], top - 1), .4, segments=6)
    for y in ys:
        v.rod(p["brass"], (xs[0], y, top - 1), (xs[1], y, top - 1), .4, segments=6)
    v.box(p["sand"], xs[0] + (xs[1] - xs[0]) * (step % 3 + 1) / 4, ys[0], top - 1.4, 8, 2.4, .8)


def crane(v, p, low, high, size, step):
    """A yellow tower crane on the site, its jib swinging with a load on the hook."""
    x, y = high.x - 1, high.y - 1
    z = max(20.0, min(high.z + 8, size * .45))
    paint = material("crane", (232, 170, 24), 0.5)
    v.rod(paint, (x, y, PAD), (x, y, z), 1.1, segments=6)
    a = math.radians(200 + 28 * math.sin(step * .9))
    reach = min(22.0, (high.x - low.x) * .75)
    tip = (x + math.cos(a) * reach, y + math.sin(a) * reach, z)
    v.rod(paint, (x - math.cos(a) * 6, y - math.sin(a) * 6, z), tip, .8, segments=6)
    v.box(p["dark"], x - math.cos(a) * 5, y - math.sin(a) * 5, z - 2, 4, 4, 3)
    hook = (x + (tip[0] - x) * .75, y + (tip[1] - y) * .75)
    drop = z - 5 - (step % 4) * 3
    v.rod(p["dark"], (*hook, z), (*hook, drop), .25, segments=4)
    v.box(p["concrete"], *hook, drop - 3, 4.5, 3.5, 3)


def sprites(spec, builder, studio, clear):
    """Render body-00-PP (idle), make-KK and, for turreted defences, turret-FF-00."""
    turreted = "turret" in spec.get("layers", {})
    for p in range(IDLE):
        rebuild(builder, spec, clear, p / IDLE)
        studio.shot(builder, f"body-00-{p:02d}", ["body"])

    for k in range(MAKE):
        # The last frame is the finished building, so the hand-over to idle does not jump.
        rebuild(builder, spec, clear, 0, constructing=k < MAKE - 1)
        if k < MAKE - 1:
            low, high = site(builder)
            height = PAD + (high.z + 1 - PAD) * (k / (MAKE - 1)) ** 1.15
            for i, obj in enumerate(parts(builder)):
                # Each part is capped a hair lower than the last: coinciding caps render black.
                cut(obj, (height - (i % 9) * .02) * PX)
            v, p = Px(builder), paints(material)
            if 0 < k < MAKE - 2:
                scaffold(v, p, low, high, height, k)
            crane(v, p, low, high, spec["frame"], k)
        studio.shot(builder, f"make-{k:02d}", ["body", "turret"] if turreted else ["body"])

    if turreted:
        rebuild(builder, spec, clear, 0)
        for facing in range(32):
            for empty in builder.groups.values():
                empty.rotation_euler.z = math.radians(facing * 11.25)
            studio.shot(builder, f"turret-{facing:02d}-00", spec["layers"]["turret"])
