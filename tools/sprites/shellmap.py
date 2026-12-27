#!/usr/bin/env python3
"""Build the main menu battle from a piece of the mod's Central Europe map."""
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "mods" / "ezd" / "maps" / "central-europe"
OUT = ROOT / "mods" / "ezd" / "maps" / "europe-shellmap"
X0, Y0, W, H = 56, 12, 96, 80
CLEAR = 255


def build():
    data = (SRC / "map.bin").read_bytes()
    version, width, height, tiles, _, resources = struct.unpack("<BHHIII", data[:17])
    cell = lambda x, y: x * height + y

    def crop(offset, size):
        return b"".join(data[offset + cell(x, y) * size: offset + cell(x, y) * size + size]
                        for x in range(X0, X0 + W) for y in range(Y0, Y0 + H))

    header = struct.pack("<BHHIII", version, W, H, 17, 0, 17 + 3 * W * H)

    source = (SRC / "map.yaml").read_text()
    actors, taken = [], set()
    for kind, owner, x, y in re.findall(r"\t\w+: (\S+)\n\t\tOwner: (\w+)\n\t\tLocation: (\d+),(\d+)", source):
        x, y = int(x) - X0, int(y) - Y0
        if kind != "mpspawn" and 2 <= x < W - 4 and 2 <= y < H - 4:
            actors.append((kind, "Neutral", x, y))
            taken |= {(x + i, y + j) for i in range(-1, 4) for j in range(-1, 4)}

    def open_ground(x, y):
        """A free 3x3 clear patch as close as possible to the wanted cell."""
        for dx, dy in sorted(((i, j) for i in range(-16, 17) for j in range(-16, 17)), key=lambda d: d[0] ** 2 + d[1] ** 2):
            area = [(x + dx + i, y + dy + j) for i in range(-1, 2) for j in range(-1, 2)]
            if all(1 < a < W - 2 and 1 < b < H - 2 and (a, b) not in taken
                   and struct.unpack_from("<H", data, tiles + cell(a + X0, b + Y0) * 3)[0] == CLEAR for a, b in area):
                taken.update(area)
                return x + dx, y + dy
        raise SystemExit(f"no open ground near {x},{y}")

    centre = (W // 2 - 6, H // 2)
    spots = {"Battle": open_ground(*centre),
             "West1": open_ground(centre[0] - 18, centre[1] - 9), "West2": open_ground(centre[0] - 18, centre[1] + 9),
             "East1": open_ground(centre[0] + 18, centre[1] - 9), "East2": open_ground(centre[0] + 18, centre[1] + 9)}
    for name, (x, y) in spots.items():
        actors.append(("waypoint", "Neutral", x, y))
    names = list(spots)

    OUT.mkdir(exist_ok=True)
    (OUT / "map.bin").write_bytes(header + crop(tiles, 3) + crop(resources, 2))
    lines = ["MapFormat: 12", "", "RequiresMod: ezd", "", "Title: Europe Shellmap", "", "Author: Europe Zero Day", "",
             "Tileset: TEMPERAT", "", f"MapSize: {W},{H}", "", f"Bounds: 1,1,{W - 2},{H - 2}", "",
             "Visibility: Shellmap", "", "Categories: Shellmap", "", "Players:",
             "\tPlayerReference@Neutral:", "\t\tName: Neutral", "\t\tOwnsWorld: True", "\t\tNonCombatant: True", "\t\tFaction: england",
             "\tPlayerReference@Creeps:", "\t\tName: Creeps", "\t\tNonCombatant: True", "\t\tFaction: england"]
    for name, faction, colour, enemy in (("West", "germany", "2F86F2", "East"), ("East", "russia", "F50606", "West")):
        lines += [f"\tPlayerReference@{name}:", f"\t\tName: {name}", f"\t\tFaction: {faction}", f"\t\tColor: {colour}",
                  f"\t\tEnemies: {enemy}"]
    lines += ["", "Actors:"]
    waypoint = 0
    for i, (kind, owner, x, y) in enumerate(actors):
        name = f"Actor{i}"
        if kind == "waypoint":
            name, waypoint = names[waypoint], waypoint + 1
        lines += [f"\t{name}: {kind}", f"\t\tOwner: {owner}", f"\t\tLocation: {x},{y}"]
    lines += ["", "Rules: rules.yaml", "", "FluentMessages: names.ftl", ""]
    (OUT / "map.yaml").write_text("\n".join(lines))
    shutil.copy(SRC / "names.ftl", OUT / "names.ftl")
    landmarks = (SRC / "rules.yaml").read_text().split("\nWorld:")[0].rstrip()
    (OUT / "rules.yaml").write_text("""Player:
	-ConquestVictoryConditions:
	LobbyPrerequisiteCheckbox@GLOBALBOUNTY:
		Enabled: False
		Locked: True

World:
	-CrateSpawner:
	-SpawnStartingUnits:
	-HomelandStartingLocations:
	-StartGameNotification:
	MusicPlaylist:
		BackgroundMusic: intro
		AllowMuteBackgroundMusic: true
		DisableWorldSounds: true
	LuaScript:
		Scripts: shellmap.lua

""" + landmarks + "\n")


if __name__ == "__main__":
    build()
