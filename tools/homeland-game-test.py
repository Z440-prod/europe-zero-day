#!/usr/bin/env python3
"""Make a test map where the local player (who is 'Random') must become Sweden and start on spawn 4."""
import re
import shutil
from pathlib import Path

maps = Path(__file__).parent.parent / "mods" / "ezd" / "maps"
out = maps / "zz-test-homeland"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(maps / "europe", out)
text = (out / "map.yaml").read_text().replace("Title: ", "Title: TEST ")
(out / "map.yaml").write_text(text)
# Keep the map's own rules (its landmarks) and change only what the check needs.
rules = (out / "rules.yaml").read_text().rstrip("\n")
rules, changed = re.subn(r"Homelands: .*", "Homelands: england, france, germany, Random", rules)
assert changed == 1 and rules.split("\n")[-3] == "World:", "expected World: to end the map rules"
(out / "rules.yaml").write_text(
    rules + "\n\tTestHarness:\n\t\tDeployTick: 25\n\t\tScreenshotTicks: 250\n\t\tExitTick: 350\n"
    "^BaseWorld:\n\tFaction@random:\n\t\tRandomFactionMembers: sweden\n")
