#!/bin/bash
# Recompile EZD against an existing release-20250330 engine without a NuGet restore.
set -euo pipefail
cd "$(dirname "$0")/.."
project="$PWD"
. ./mod.config

for file in VERSION bin/OpenRA.dll bin/OpenRA.Utility.dll bin/OpenRA.Game.dll bin/OpenRA.Mods.Common.dll; do
	if [[ ! -s "$ENGINE_DIRECTORY/$file" ]]; then
		echo >&2 "Missing cached engine file $ENGINE_DIRECTORY/$file. Build the engine with make on a connected machine first."
		exit 1
	fi
done
if [[ $(cat "$ENGINE_DIRECTORY/VERSION") != "$ENGINE_VERSION" ]]; then
	echo >&2 "The cached engine must be $ENGINE_VERSION."
	exit 1
fi

./tools/install-sdk.sh "$@"
cache="$project/.build"
mkdir -p "$cache/tmp" "$cache/feed"
export TMPDIR="$cache/tmp" DOTNET_CLI_HOME="$cache" DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true

. ./tools/dotnet-env.sh
ezd_select_dotnet "$project"

dotnet build OpenRA.Mods.Ezd/OpenRA.Mods.Ezd.csproj -c Release --source "$cache/feed" \
	-p:EzdUseBuiltEngine=true -p:BaseIntermediateOutputPath=obj/ezd-offline/ \
	-p:UseSharedCompilation=false --nologo
./utility.sh --test-homelands
./utility.sh --test-commander
