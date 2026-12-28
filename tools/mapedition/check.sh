#!/bin/sh
# Lint the packages with the stock Red Alert mod (not ezd). Usage: check.sh [MAP ...]   (default: all in the mod)
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
export PATH="$HOME/.dotnet:$PATH" DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}" DOTNET_CLI_TELEMETRY_OPTOUT=1
[ $# -gt 0 ] || set -- $(cd "$ROOT/tools/mapedition" && python3 -c "import audit; print(*audit.maps())")
for name; do
	echo "== $name"
	[ -f "$ROOT/dist/mapedition/ezd-$name.oramap" ] || { echo "No package: run tools/mapedition/build.py $name first" >&2; exit 1; }
	"$ROOT/engine/utility.sh" ra --check-yaml "$ROOT/dist/mapedition/ezd-$name.oramap"
done
