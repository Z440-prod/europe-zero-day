# Map-only edition

`ezd-europe.oramap` and `ezd-central-europe.oramap` play on stock OpenRA Red Alert (release-20250330):
copy them to `<support dir>/maps/ra/release-20250330/` (Linux: `~/.config/openra/`). The mod is the main
project; this edition is lighter.

## Rebuild

    python3 tools/mapedition/build.py    # writes dist/mapedition/
    tools/mapedition/check.sh            # lint with the stock ra mod
    python3 tools/mapedition/audit.py    # nothing buildable that the mod does not offer
    python3 tools/mapedition/smoke.py /some/scratch/dir central-europe 360 shot.png   # needs a display; also europe 420

Run `build.py` again after any change to `mods/ezd`. It needs Pillow and
`tools/mapgen/out/art/temperat.pal` (extracted by `tools/mapgen/make.sh`).

## Where things come from

Rules, weapons, sequences, texts, sprites and maps are read from `mods/ezd`. PNG sprites become SHP,
because stock RA has no PNG loader; the mod's starting armies replace RA's. `overlay/` holds what cannot be derived: the country headquarters,
drone carrier weapons, one text and the welcome message.

## Differences from the mod

- Country: chosen in game by building one Country HQ, not in the lobby. Losing it loses the bonus, units
  and power; another HQ (any country) can then be built.
- No cyber warfare (no cyber command, upgrades or cyber powers), so Sweden has no national power. Russia's
  blackout strike comes from the construction yard.
- No commander ranks or doctrines. Buildings stand in for ranks, and the commander keeps one slot:
  precision strike (radar dome), replaced by the gun run (tech centre), replaced by the elite drop
  (Strategic Command).
- Drone carriers fire guided drones that air defence cannot shoot down.
- Capitals are not tied to countries: spawns are chosen as in any RA map.
- Terrain is stock temperate: no snow, highland, marsh, urban or forest ground (and none of their bonuses).
  Forests are scattered trees, ridges are rocks, rivers are one cell of water (boats can enter them),
  roads are plain road patches.
- Computer players use RA's own base builder with added weights; the mod's build plan is C#.
