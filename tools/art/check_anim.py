#!/usr/bin/env python3
"""Check that the mod's sprites animate, show the player's colour and fit their sequences. Usage: check_anim.py

Exits 1 and lists the problems otherwise. Stock art (SHP files of the game) is not examined.

To cover another kind of actor, add an entry to KINDS: the mod or engine templates and actors that make an
actor one of that kind, and for each required sequence the least number of frames per facing.
"""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
MOD = ROOT / "mods" / "ezd"
sys.path.insert(0, str(ROOT / "tools" / "mapedition"))
import miniyaml  # noqa: E402

KINDS = {
    "building": (
        {"^Building", "^BasicBuilding", "^Defense", "^Wall"},
        {"make": 2, "idle": 2, "damaged-idle": 2},
    ),
    # Units (infantry, vehicles, aircraft, ships): add their templates and sequences here.
}


# Least share of the opaque pixels that must take the player's colour (palette indices 80-95), averaged over the
# frames of each sequence. Images with a build-up ("make") are buildings, all others units.
COLOUR = {"building": 0.15, "unit": 0.30}
# Sheets without an owner: landmarks, effects, blades and wrecks.
UNOWNED = re.compile(r"ez(lm_|fx_|rotor|wreck|hhusk|mcvhusk|glow|dust|wake|smoke|dish|flags)")
# States in which the colour burns, is still being built or is not the subject.
UNCOLOURED = re.compile(r"icon|make|damaged|die|muzzle|parachute")


def coloured(frames):
    """Share of the opaque pixels (not the shadow, index 4) in the player's colours."""
    pixels = b"".join(frame for heading in frames for frame in heading)
    opaque = sum(v > 4 for v in pixels)
    return sum(80 <= v < 96 for v in pixels) / max(1, opaque)


def load(section):
    """{key: node} of the mod.yaml section's own files; a repeated key merges, later values winning."""
    manifest = miniyaml.parse((MOD / "mod.yaml").read_text()).get(section)
    result = {}
    for entry in manifest.children:
        if entry.key.startswith("ezd|"):
            for node in miniyaml.parse((MOD / entry.key.split("|", 1)[1]).read_text()).children:
                result.setdefault(node.key, []).extend(node.children)
    return result


def resolve(table, key, seen=()):
    """Children of key as {name: {field: value or child dict}} and the set of everything it inherits."""
    fields, parents = {}, set()
    for child in table.get(key, []):
        if child.key.split("@")[0] == "Inherits":
            parents.add(child.value)
            if child.value not in seen:
                inherited, more = resolve(table, child.value, (*seen, key))
                parents |= more
                for name, value in inherited.items():
                    fields.setdefault(name, {}).update(value)
        elif child.key.startswith("-"):
            fields.pop(child.key[1:], None)
        else:
            entry = fields.setdefault(child.key, {})
            if child.value:
                entry[""] = child.value
            entry.update({c.key: c.value for c in child.children})
    return fields, parents


