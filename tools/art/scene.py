"""Runs inside Blender: render the sprite passes and the cameo of each named model.

    blender -b --factory-startup -P scene.py -- OUTDIR NAME...

One Blender unit is one map cell (24 sprite pixels). Models face +Y (north).
"""
import math
import os
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
import animate  # noqa: E402
import backdrops  # noqa: E402
import models  # noqa: E402
import kit  # noqa: E402
from kit import Builder, material  # noqa: E402

SUPER = 6
CAMEOS_ONLY = "EZD_CAMEOS_ONLY" in os.environ
NO_CAMEOS = "EZD_NO_CAMEOS" in os.environ
ELEVATION = math.radians(58)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_sun(direction, strength, angle, colour=(1, 0.95, 0.86)):
    light = bpy.data.lights.new("sun", "SUN")
    light.energy, light.angle, light.color = strength, math.radians(angle), colour
    obj = bpy.data.objects.new("sun", light)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    return obj


def setup_render(width, height, samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 10


def ambient(colour, strength):
    world = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*colour, 1)
    bg.inputs["Strength"].default_value = strength


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def camera(name):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene.camera = obj
    return obj


def clear_parts(builder):
    for empty in builder.groups.values():
        for child in list(empty.children):
            bpy.data.meshes.remove(child.data)
    builder.spinners.clear()


class Studio:
    """Lights and camera for one sprite, able to render colour, team mask and ground shadow."""

    def __init__(self, spec, out):
        size = spec["frame"]
        self.spec, self.out, self.size = spec, out, size
        setup_render(size * SUPER, size * SUPER, 8)
        ambient((0.62, 0.68, 0.85), 0.55)
        self.sun = add_sun((-0.52, -0.16, 0.86), 3.6, 6)
        cam = camera("cam")
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = size / 24
        cam.location = (0, -20 * math.cos(ELEVATION), 20 * math.sin(ELEVATION))
        aim(cam, (0, 0, 0))
        if spec.get("infantry"):
            cam.location.z += 0.34
        self.ground = None
        if spec.get("shadow"):
            bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
            self.ground = bpy.context.object
            self.ground.is_shadow_catcher = True
            self.ground.hide_render = True
        self.black = material("mask-black", (0, 0, 0))
        self.white = material("mask-white", (255, 255, 255), glow=1.0)
        self.coats = {}
        for mat in (self.black, self.white):
            mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0

    def mask(self, mat):
        """White where mat takes the player's colour, black elsewhere."""
        coat = mat.get("coat")
        if coat is None:
            return self.white if mat.get("team") else self.black
        if coat not in self.coats:
            stand_in = self.coats[coat] = self.white.copy()
            nodes, links = stand_in.node_tree.nodes, stand_in.node_tree.links
            bsdf = nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
            links.new(kit.upward(nodes, links, coat), bsdf.inputs["Emission Strength"])
        return self.coats[coat]

    def shot(self, builder, stem, groups, shadow_from=None):
        for name, empty in builder.groups.items():
            for child in empty.children:
                child.hide_render = name not in groups
        scene = bpy.context.scene
        render(self.out / f"{stem}.png")
        saved = {}
        for empty in builder.groups.values():
            for child in empty.children:
                if not child.hide_render:
                    saved[child] = child.data.materials[0]
                    child.data.materials[0] = self.mask(saved[child])
        self.sun.hide_render = True
        ambient((0, 0, 0), 0)
        scene.cycles.samples = 3
        if any(mat.get("team") or "coat" in mat for mat in saved.values()):
            render(self.out / f"{stem}-mask.png")
        for child, mat in saved.items():
            child.data.materials[0] = mat
        self.sun.hide_render = False
        ambient((0.62, 0.68, 0.85), 0.55)
        if self.ground and shadow_from:
            shutil.copy(self.out / f"{shadow_from}-shadow.png", self.out / f"{stem}-shadow.png")
        elif self.ground:
            self.ground.hide_render = False
            scene.render.resolution_percentage = 50
            scene.cycles.samples = 5
            render(self.out / f"{stem}-shadow.png")
            scene.render.resolution_percentage = 100
            self.ground.hide_render = True
        scene.cycles.samples = 8


def turn_to(builder, degrees):
    for empty in builder.groups.values():
        empty.rotation_euler.z = math.radians(degrees)


