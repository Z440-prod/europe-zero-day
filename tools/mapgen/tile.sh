#!/bin/sh
# Usage: tools/mapgen/tile.sh MASK OUTPUT SEED. Builds the tiler into the playtest clone and runs it.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PLAYTEST=$(realpath "${PLAYTEST:-$HERE/../../../openra-europe-zero-day-tools/playtest}")
DOTNET8=${DOTNET8:-$HOME/.dotnet8}
export PATH="$DOTNET8:$PATH" DOTNET_ROOT="$DOTNET8" DOTNET_CLI_TELEMETRY_OPTOUT=1
MASK=$(realpath "$1"); OUT=$(realpath -m "$2")
# dotnet selects an SDK from the current directory. The mod's global.json pins .NET 6,
# whereas this build-only utility uses the playtest's .NET 8 SDK and engine assemblies.
cd "$PLAYTEST"
dotnet build -c Release "$HERE/Tiler/OpenRA.Mods.Tiler.csproj" -p:PlaytestPath="$PLAYTEST" --nologo -v q
MANIFEST="$PLAYTEST/mods/ra/mod.yaml"
grep -q OpenRA.Mods.Tiler.dll "$MANIFEST" || sed -i 's/^Assemblies:.*/&, OpenRA.Mods.Tiler.dll/' "$MANIFEST"
ENGINE_DIR="$PLAYTEST" MOD_SEARCH_PATHS="$PLAYTEST/mods" dotnet bin/OpenRA.Utility.dll ra --tile-mask "$MASK" "$OUT" "$3"
