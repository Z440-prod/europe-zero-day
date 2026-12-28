"""Registry of every model, built from code, plus the generic battle tank and the FPV drone.

Sprite spec: frame (pixels), layers {sheet: [groups]}, phases (animation frames), shadow (bake a ground shadow),
building (idle and damaged frames), infantry (stand, run and shoot poses), append (turret frames in the body sheet).
Cameo spec: backdrop, turn (degrees), elevation (degrees), lens, fill (share of width and height), lift.
"""
from kit import paints

MODELS = {}


def model(name, **spec):
    def add(build):
        MODELS[name] = dict(spec, build=build)
        return build
    return add


@model("ezmbt", frame=48, shadow=True, states=[(0, 0), (1, 0), (2, 0)], layers={"body": ["body"], "turret": ["turret"]},
       turn=140, elevation=10, backdrop="field", fill=(1.06, .82))
def main_battle_tank(b, m):
    # Low, wide Cold War tank: round cast turret and a plain long gun.
    p = paints(m)
    p["hull"] = m("mbt-hull", (104, 108, 80), 0.55, 0.2, vary=0.22, coat=.45)
    p["hull2"] = m("mbt-shade", (70, 74, 56), 0.6, 0.2, vary=0.2)
    for side in (-1, 1):
        b.box(p["track"], (0.16, 1.02, 0.17), (side * 0.27, 0, 0.1), bevel=0.06)
        for i in range(5):
            b.cyl(p["iron"], 0.085, 0.175, (side * 0.285, -0.37 + i * 0.185, 0.095), rot=(0, 90, 0))
            b.cyl(p["dark"], 0.032, 0.19, (side * 0.287, -0.37 + i * 0.185, 0.095), rot=(0, 90, 0))
        b.box(p["hull2"], (0.19, 1.04, 0.035), (side * 0.27, 0, 0.205))
        # Track links travel forwards along the top run.
        for i in range(11):
            b.box(p["steel"], (0.07, 0.03, 0.016), (side * 0.345, -0.49 + i * 0.092 + b.step * 0.031, 0.226), bevel=0)
        for i in range(3):
            b.box(p["hull"], (0.17, 0.2, 0.07), (side * 0.27, -0.26 + i * 0.26, 0.25))
    b.box(p["hull"], (0.40, 0.98, 0.15), (0, -0.01, 0.19), taper=(1, 0.82), shift=-0.05)
    for i in range(5):
        b.box(p["dark"], (0.3, 0.022, 0.012), (0, -0.44 + i * 0.05, 0.297), bevel=0)
    for side in (-1, 1):
        b.box(p["lamp"], (0.035, 0.012, 0.022), (side * 0.15, 0.475, 0.21), bevel=0)
    b.box(p["team"], (0.34, 0.07, 0.02), (0, -0.44, 0.31))
    t = dict(group="turret")
    b.ball(p["hull"], 0.25, (0, -0.05, 0.3), scale=(1, 1.1, 0.55), **t)
    b.box(p["hull2"], (0.3, 0.14, 0.1), (0, -0.33, 0.35), **t)
    b.cyl(p["hull2"], 0.085, 0.05, (-0.1, -0.08, 0.44), **t)
    b.cyl(p["team"], 0.06, 0.02, (-0.1, -0.08, 0.47), **t)
    b.cyl(p["hull2"], 0.06, 0.03, (0.11, -0.1, 0.44), **t)
    b.rod(p["dark"], (0.11, -0.08, 0.47), (0.11, 0.12, 0.49), 0.016, **t)
    b.rod(p["dark"], (0.15, -0.2, 0.42), (0.17, -0.27, 0.72), 0.006, **t)
    b.box(p["hull2"], (0.15, 0.09, 0.1), (0, 0.23, 0.34), **t)
    b.rod(p["hull"], (0, 0.25, 0.342), (0, 0.84, 0.342), 0.038, **t)
    b.rod(p["hull2"], (0, 0.56, 0.342), (0, 0.66, 0.342), 0.055, **t)
    b.rod(p["dark"], (0, 0.82, 0.342), (0, 0.89, 0.342), 0.048, **t)


@model("ezfpv", frame=36, phases=3, layers={"body": ["body", "spin"]}, turn=150, elevation=24,
       backdrop="city", fill=(1.04, .8), lift=0.6)
def fpv_drone(b, m):
    # Racing quad in carbon with a zip-tied anti-tank warhead slung underneath.
    p = paints(m)
    arm, rotor = 0.29, 0.20
    for sx in (-1, 1):
        for sy in (-1, 1):
            tip = (sx * arm, sy * arm, 0.04)
            b.rod(p["team"], (sx * 0.05, sy * 0.06, 0.02), tip, 0.03)
            b.cyl(p["iron"], 0.04, 0.075, (tip[0], tip[1], 0.055))
            b.cyl(p["team"], 0.043, 0.018, (tip[0], tip[1], 0.098))
            for blade in (0, 90):
                obj = b.box(p["grey" if blade else "team"], (rotor * 2, 0.036, 0.008), (tip[0], tip[1], 0.116 + blade * 0.00004),
                            rot=(0, 0, blade), group="spin", bevel=0)
                b.spinners.append((obj, blade, 30 * (sx * sy)))
    b.box(p["dark"], (0.14, 0.30, 0.045), (0, 0, 0.035))
    b.box(p["team"], (0.15, 0.24, 0.05), (0, -0.05, 0.085), bevel=0.018)
    b.box(p["rubber"], (0.05, 0.16, 0.02), (0, -0.04, 0.12))
    b.ball(p["glass"], 0.045, (0, 0.17, 0.065))
    b.box(p["dark"], (0.11, 0.07, 0.085), (0, 0.13, 0.06))
    warhead = m("warhead", (100, 110, 62), 0.5, 0.2, vary=0.15)
    b.rod(warhead, (0, -0.1, -0.065), (0, 0.2, -0.065), 0.066, smooth=True)
    b.rod(warhead, (0, 0.2, -0.065), (0, 0.33, -0.065), 0.066, radius2=0.01, smooth=True)
    b.rod(p["brass"], (0, 0.33, -0.065), (0, 0.4, -0.065), 0.012)
    b.rod(p["red"], (0, 0.13, -0.065), (0, 0.16, -0.065), 0.069)
    for y in (-0.05, 0.08):
        b.torus(p["white"], 0.068, 0.008, (0, y, -0.065), rot=(90, 0, 0))
    b.rod(p["dark"], (-0.04, -0.14, 0.07), (-0.11, -0.27, 0.2), 0.008)
    b.rod(p["dark"], (0.04, -0.14, 0.07), (0.11, -0.27, 0.2), 0.008)


import vehicles, aircraft, stockunits, troops, buildings, scenes, world  # noqa: E402,F401  (each registers its models)
import national  # noqa: E402

national.register()
