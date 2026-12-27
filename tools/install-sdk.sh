#!/bin/bash
# Use a .NET 6 SDK, or install the pinned Linux x64 archive into .build/dotnet.
set -euo pipefail
cd "$(dirname "$0")/.."
project="$PWD"
cache="$project/.build"
mkdir -p "$cache/tmp"
export TMPDIR="$cache/tmp" DOTNET_CLI_HOME="$cache" DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true

. ./tools/dotnet-env.sh
ezd_select_dotnet "$project"
if dotnet --version 2>/dev/null | grep -Eq '^6\.0\.[0-9]+$'; then
	exit 0
fi

download=false
if [[ ${1:-} == --download ]]; then
	download=true
	shift
fi
file=dotnet-sdk-6.0.428-linux-x64.tar.gz
archive=${1:-"$project/$file"}
if [[ ! -f "$archive" && $# == 0 && -f "$cache/$file" ]]; then
	archive="$cache/$file"
fi
if [[ ! -f "$archive" && "$download" == false ]]; then
	echo >&2 "A .NET 6 SDK or the archive $archive is required."
	exit 1
fi
if [[ "$(uname -s)-$(uname -m)" != Linux-x86_64 ]]; then
	echo >&2 "The automatic SDK installer is for Linux x64. Use the installed SDK for this machine."
	exit 1
fi
stage=$(mktemp -d "$cache/sdk.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT

expected=04395f991ab50e4755ce1ae53e23592a7420b71b82160883bae3194dd1dfd5dcaed78743e4e0b4dd51ea43c49ec84b5643630707b3854f1471265dc98490d2f9
sdk_verified() {
	printf '%s  %s\n' "$expected" "$1" | sha512sum --check --status
}

if [[ ! -f "$archive" ]]; then
	echo "Downloading Microsoft's .NET SDK 6.0.428."
	mirrors=(
		"https://dotnetcli.blob.core.windows.net/dotnet/Sdk/6.0.428/$file"
		"https://builds.dotnet.microsoft.com/dotnet/Sdk/6.0.428/$file"
		"https://download.visualstudio.microsoft.com/download/pr/35b1b4d1-b8f4-4b5c-9ddf-e64a846ee50b/93cc198f1c48fe5c4853bd937226f570/$file"
	)
	for url in "${mirrors[@]}"; do
		if curl -fsSL --proto '=https' --connect-timeout 10 --max-time 300 --output "$stage/$file" "$url" &&
			sdk_verified "$stage/$file"; then
			mv "$stage/$file" "$cache/$file"
			archive="$cache/$file"
			break
		fi
	done
	if [[ ! -f "$archive" ]]; then
		echo >&2 "None of Microsoft's SDK mirrors returned a verified archive."
		exit 1
	fi
fi
if ! sdk_verified "$archive"; then
	echo >&2 "The archive does not match Microsoft's .NET SDK 6.0.428 SHA-512 checksum: $archive"
	exit 1
fi

mkdir "$stage/dotnet"
tar -xzf "$archive" -C "$stage/dotnet"
[[ "$("$stage/dotnet/dotnet" --version)" == 6.0.428 ]]
backup=
if [[ -e "$cache/dotnet" || -L "$cache/dotnet" ]]; then
	backup=$(mktemp -d "$cache/previous-sdk.XXXXXX")/dotnet
	mv -T "$cache/dotnet" "$backup"
	echo "Saved the previous SDK in $backup."
fi
if ! mv -T "$stage/dotnet" "$cache/dotnet"; then
	if [[ -n "$backup" ]]; then
		mv -T "$backup" "$cache/dotnet"
	fi
	exit 1
fi
echo "Installed .NET SDK 6.0.428 in $cache/dotnet."
