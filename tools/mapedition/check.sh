#!/bin/sh
# Lint the packages with the stock Red Alert mod (not ezd). Usage: check.sh [MAP ...]
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
export PATH="$HOME/.dotnet:$PATH" DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}" DOTNET_CLI_TELEMETRY_OPTOUT=1
[ $# -gt 0 ] || set -- europe central-europe
for name; do
	echo "== $name"
	"$ROOT/engine/utility.sh" ra --check-yaml "$ROOT/dist/mapedition/ezd-$name.oramap"
done
