"""Blender-side modelling helpers shared by the unit, building and cameo models.

Models face +Y. Px works in sprite pixels (24 to a map cell) so shapes can be laid out on the pixel grid.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

PX = 1 / 24
# The neutral tone of everything the game tints; sprite_frame() turns its brightness into palette indices 80-95.
TEAM = (172, 164, 146)
# Cameos show the service paint only: they have no player colour.
livery = True


def material(name, rgb, rough=0.65, metal=0.0, vary=0.0, glow=0.0, team=False, camo=(), scale=5.0, haze=None,
             coat=None):
    """camo: extra colours laid over rgb in hard-edged patches. haze: (colour, near, far) for distant scenery.
    coat: surfaces whose normal points up by more than this (-1 to 1) wear the player's colour instead, with the
    same camouflage in lighter and darker shades; what faces sideways keeps the service paint."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    linear = lambda c: [(v / 255) ** 2.2 for v in c]
    bsdf.inputs["Base Color"].default_value = (*linear(rgb), 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*linear(rgb), 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    if vary or camo:
        coords = nodes.new("ShaderNodeTexCoord")
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 3.0 if camo else 6.0
        ramp = nodes.new("ShaderNodeValToRGB")
        links.new(coords.outputs["Object"], tex.inputs["Vector"])
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        elements = ramp.color_ramp.elements
        if camo:
            ramp.color_ramp.interpolation = "CONSTANT"
            elements[0].color = (*linear(rgb), 1)
            stops = [0.47, 0.56]
            elements[1].position = stops[0]
            elements[1].color = (*linear(camo[0]), 1)
            for stop, colour in zip(stops[1:], camo[1:]):
                elements.new(stop).color = (*linear(colour), 1)
        else:
            elements[0].position, elements[1].position = 0.35, 0.65
            elements[0].color = (*[c * (1 - vary) for c in linear(rgb)], 1)
            elements[1].color = (*[min(1, c * (1 + vary)) for c in linear(rgb)], 1)
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if coat is not None and livery:
        painted_top(mat, coat, rgb, camo, vary)
    if haze:
        colour, near, far = haze
        distance = nodes.new("ShaderNodeCameraData")
        fade = nodes.new("ShaderNodeMapRange")
        fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = near, far
        fade.inputs["To Max"].default_value = 0.92
        air = nodes.new("ShaderNodeEmission")
        air.inputs["Color"].default_value = (*linear(colour), 1)
        mix = nodes.new("ShaderNodeMixShader")
        links.new(distance.outputs["View Distance"], fade.inputs["Value"])
        links.new(fade.outputs["Result"], mix.inputs["Fac"])
        links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        links.new(air.outputs["Emission"], mix.inputs[2])
        links.new(mix.outputs["Shader"], nodes["Material Output"].inputs["Surface"])
    mat["team"] = team
    return mat


def upward(nodes, links, coat):
    """A node socket: 1 where the surface faces up by more than coat."""
    geometry, split = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ")
    test = nodes.new("ShaderNodeMath")
    test.operation = "GREATER_THAN"
    test.inputs[1].default_value = coat
    links.new(geometry.outputs["Normal"], split.inputs["Vector"])
    links.new(split.outputs["Z"], test.inputs[0])
    return test.outputs["Value"]


def painted_top(mat, coat, rgb, camo, vary):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    base = bsdf.inputs["Base Color"]
    mix = nodes.new("ShaderNodeMixRGB")
    light = lambda c: c[0] * .3 + c[1] * .59 + c[2] * .11
    tone = lambda f: (*[(v * f / 255) ** 2.2 for v in TEAM], 1)
    # Dark paints stay a little darker than light ones.
    own = min(1.0, max(.74, .9 * (light(rgb) / 115) ** .35))
    if base.is_linked:
        old = base.links[0].from_node
        ramp = nodes.new("ShaderNodeValToRGB")
        links.new(old.inputs["Fac"].links[0].from_socket, ramp.inputs["Fac"])
        source, target = old.color_ramp, ramp.color_ramp
        target.interpolation = source.interpolation
        shades = [1, *(min(1.2, max(.74, light(c) / light(rgb))) for c in camo)] if camo else [1 - vary / 3, 1 + vary / 3]
        while len(target.elements) < len(source.elements):
            target.elements.new(.9)
        for element, like, shade in zip(target.elements, source.elements, shades):
            element.position, element.color = like.position, tone(own * shade)
        links.new(old.outputs["Color"], mix.inputs["Color1"])
        links.new(ramp.outputs["Color"], mix.inputs["Color2"])
    else:
        mix.inputs["Color1"].default_value, mix.inputs["Color2"].default_value = base.default_value, tone(own)
    links.new(upward(nodes, links, coat), mix.inputs["Fac"])
    links.new(mix.outputs["Color"], base)
    mat["coat"] = coat


class Builder:
    """Adds parts to a group (an empty), so a turret or rotor can be rendered or turned on its own."""

    def __init__(self):
        self.groups = {}
        self.spinners = []
        # The animation state being modelled: movement phase and, for weapons, 1 just fired, 2 reloading.
        self.step = self.fire = self.spin = 0
        self.portrait = False

    def group(self, name):
        if name not in self.groups:
            empty = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(empty)
            self.groups[name] = empty
        return self.groups[name]

    def _add(self, mesh_bm, mat, group, loc, rot=(0, 0, 0), bevel=0.0, smooth=False):
        mesh = bpy.data.meshes.new("part")
        bmesh.ops.recalc_face_normals(mesh_bm, faces=mesh_bm.faces)
        mesh_bm.to_mesh(mesh)
        mesh_bm.free()
        if smooth:
            mesh.shade_smooth()
        obj = bpy.data.objects.new("part", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(mat)
        obj.location = loc
        obj.rotation_euler = [math.radians(a) for a in rot]
        obj.parent = self.group(group)
        if bevel:
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 2
        return obj

    def box(self, mat, size, loc, rot=(0, 0, 0), group="body", bevel=0.012, taper=(1, 1), shift=0.0):
        """taper scales the top face in x and y; shift slides the top face along y (sloped armour)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            top = v.co.z > 0
            v.co.x *= size[0] * (taper[0] if top else 1)
            v.co.y = v.co.y * size[1] * (taper[1] if top else 1) + (shift if top else 0)
            v.co.z *= size[2]
        return self._add(bm, mat, group, loc, rot, bevel)

    def cyl(self, mat, radius, depth, loc, rot=(0, 0, 0), group="body", radius2=None, segments=20, bevel=0.0,
            smooth=False):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
        obj = self._add(bm, mat, group, loc, rot, bevel)
        if smooth:
            for face in obj.data.polygons:
                face.use_smooth = len(face.vertices) == 4
        return obj

    def ball(self, mat, radius, loc, group="body", scale=(1, 1, 1), smooth=True, rough=0.0, seed=0, rot=(0, 0, 0)):
        """rough displaces the surface with noise (rocks, foliage, smoke)."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4 if rough else 3, radius=radius)
        for v in bm.verts:
            bump = 1 + rough * noise.noise(v.co * (2.2 / radius) + Vector((seed, seed * 2, 0))) if rough else 1
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) * bump
        return self._add(bm, mat, group, loc, rot, smooth=smooth)

    def hull(self, mat, points, group="body", bevel=0.008, loc=(0, 0, 0), rot=(0, 0, 0)):
        """Convex solid around the points: armour, noses, anything faceted."""
        bm = bmesh.new()
        verts = [bm.verts.new(p) for p in points]
        result = bmesh.ops.convex_hull(bm, input=verts)
        unused = [v for v in result["geom_interior"] if isinstance(v, bmesh.types.BMVert)]
        bmesh.ops.delete(bm, geom=unused, context="VERTS")
        return self._add(bm, mat, group, loc, rot, bevel)

    def plate(self, mat, outline, thickness, loc, group="body", rot=(0, 0, 0), bevel=0.008):
        """Extrude a flat outline [(x, y), ...]: wings, fins, hull decks."""
        bm = bmesh.new()
        face = bm.faces.new([bm.verts.new((x, y, -thickness / 2)) for x, y in outline])
        ext = bmesh.ops.extrude_face_region(bm, geom=[face])
        for v in (g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)):
            v.co.z += thickness
        return self._add(bm, mat, group, loc, rot, bevel)

    def torus(self, mat, radius, tube, loc, rot=(0, 0, 0), group="body", arc=360, segments=40):
        bm = bmesh.new()
        closed = arc >= 360
        rings = []
        for i in range(segments if closed else segments + 1):
            a = math.radians(arc) * i / segments
            ring = []
            for j in range(10):
                b = math.tau * j / 10
                r = radius + tube * math.cos(b)
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), tube * math.sin(b))))
            rings.append(ring)
        for i in range(segments):
            lower, upper = rings[i], rings[(i + 1) % len(rings)]
            for j in range(10):
                bm.faces.new((lower[j], upper[j], upper[(j + 1) % 10], lower[(j + 1) % 10]))
        return self._add(bm, mat, group, loc, rot, smooth=True)

    def rod(self, mat, start, end, radius, group="body", radius2=None, smooth=False, segments=10):
        a, b = Vector(start), Vector(end)
        obj = self.cyl(mat, radius, (b - a).length, (a + b) / 2, group=group, segments=segments, radius2=radius2,
                       smooth=smooth)
        obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        return obj

    def limb(self, mat, points, radii, group="body", segments=14):
        """A smooth jointed tube: arms, legs, cables, worms."""
        for i, (a, b) in enumerate(zip(points, points[1:])):
            self.rod(mat, a, b, radii[i], group=group, radius2=radii[i + 1], smooth=True, segments=segments)
        for point, radius in zip(points, radii):
            self.ball(mat, radius, point, group=group)


