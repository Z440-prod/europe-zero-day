"""An empty, repeatable combat map. Keep player spawns clear of the test equipment."""
import struct


def terrain(folder, width, height):
    size = width * height
    header = struct.pack("<BHHIII", 2, width, height, 17, 0, 17 + 3 * size)
    (folder / "map.bin").write_bytes(header + struct.pack("<HB", 255, 0) * size + bytes(2 * size))


def combat_map(folder, title):
    folder.mkdir()
    terrain(folder, 176, 128)
    (folder / "rules.yaml").write_text("World:\n")
    return f"""MapFormat: 12
RequiresMod: ezd
Title: TEST {title}
Author: Europe Zero Day
Tileset: TEMPERAT
MapSize: 176,128
Bounds: 1,1,174,126
Visibility: Lobby
Categories: Conquest
Players:
	PlayerReference@Neutral:
		Name: Neutral
		OwnsWorld: True
		NonCombatant: True
		Faction: england
	PlayerReference@Creeps:
		Name: Creeps
		NonCombatant: True
		Faction: england
		Enemies: Multi0, Multi1
	PlayerReference@Multi0:
		Name: Multi0
		Playable: True
		Faction: Random
		Enemies: Creeps
	PlayerReference@Multi1:
		Name: Multi1
		Playable: True
		Faction: Random
		Enemies: Creeps
Actors:
	start0: mpspawn
		Owner: Neutral
		Location: 12,114
	start1: mpspawn
		Owner: Neutral
		Location: 164,114
Rules: rules.yaml
"""