def sheet_frames(path, cache={}):
    if path not in cache:
        image = Image.open(path)
        width, height = map(int, image.info.get("FrameSize", f"{image.width},{image.height}").split(","))
        columns = image.width // width
        count = int(image.info.get("FrameAmount", columns * (image.height // height)))
        cache[path] = [image.crop((i % columns * width, i // columns * height, i % columns * width + width,
                                   i // columns * height + height)).tobytes() for i in range(count)]
    return cache[path]


def check_fit(image, name, fields, problems):
    """The frames a sequence uses, or None for stock art."""
    filename = fields.get("Filename", "")
    if not filename.endswith(".png"):
        return None
    path = MOD / "bits" / filename
    if not path.exists():
        problems.append(f"{image}.{name}: {filename} is missing")
        return None
    frames = sheet_frames(path)
    start = int(fields.get("Start", 0))
    length = len(frames) - start if fields.get("Length") == "*" else int(fields.get("Length", 1))
    facings = abs(int(fields.get("Facings", 1)))
    if "Frames" in fields:
        # An explicit list of frames, played in the given order.
        listed = [start + int(i) for i in fields["Frames"].split(",")]
        if len(listed) < facings * length or max(listed) >= len(frames):
            problems.append(f"{image}.{name}: its frame list does not fit {filename} ({len(frames)} frames)")
            return None
        return [[frames[i] for i in listed[f * length:(f + 1) * length]] for f in range(facings)]
    stride = int(fields.get("Stride", length))
    end = start + (facings - 1) * stride + length
    if start < 0 or length < 1 or end > len(frames):
        problems.append(f"{image}.{name}: uses frames {start}..{end - 1}, {filename} has {len(frames)}")
        return None
    return [frames[start + f * stride:start + f * stride + length] for f in range(facings)]


def main():
    rules, sequences = load("Rules"), load("Sequences")
    problems = []
    used = {}
    for image in sequences:
        for name, fields in resolve(sequences, image)[0].items():
            used[image, name] = check_fit(image, name, fields, problems)

    # Whatever a sequence claims to animate must move, at every heading (units, boats, jets, effects).
    for (image, name), frames in used.items():
        if frames and len(frames[0]) > 1 and any(len(set(heading)) < 2 for heading in frames):
            problems.append(f"{image}.{name}: {len(frames[0])} frames, but some heading does not move")

    shares = {}
    for (image, name), frames in used.items():
        filename = resolve(sequences, image)[0][name].get("Filename", "")
        if frames and not UNCOLOURED.search(name) and not UNOWNED.match(filename) and not filename.endswith("icon.png"):
            kind = "building" if (image, "make") in used else "unit"
            shares[image, name] = share = coloured(frames)
            if share < COLOUR[kind]:
                problems.append(f"{image}.{name}: {share:.0%} player colour in {filename}, needs {COLOUR[kind]:.0%}")

    checked = {kind: 0 for kind in KINDS}
    for actor in rules:
        if actor.startswith("^") or actor in ("Player", "World"):
            continue
        traits, parents = resolve(rules, actor)
        image = traits.get("RenderSprites", {}).get("Image", actor).lower()
        own = resolve(sequences, image)[0]
        for kind, (templates, required) in KINDS.items():
            if not parents & templates or "Buildable" not in traits:
                continue
            if not any(f.get("Filename", "").endswith(".png") for n, f in own.items() if n != "icon"):
                continue
            checked[kind] += 1
            for name, least in required.items():
                frames = used.get((image, name))
                if name not in own:
                    problems.append(f"{actor}: no {name} sequence")
                elif frames and len(frames[0]) < least:
                    problems.append(f"{actor}: {name} has {len(frames[0])} frame(s), needs {least}")
                elif frames and len(set(frames[0])) < 2:
                    problems.append(f"{actor}: {name} does not move, all its frames are the same")
            turreted = any(t.split("@")[0] == "WithSpriteTurret" for t in traits)
            if turreted and len(used.get((image, "turret")) or []) != 32:
                problems.append(f"{actor}: turret needs 32 facings")
            for trait, fields in traits.items():
                if trait.split("@")[0] == "Armament" and "MuzzleSequence" in fields and fields["MuzzleSequence"] not in own:
                    problems.append(f"{actor}: muzzle sequence {fields['MuzzleSequence']} is missing")

        for trait, fields in traits.items():
            if trait.split("@")[0] == "WithIdleOverlay" and "Image" in fields:
                if fields.get("Sequence") not in resolve(sequences, fields["Image"])[0]:
                    problems.append(f"{actor}: overlay {fields['Image']}.{fields.get('Sequence')} is missing")

    for line in problems:
        print(line)
    totals = ", ".join(f"{n} {kind}s" for kind, n in checked.items())
    print(f"checked {totals}, {len(used)} sequences and the player colour of {len(shares)}: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
