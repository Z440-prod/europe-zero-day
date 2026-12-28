#!/usr/bin/env python3
"""A throwaway map that shows every country's construction yard and tech centre, each owned by a player of its own
colour. Usage: nation-test.py; then tools/run-test.sh zz-test-nations 90 (screenshots; the lower row is damaged)."""
import re
import shutil
from pathlib import Path

COUNTRIES = "england france germany italy spain poland ukraine russia turkey sweden".split()
COLOURS = "2F86F2 F57606 ACF218 F861A4 F2BC18 C718F2 34BA93 E01818 79CEF2 F0F0F0".split()
AT = (300, 250)
maps = Path(__file__).parent.parent / "mods" / "ezd" / "maps"
out = maps / "zz-test-nations"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(maps / "europe", out)
text = (out / "map.yaml").read_text().replace("Title: ", "Title: TEST NATIONS ")
have = (maps.parent / "rules" / "national.yaml").read_text()
players = actors = ""
box = (AT[0] - 16, AT[1] - 11, AT[0] + 17, AT[1] + 12)
# An empty field: scenery in the picture would hide the buildings.
head, scenery = text.split("\nActors:\n")
rest = scenery.split("\n\n", 1)
kept = [a for a in re.split(r"\n(?=\tActor)", rest[0]) if (at := re.search(r"Location: (\d+),(\d+)", a))
        and not (box[0] <= int(at[1]) <= box[2] and box[1] <= int(at[2]) <= box[3])]
for i, (country, colour) in enumerate(zip(COUNTRIES, COLOURS)):
    players += (f"\tPlayerReference@N{country}:\n\t\tName: N{country}\n\t\tNonCombatant: True\n\t\tFaction: {country}\n"
                f"\t\tColor: {colour}\n")
    x, y = AT[0] - 14 + i % 5 * 6, AT[1] - 9 + i // 5 * 10
    # The power plants stand off the picture.
    show = [("fact", x, y), ("eznuclear", AT[0] - 40 + i * 5, AT[1] + 28)]
    if f"\neztek{country}:" in have:
        show.append((f"eztek{country}", x, y + 5))
    for kind, ax, ay in show:
        actors += f"\tN{country}{kind}: {kind}\n\t\tOwner: N{country}\n\t\tLocation: {ax},{ay}\n"
        if i >= 5 and kind.startswith("eztek"):
            actors += "\t\tHealth: 40\n"
(out / "map.yaml").write_text(head + "\n" + players + "\nActors:\n" + actors + "\n".join(kept) + "\n\n" + rest[1])
(out / "rules.yaml").write_text(
    (out / "rules.yaml").read_text() +
    f"\tTestHarness:\n\t\tRevealAll: True\n\t\tCameraCells: {AT[0]},{AT[1]}, {AT[0]},{AT[1]}\n"
    "\t\tScreenshotTicks: 60, 90\n\t\tExitTick: 130\n")
print(out)
