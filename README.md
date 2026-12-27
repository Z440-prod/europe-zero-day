# Europe: Zero Day

A free, unofficial modern-warfare mod for [OpenRA](https://www.openra.net/). Pick one of ten
countries, build an ore economy and fight across Europe. It installs as its own game, so you
do not need OpenRA first.

**Early development build.** Expect bugs and unfinished balance. No release package has been
tried by a player yet, and nothing has been tested on Windows or macOS.

## What is in it

- Ten countries: United Kingdom, France, Germany, Italy, Spain, Poland, Ukraine, Russia,
  Turkey and Sweden, each with some units and a support power of its own.
- Two maps: **Europe** (up to ten players) and **Central Europe** (up to four).
- Drones and anti-drone defences, heavy weapons, cyber warfare and commander powers.
- A short build menu: one building per job, one Strategic Command, one Cyber Centre with one
  Cyber Shield, and at most seven support powers.
- LAN multiplayer and skirmish against computer players.

## Download

Get the newest release from the
[Releases page](https://github.com/Z440-prod/europe-zero-day/releases).
If that page has no release, there is nothing to install yet. "Source code" archives are not
installers. **Everyone who plays together needs the same release.**

| System | File | How to start |
| --- | --- | --- |
| Windows, 64-bit | `...-x64.exe` | Run the installer. It asks for administrator rights. |
| Windows, without installing | `...-x64-winportable.zip` | Extract everything into a new folder, open `EuropeZeroDay.exe`. |
| macOS 10.15 or newer, Intel or Apple silicon | `....dmg` | Drag the app into Applications and open it there. |
| Linux, x86-64 | `...-x86_64.AppImage` | `chmod +x EuropeZeroDay-*.AppImage`, then run it. |

Each release also has `SHA256SUMS-*.txt` files if you want to check your download.

### "Unknown publisher" warnings

The packages are not signed with a paid developer certificate, so your system will warn you.
Only continue if you got the file from the Releases page above.

- **Windows:** in the SmartScreen window choose **More info**, then **Run anyway**.
- **macOS:** try to open the app once, then go to **System Settings → Privacy & Security** and
  choose **Open Anyway**. If macOS only says the app is damaged, this removes the download
  flag: `xattr -dr com.apple.quarantine "/Applications/OpenRA - Europe Zero Day.app"`

## First start

The mod uses the artwork and sounds of the classic Red Alert, which are not part of the
download. When the game asks, choose **Quick Install**. It needs internet once and fetches
the freeware files from OpenRA's mirrors. If you already have them from OpenRA Red Alert,
they are reused. If you own the game, **Advanced Install** can import it instead.

## Playing with friends

1. Connect everyone to the same local network.
2. Host: **Multiplayer → Create**, untick **Advertise Online**, then **Create**. If the
   system firewall asks, allow the game on private networks.
3. Friends: open **Multiplayer** and join the host's game from the list. If it does not show
   up, use **Direct IP** with the host's local address (for example `192.168.x.x`) and the
   port (1234 unless the host changed it).
4. Pick countries and teams. With **Homeland start** ticked, each country starts at home
   when that spot is free. Mark ready, then the host starts.

To play alone, choose **Singleplayer → Skirmish** and add computer opponents.

## First match

- Deploy the MCV, then build power, barracks, refinery and war factory.
- Capture capitals, ports, banks, derricks and internet exchanges with engineers.
- The scout drone is unarmed. FPV drones need a unit or building as target. Loitering
  munitions can also hit empty ground with Ctrl + right-click.
- After radar, build a **Cyber Centre** for cyber warfare.

[Countries and units](docs/counters-modern.md) · [Drones](docs/counters.md) ·
[Heavy weapons](docs/counters-heavy.md) · [Cyber](docs/counters-cyber.md) ·
[Commander and doctrines](docs/counters-progression.md) · [Stat sheet](docs/unit-stats.md)

## Building from source

With the .NET 6 SDK, Python 3, make, curl and unzip on Linux:

```sh
make
./launch-game.sh
```

See [docs/building.md](docs/building.md) for offline builds, tests, packaging and maps.

## Map edition for normal OpenRA

If you only have OpenRA's own Red Alert (release-20250330), download `ezd-europe.oramap` or
`ezd-central-europe.oramap` from the Releases page and copy it to your OpenRA map folder:

- Windows: `%APPDATA%\OpenRA\maps\ra\release-20250330\`
- macOS: `~/Library/Application Support/OpenRA/maps/ra/release-20250330/`
- Linux: `~/.config/openra/maps/ra/release-20250330/`

Every player needs the file. Build a Country HQ in game to get that country's units and power.
It is lighter than the mod: no cyber warfare, no commander ranks or doctrines, and plainer terrain.

## Credits and licensing

The code, including adaptations of the OpenRA Mod SDK, Red Alert rules, content
installer and OpenRA tiler interfaces, is distributed under [GNU GPL v3](COPYING).
Credit goes to the OpenRA developers and contributors. Natural Earth data is public
domain. This product includes IP2Location LITE data available from
<https://lite.ip2location.com>. New models, graphics and map details are generated from the source here.
The rank, reactor, doctrine and capturable-income mechanics draw inspiration from
Generals, Combined Arms and Act of War.

This is an unofficial fan project. Electronic Arts has not endorsed or sponsored it.
Command & Conquer, Red Alert and their original content belong to their respective
rights holders. This repository contains no files from the original games. The installers
include the files that ship with OpenRA itself; the classic game files are downloaded or
imported on first start, without music or videos.
