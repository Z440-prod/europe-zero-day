#!/bin/sh
# Usage: tools/run-test.sh MAPDIR-NAME [seconds]. Starts a map unattended and prints harness output.
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.dotnet:$PATH" DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}" DOTNET_CLI_TELEMETRY_OPTOUT=1
HASH_OUTPUT=$(./utility.sh --map-hash "$PWD/mods/ezd/maps/$1") || { echo "$HASH_OUTPUT" >&2; exit 1; }
UID_=$(printf '%s\n' "$HASH_OUTPUT" | tail -1)
echo "$UID_" | grep -qE "^[0-9a-f]{40}$" || { echo "no map hash"; exit 1; }
REAL_SUPPORT="${XDG_CONFIG_HOME:-$HOME/.config}/openra"
SUPPORT="$REAL_SUPPORT"
# EZD_SUPPORT_ROOT gives every test map its own logs and settings, so tests can run side by side.
if [ -n "$EZD_SUPPORT_ROOT" ]; then
	SUPPORT="$EZD_SUPPORT_ROOT/$1"
	mkdir -p "$SUPPORT" || exit 1
	[ -e "$SUPPORT/Content" ] || ln -s "$REAL_SUPPORT/Content" "$SUPPORT/Content"
fi
LOGS="$SUPPORT/Logs"
TEMP_DIR="${TMPDIR:-$PWD/.build/tmp}"
mkdir -p "$TEMP_DIR" || exit 1
OUTPUT=$(mktemp "$TEMP_DIR/ezd-test.XXXXXX") || exit 1
START="$OUTPUT.start"
touch "$START" || { rm -f "$OUTPUT"; exit 1; }
trap 'rm -f "$OUTPUT" "$START"' EXIT
timeout "${2:-400}" ./launch-game.sh "Launch.Map=$UID_" ${EZD_SUPPORT_ROOT:+"Engine.SupportDir=$SUPPORT"} Graphics.Mode=Windowed Graphics.WindowedSize=${EZD_WINDOW:-1600,900} Sound.Mute=True Game.ViewportEdgeScroll=False Game.FetchNews=False Debug.CheckVersion=False Debug.SendSystemInformation=False $EZD_ARGS >"$OUTPUT" 2>&1
STATUS=$?
cat "$OUTPUT"
for LOG in "$LOGS"/exception*.log; do
	if [ -f "$LOG" ] && [ "$LOG" -nt "$START" ]; then
		cat "$LOG"
		STATUS=1
	fi
done
exit "$STATUS"
