#!/bin/bash
# Build the mod and run its automated game checks from a fresh or cached Linux checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
. ./mod.config

cache="$PWD/.build"
mkdir -p "$cache/tmp" "$cache/logs" "$cache/config/openra"
export TMPDIR="$cache/tmp" DOTNET_CLI_HOME="$cache" DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true
export XDG_CONFIG_HOME="$cache/config" XDG_CACHE_HOME="$cache/cache"
export LIBGL_ALWAYS_SOFTWARE=1 ALSOFT_DRIVERS=null OPENRA_DISPLAY_SCALE=1
if [[ -z ${DISPLAY:-} && -z ${WAYLAND_DISPLAY:-} ]]; then
	export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-offscreen}"
fi
exec > >(tee "$cache/logs/verify.log") 2>&1

./tools/install-sdk.sh --download
. ./tools/dotnet-env.sh
ezd_select_dotnet "$PWD"

engine_cached=true
for part in OpenRA OpenRA.Game OpenRA.Mods.Common OpenRA.Mods.Cnc OpenRA.Platforms.Default OpenRA.Utility OpenRA.Server; do
	if [[ ! -s "$ENGINE_DIRECTORY/bin/$part.dll" ]]; then
		engine_cached=false
		break
	fi
done
if [[ "$engine_cached" == true && -f "$ENGINE_DIRECTORY/VERSION" &&
	$(cat "$ENGINE_DIRECTORY/VERSION") == "$ENGINE_VERSION" ]]; then
	./tools/build-offline.sh
else
	make
	./utility.sh --test-homelands
	./utility.sh --test-commander
fi

if [[ -f ra-quickinstall.zip ]]; then
	python3 tools/ci-content.py ra-quickinstall.zip
else
	python3 tools/ci-content.py
fi

# Preserve diagnostics from an earlier run without including its fixtures in map lint.
shopt -s nullglob
old_test_maps=(mods/ezd/maps/zz-test-*)
if (( ${#old_test_maps[@]} )); then
	mv -- "${old_test_maps[@]}" "$(mktemp -d "$cache/test-maps.XXXXXX")/"
fi
./utility.sh --check-yaml
python3 tools/test-runner.py
python3 tools/duel-test.py --self-test
python3 tools/duel-test.py --check-stats

python3 - <<'PYTHON'
import socket

try:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
except OSError as error:
    raise SystemExit(f"OpenRA needs a local TCP listener for match tests: {error}")
PYTHON

python3 tools/drone-test.py
python3 tools/cyber-test.py
python3 tools/duel-test.py
python3 tools/sync-test.py
for map in europe central-europe; do
	python3 tools/testmap.py "$map" 9000
	tools/run-test.sh "zz-test-$map" 900 | tee "$cache/logs/$map.log"
	grep -q '^HARNESS exit' "$cache/logs/$map.log"
	grep -q '^HARNESS bot production .*ez' "$cache/logs/$map.log"
done
echo "Europe: Zero Day automated game checks passed."