def sprites(name, spec, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder = Builder()
    studio = Studio(spec, out)
    layers = spec.get("layers", {"body": ["body", "spin"]})

    if spec.get("infantry"):
        return  # infantry.py draws the soldiers.

    if spec.get("anim"):
        animate.sprites(spec, builder, studio, clear_parts)
        return

    spec["build"](builder, material)
    if "directions" in spec:
        for i, direction in enumerate(spec["directions"]):
            if i:
                # The climbing and diving warheads are mirror images.
                for empty in builder.groups.values():
                    empty.scale.y = -1
            studio.shot(builder, f"{direction}-00-00", ["body"])
        return

    states = spec.get("states")
    turns = spec.get("turret_phases")
    for p in range(len(states) if states else spec.get("phases", 1)):
        if states:
            pose(spec, builder, *states[p], p)
        for layer, groups in layers.items():
            if states and (p or turns) and layer != "body":
                continue
            buildings_body = spec.get("building") and layer == "body"
            for facing in ([0] if buildings_body else range(32)):
                turn_to(builder, facing * 11.25)
                if not states:
                    for obj, blade, step in builder.spinners:
                        obj.rotation_euler.z = math.radians(blade + step * p)
                # Running gear and tubes hardly change the shadow: render it for the first state only.
                studio.shot(builder, f"{layer}-{facing:02d}-{p:02d}", groups,
                            f"{layer}-{facing:02d}-00" if states and p else None)

    # Gear that keeps turning on a turret: a radar, charging coils.
    for q in range(turns or 0):
        pose(spec, builder, 0, 0, 0, q)
        for layer, groups in layers.items():
            if layer != "body":
                for facing in range(32):
                    turn_to(builder, facing * 11.25)
                    studio.shot(builder, f"{layer}-{facing:02d}-{q:02d}", groups)

    # Animations used at some headings only.
    for block, facings, poses in spec.get("extra", ()):
        for p, (step, fire) in enumerate(poses):
            pose(spec, builder, step, fire, p)
            for facing in facings:
                turn_to(builder, facing * 11.25)
                studio.shot(builder, f"{block}-{facing:02d}-{p:02d}", layers["body"])


def pose(spec, builder, step, fire, index, spin=0):
    """Rebuild the model in one animation state; a floating hull also rolls and pitches with the swell."""
    clear_parts(builder)
    builder.step, builder.fire, builder.spin = step, fire, spin
    spec["build"](builder, material)
    pitch, roll = spec.get("rock", (0, 0))
    swell = step * math.pi / 2
    body = builder.groups["body"]
    body.rotation_euler.x = math.radians(0 if fire else pitch * math.cos(swell))
    body.rotation_euler.y = math.radians(0 if fire else roll * math.sin(swell))


def fit(cam, spec, fill):
    """Place a perspective camera so the subject fills the frame the way a classic cameo does."""
    bpy.context.view_layer.update()
    points = []
    for obj in bpy.context.scene.collection.objects:
        if obj.type == "MESH" and obj.parent and obj.parent.name != "set":
            points += [obj.matrix_world @ v.co for v in obj.data.vertices]
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    crop = spec.get("crop")
    framed = points
    if crop:
        floor = low.z + (high.z - low.z) * crop[0]
        framed = [p for p in points if p.z >= floor]
    elevation = math.radians(spec.get("elevation", 10))
    forward = Vector((0, math.cos(elevation), -math.sin(elevation)))
    up = Vector((0, math.sin(elevation), math.cos(elevation)))
    right = Vector((1, 0, 0))
    centre = Vector([(min(p[i] for p in framed) + max(p[i] for p in framed)) / 2 for i in range(3)])
    lens = spec.get("lens", 70)
    cam.data.lens, cam.data.sensor_width = lens, 36
    focal, aspect = lens / 36, 0.75
    distance = 6.0
    for _ in range(8):
        eye = centre - forward * distance
        us = [(p - eye).dot(right) / (p - eye).dot(forward) * focal for p in framed]
        vs = [(p - eye).dot(up) / (p - eye).dot(forward) * focal for p in framed]
        scale = max((max(us) - min(us)) / fill[0], (max(vs) - min(vs)) / (fill[1] * aspect))
        distance *= scale
    cam.location = centre - forward * distance
    cam.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()
    cam.data.shift_x = (max(us) + min(us)) / 2
    # Keep the subject above the name strip.
    cam.data.shift_y = (max(vs) + min(vs)) / 2 - (0.035 if not crop else -0.02) * fill[1]
    return distance, centre, (high.x - low.x, high.z - low.z), low.z


def cameo(name, spec, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder = Builder()
    builder.portrait = True
    kit.livery = False
    spec.get("portrait", spec["build"])(builder, material)
    setup_render(384, 288, 40)
    bpy.context.scene.render.film_transparent = False
    team = bpy.data.materials.get("team")
    if team:
        team.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.12, 0.07, 1)

    air = spec.get("backdrop") in ("air", "air-dusk") and not spec.get("cameo_only")
    for empty in builder.groups.values():
        empty.rotation_euler.z += math.radians(spec.get("turn", 140))
        empty.location.z += spec.get("lift", 0.0)
        if air:
            empty.rotation_euler.x, empty.rotation_euler.y = map(math.radians, spec.get("bank", (4, -17)))
        for child in empty.children:
            child.hide_render = False
    for obj, blade, step in builder.spinners:
        obj.rotation_euler.z = math.radians(blade + step)

    cam = camera("cameo")
    fill = spec.get("fill", (1.08, 0.84))
    distance, centre, extent, low = fit(cam, spec, fill)
    s = max(0.9, min(extent[0], 3.2), extent[1] * 1.2)
    kind = spec.get("backdrop", "field")
    floor = 0 if not spec.get("lift") else low - 0.5
    if spec.get("building"):
        floor = 0
    backdrops.backdrop(kind, name, centre, s, floor)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = distance
    cam.data.dof.aperture_fstop = (cam.data.lens / 1000) / (0.035 * s)

    night = kind.startswith("night") or kind == "space"
    warm = (1, 0.72, 0.46) if kind in ("dusk", "air-dusk") else (1, 0.94, 0.82)
    add_sun((-0.72, -0.42, 0.55), 3.2 if night else 4.6, 3, warm)
    rim = {"night-red": (1, 0.25, 0.15), "night-teal": (0.2, 0.9, 0.85), "night-amber": (1, 0.6, 0.2)}.get(kind, (0.4, 0.6, 1))
    add_sun((0.85, 0.45, 0.35), 3.4 if night else 1.8, 5, rim)
    add_sun((0.15, -0.9, 0.2), 0.7, 40, (0.7, 0.78, 1))
    render(out / "cameo.png")


def main():
    out, *names = sys.argv[sys.argv.index("--") + 1:]
    for name in names:
        spec = models.MODELS[name]
        folder = Path(out) / name
        folder.mkdir(parents=True, exist_ok=True)
        if not spec.get("cameo_only") and not CAMEOS_ONLY:
            sprites(name, spec, folder)
        if not NO_CAMEOS:
            cameo(name, spec, folder)
        print("rendered", name, flush=True)


main()
