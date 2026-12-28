# Building, testing and packaging

For players, see the [README](../README.md).

## Build from source

On Linux, use the .NET 6 SDK (6.0.428), Python 3, make, curl and unzip.
The [OpenRA Mod SDK](https://github.com/OpenRA/OpenRAModSDK) fetches the pinned
`release-20250330` engine. The included artwork and maps are ready to load.

```sh
export PATH="$HOME/.dotnet:$PATH"
make
./launch-game.sh
```

### Build against an existing engine while offline

If `engine/bin` already contains the pinned OpenRA build, run
`tools/build-offline.sh`. This recompiles the mod against the cached engine DLLs
and runs its homeland checks without contacting NuGet.

The script uses an installed .NET 6 SDK or installs Microsoft's Linux x64
SDK from a verified `dotnet-sdk-6.0.428-linux-x64.tar.gz` in the project directory.
You can pass the archive path as the first argument or set `EZD_DOTNET_ROOT` to an
installed SDK directory. The source launchers automatically use the local SDK.
The SDK archive is available in the [.NET 6.0.36 release notes](https://github.com/dotnet/core/blob/main/release-notes/6.0/6.0.36/6.0.36.md).

## Verification

On a connected Linux x64 build machine, `tools/verify-game.sh` runs the automated
build and game checks without prompting. It obtains the verified .NET SDK if needed,
compiles the mod, imports the classic game files into an isolated profile, checks both
maps, runs the combat and sync tests, and plays both AI matches. It needs Python 3, make,
curl, unzip, Mesa, SDL, OpenAL, and working loopback networking. Build and match logs
are saved under `.build/logs`. GitHub Actions uses this command too.

Run the following after first launch and content installation. Game tests open windows.
Use a separate desktop or Xvfb on Linux to avoid focus changes.

On Linux with SDL's offscreen driver and Mesa, automated checks can also run without an
X server. To use a disposable profile with a local OpenRA Quick Install archive, run
these commands from the project directory before running the checks below.

```sh
export XDG_CONFIG_HOME="$PWD/.build/config"
export XDG_CACHE_HOME="$PWD/.build/cache"
export SDL_VIDEODRIVER=offscreen LIBGL_ALWAYS_SOFTWARE=1 ALSOFT_DRIVERS=null OPENRA_DISPLAY_SCALE=1
python3 tools/ci-content.py ra-quickinstall.zip
```

```sh
./utility.sh --check-yaml
./utility.sh --test-homelands
python3 tools/test-runner.py
python3 tools/duel-test.py --check-stats
python3 tools/duel-test.py --self-test
python3 tools/drone-test.py
python3 tools/cyber-test.py
python3 tools/duel-test.py
python3 tools/sync-test.py
python3 tools/ocean-test.py .build/ocean
for map in europe central-europe world; do
    python3 tools/testmap.py "$map" 9000
    tools/run-test.sh "zz-test-$map" 900
done
```

The duel self-test uses synthetic results. Live duels compare mirrored equal-cost peers
with a provisional 25 percentage-point remaining-health limit. The sync probe uses two
clients and a password-protected, unadvertised server listening on all interfaces. It
checks both players' drone attacks, a cruise strike, DDoS and 18 world hashes.

The automated drone suite sends clicks through the game's mouse targeter. To try the
same cases from a window, run `python3 tools/drone-test.py --manual group-unit`.
Replace the case with each combination of `single` or `group` and `unit`, `building` or `ground`.
Select the drones on the left. Right-click the target or Ctrl-right-click empty grass for
ground. Each drone must receive the order and fire. Before releasing, test the full build
menu, all units and powers in the game window and inspect the match screenshots.

The [packaging workflow](../.github/workflows/packages.yml) runs on pushes to `main`
and manual requests. It validates the mod, runs matches under Xvfb, builds packages on
Linux and macOS runners and checks the extracted files. Test the resulting artifacts and first
launch on Windows and macOS before tagging. Pushing a `release-YYYYMMDD` tag repeats
the checks and publishes all packages together after every platform passes.

## Rebuilding content

Geography uses [Natural Earth](https://www.naturalearthdata.com/) and the
[OpenRA map format](https://www.openra.net/book/modding/map-making/format.html).
The maps use a flat terrain grid. Cliffs and passes represent elevation.
Run `tools/mapgen/make.sh` with `europe` first, then with `central-europe` and `world`, with
Pillow, installed classic content and a build-only OpenRA playtest checkout in
`../openra-europe-zero-day-tools/playtest`. The tiler needs .NET 8 in `~/.dotnet8`
and registers its utility command in that separate checkout.

To rebuild the three approved models, set `BLENDER` to a headless Blender binary and
run `python3 tools/art/build.py all`. Then run `python3 tools/art/production.py` for
the remaining meshes, animation sheets and cameos. This CPU renderer needs a C
compiler and Pillow. Both renderers use a local palette in
`tools/mapgen/out/art/temperat.pal`, extracted by the map build. Run
`python3 tools/art/branding.py` for the launcher graphics.

Add `--no-cameos` to either script to leave the icons alone. Soldiers
(`tools/art/infantry.py`) and the small effects (`tools/art/motion.py`: rotors,
wakes, dust, wrecks, exhaust glow) are drawn in Python and need only Pillow. Run
`python3 tools/art/sequences.py` after changing a model's animation states.

At least 30% of the opaque pixels of every unit, and 15% of every building, must take the
player's colour. Paints made with `coat=` (hulls, wings, decks, roofs) are tinted wherever
they face up and keep the service paint on their sides; soldiers wear tinted uniforms. Check
with `python3 tools/art/check_anim.py`. For a look in the game, run
`python3 tools/art/colour_scene.py` and `tools/run-test.sh zz-test-colours`.
