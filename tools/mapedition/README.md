# Map edition

`ezd-europe.oramap`, `ezd-central-europe.oramap` and `ezd-world.oramap` (once its map is in the mod) play on stock OpenRA Red Alert (release-20250330):
pick them in the lobby, or copy them to `<support dir>/maps/ra/release-20250330/` (Linux:
`~/.config/openra/`). Most players will not install a mod, so this is the main way to play.

## Build and test

    python3 tools/mapedition/build.py    # writes dist/mapedition/
    tools/mapedition/check.sh            # lint with the stock ra mod, as the Resource Center does
    python3 tools/mapedition/audit.py    # the map offers what the mod offers, to the right countries
    python3 tools/mapedition/smoke.py /some/scratch/dir central-europe 420   # also europe, world (540)
    python3 tools/mapedition/units.py /some/scratch/dir europe   # every unit built, moved and fired; about 25 min
    python3 tools/mapedition/sync.py /some/scratch/dir central-europe 3000   # two clients, no desync
    python3 tools/mapedition/nations.py /some/scratch/dir   # flags, tech centres, capture, with screenshots

All of them take map names and default to every map of `COUNTRIES` in `audit.py` that is in `mods/ezd/maps`,
the game tests to central-europe. `build.py` says `NOT BUILT` and why when a map, picture, text or country is
missing. The two game tests run offscreen with their own support directories. `smoke.py` covers the start-spot
countries, all the map's countries, each cyber attack with its
counters, cash per kill off and on, reusable engineers, carriers, air defence and jammers, every support power and every unit, and on maps with oceans a crossing by landing craft and by Chinook. `sync.py` needs
`bin/OpenRA.Mods.Ezd.dll` in the engine, for the load screen that readies the two clients.

Run `build.py` again after any change to `mods/ezd`. It needs Pillow and
`tools/mapgen/out/art/temperat.pal` (extracted by `tools/mapgen/make.sh`).

## Countries of a map

Nothing in the converter lists countries. A map's countries are the ones its player slots are locked to in
`map.yaml` (`Faction: usa`, `LockFaction: True`), or every selectable faction of the mod if a slot is free. The
package itself has free slots: the n-th country of `HomelandStartingLocations: Homelands` in the map's
`rules.yaml` owns the n-th start spot. Its slots are locked to "Any" in the lobby. From that list come the names, bonuses and starting tanks.
`COUNTRIES`, `POWERS`, `UNITS` and `TRANSPORTS` in `audit.py` are the check on the result.

What nobody on a map can have stays out of its package, with the pictures, weapons and sounds only it uses: units and
powers behind another country's `bonus.*`, refused to every country here, or behind a lobby option that the
map keeps locked off, such as the Chinook's `LobbyPrerequisiteCheckbox@OCEANS`. `build.py` prints the list.

To add a country, the mod needs its `Faction@` with a name text and its
`ProvidesPrerequisite` with `Factions` and `bonus.<country>`.
A computer player buys and fires only what `rules/ai.yaml` lists.

## Where things come from

Rules, weapons, sequences, texts, sprites, homelands and maps are read from `mods/ezd`. PNG sprites
become SHP, because stock RA has no PNG loader, and the mod's `ez*.wav` sounds are packed. What the mod does in C# is rebuilt:

| Mod | Map edition |
| --- | --- |
| Lobby country, homeland spawns | The start spot sets the country. Other spots and extra players get a spare country. |
| Cyber attacks and Cyber Shield | The mod's powers as stock `SpawnActorPower`s that drop a marker; Lua applies bandwidth, trace, lockdown, shield and decoy |
| Drone carriers (`LaunchDrone`) | The shot lands as a harmless mark; Lua launches the real drone, which can be shot down, jammed or hijacked |
| Computer players | Stock bot modules from `rules/ai.yaml` |

A custom C# trait that nothing here replaces stops the build. Add its replacement, then its name to `REPLACED`.

Seconds in the mod's texts are converted to the edition's speed. Starts that the mod's map joins by land must
stay joined after the terrain conversion; starts on different lands each need a beach on the same ocean.

`overlay/` holds what cannot be derived: the script, the granted conditions, the
carrier weapons and the texts that differ from the mod's.

## Pace

The map defaults to game speed "faster" (30 ms per tick instead of 40). Build time, movement, turning and
starting cash are the mod's own balance values; the map adds no speed-up of its own.

## Differences from the mod

- Country is not chosen in the lobby, and the lobby faction has no meaning.
- Cyber attacks can be aimed at unexplored ground. An attack that finds no target still uses up the
  charge (not the bandwidth). Bandwidth below the price pauses the charge. There are no linked
  networks or worm: ransomware locks the one building, and defences get no linked bonus.
- A decoy cannot be seen through by scouting.
- Stock powers reset their charge on activation. Lua rejects excess cyber orders in actor ID order before
  they can apply an effect. The charge is still consumed.
- Carriers force-firing at bare ground launch nothing.
- A takeover's stolen drones have no countdown bar.
- Terrain is stock temperate: no snow, highland, marsh, urban or forest ground, and none of their
  bonuses. Forests are trees and clumps, cities are street grids and houses, ridges are rocks, rivers
  are one cell of water with bridges (boats can enter them).

## Script cost

Europe is large, so keep `ezd.lua` cheap. Every `GetActors*` call scans all actors in the world. Each
player gets one census every 25 ticks. Local proximity triggers register carrier hits and
collect cyber markers. The actor map only refreshes
regions with position changes. Trigger regions overlap, so registration is keyed by actor ID.

Computer players need no script to build or fight. `python3 tools/bot-match.py DIR --edition map --bench`
plays them against each other in the package and prints tick times; see `docs/performance.md`.

## Two stock engine traps

An actor that `Actor.Create` makes for a player who is short of power stays `disabled` until that
player's power state next changes, even if a power plant made in the same tick ends the shortage. The
smoke test makes power first.

The other one:

Once a Lua script holds a player object, the engine throws if that player produces an actor that has no
`Buildable` (release-20250330, `ClassicProductionQueueProperties`). Units made only by support powers
therefore get an unbuildable `Buildable` in the package. Keep that in mind when adding scripted
production.