class Px:
    """Pixel-unit front end. Boxes and cylinders sit on their z; y points forward."""

    def __init__(self, b, group="body"):
        self.b, self.group = b, group

    def on(self, group):
        return Px(self.b, group)

    def box(self, mat, x, y, z, w, l, h, taper=(1, 1), shift=0.0, rot=(0, 0, 0), bevel=0.45):
        return self.b.box(mat, (w * PX, l * PX, h * PX), (x * PX, y * PX, (z + h / 2) * PX), rot=rot,
                          group=self.group, bevel=bevel * PX, taper=taper, shift=shift * PX)

    def cyl(self, mat, x, y, z, r, h, r2=None, segments=20, smooth=True):
        return self.b.cyl(mat, r * PX, h * PX, (x * PX, y * PX, (z + h / 2) * PX), group=self.group,
                          radius2=None if r2 is None else r2 * PX, segments=segments, smooth=smooth)

    def rod(self, mat, start, end, r, r2=None, segments=12):
        return self.b.rod(mat, [v * PX for v in start], [v * PX for v in end], r * PX, group=self.group,
                          radius2=None if r2 is None else r2 * PX, smooth=True, segments=segments)

    def ball(self, mat, x, y, z, r, scale=(1, 1, 1)):
        return self.b.ball(mat, r * PX, (x * PX, y * PX, z * PX), group=self.group, scale=scale)

    def hull(self, mat, points, bevel=0.35):
        return self.b.hull(mat, [(x * PX, y * PX, z * PX) for x, y, z in points], group=self.group, bevel=bevel * PX)

    def plate(self, mat, outline, z, h, bevel=0.2):
        return self.b.plate(mat, [(x * PX, y * PX) for x, y in outline], h * PX, (0, 0, (z + h / 2) * PX),
                            group=self.group, bevel=bevel * PX)

    def wedge(self, mat, bottom, z0, top, z1, bevel=0.35):
        """Solid between a bottom outline and a top outline."""
        return self.hull(mat, [(x, y, z0) for x, y in bottom] + [(x, y, z1) for x, y in top], bevel)


def mirrored(points):
    """A symmetric outline from its right-hand side, listed back to front."""
    return points + [(-x, y) for x, y in reversed(points)]


def paints(m):
    return dict(
        dark=m("dark", (34, 36, 36), 0.55, 0.3),
        rubber=m("rubber", (25, 24, 22), 0.9),
        track=m("track", (48, 42, 36), 0.8, 0.3, vary=0.4, scale=40),
        steel=m("steel", (112, 116, 122), 0.35, 0.8),
        iron=m("iron", (74, 76, 80), 0.45, 0.6, vary=0.15),
        white=m("white", (196, 196, 190), 0.55, vary=0.08),
        grey=m("grey", (112, 118, 124), 0.5, 0.2, vary=0.12),
        concrete=m("concrete", (140, 134, 122), 0.9, vary=0.18),
        asphalt=m("asphalt", (70, 68, 66), 0.95, vary=0.2),
        brick=m("brick", (122, 62, 46), 0.85, vary=0.3, scale=14),
        sand=m("sand", (172, 146, 92), 0.85, vary=0.2),
        glass=m("glass", (48, 92, 132), 0.08, 0.6),
        lamp=m("lamp", (90, 220, 245), glow=2.5),
        red=m("red", (200, 36, 28), 0.4, glow=0.4),
        green=m("green", (70, 220, 90), glow=1.8),
        amber=m("amber", (250, 176, 50), glow=2.0),
        brass=m("brass", (176, 134, 56), 0.35, 0.8),
        team=m("team", TEAM, 0.55, 0.1, team=True),
    )


def rng(name):
    return random.Random(name)
