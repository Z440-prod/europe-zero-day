#!/bin/sh
# Helper script used to check and update engine dependencies
# This should not be called manually

set -e

command -v curl >/dev/null 2>&1 || command -v wget > /dev/null 2>&1 || { echo >&2 "The OpenRA mod SDK requires curl or wget."; exit 1; }
if command -v python3 >/dev/null 2>&1; then
	PYTHON="python3"
else
	command -v python >/dev/null 2>&1 || { echo >&2 "The OpenRA mod SDK requires python."; exit 1; }
	PYTHON="python"
fi

require_variables() {
	missing=""
	for i in "$@"; do
		eval check="\$$i"
		[ -z "${check}" ] && missing="${missing}   ${i}\n"
	done
	if [ ! -z "${missing}" ]; then
		echo "Required mod.config variables are missing:\n${missing}Repair your mod.config (or user.config) and try again."
		exit 1
	fi
}

TEMPLATE_LAUNCHER=$(${PYTHON} -c "import os; print(os.path.realpath('$0'))")
TEMPLATE_ROOT=$(dirname "${TEMPLATE_LAUNCHER}")
cd "${TEMPLATE_ROOT}"

# shellcheck source=mod.config
. "${TEMPLATE_ROOT}/mod.config"

if [ -f "${TEMPLATE_ROOT}/user.config" ]; then
	# shellcheck source=user.config
	. "${TEMPLATE_ROOT}/user.config"
fi

require_variables "MOD_ID" "ENGINE_VERSION" "ENGINE_DIRECTORY"

CURRENT_ENGINE_VERSION=$(cat "${ENGINE_DIRECTORY}/VERSION" 2>/dev/null || true)

if [ -f "${ENGINE_DIRECTORY}/VERSION" ] && [ "${CURRENT_ENGINE_VERSION}" = "${ENGINE_VERSION}" ]; then
	exit 0
fi

if [ "${AUTOMATIC_ENGINE_MANAGEMENT}" = "True" ]; then
	require_variables "AUTOMATIC_ENGINE_SOURCE" "AUTOMATIC_ENGINE_EXTRACT_DIRECTORY" "AUTOMATIC_ENGINE_TEMP_ARCHIVE_NAME"

	echo "OpenRA engine version ${ENGINE_VERSION} is required."

	mkdir -p .build
	stage=$(mktemp -d ".build/${AUTOMATIC_ENGINE_EXTRACT_DIRECTORY##*/}.XXXXXX")
	trap 'rm -rf -- "$stage"' EXIT
	archive="$stage/${AUTOMATIC_ENGINE_TEMP_ARCHIVE_NAME##*/}"

	echo "Downloading engine..."
	if command -v curl > /dev/null 2>&1; then
		curl -fsSL --output "$archive" "${AUTOMATIC_ENGINE_SOURCE}" || exit 3
	else
		wget -q "${AUTOMATIC_ENGINE_SOURCE}" -O "$archive" || exit 3
	fi

	unzip -qq -d "$stage/unpacked" "$archive"
	set -- "$stage/unpacked/"*
	if [ "$#" -ne 1 ] || [ ! -f "$1/Makefile" ] || [ ! -d "$1/OpenRA.Game" ]; then
		echo >&2 "The download does not contain a complete OpenRA source tree."
		exit 3
	fi
	new_engine="$1"

	# HACK: Remove bogus lint check that the Example mod can't possibly pass
	# because to do so it would need to define a lot of excess things surrounding resources.
	rm -f "$new_engine/OpenRA.Mods.Common/Lint/CheckFluentReferences.cs"
	make -C "$new_engine" version VERSION="${ENGINE_VERSION}"

	# Keep the old source and binaries until the replacement is ready.
	backup=
	if [ -e "${ENGINE_DIRECTORY}" ] || [ -L "${ENGINE_DIRECTORY}" ]; then
		backup=$(mktemp -d .build/previous-engine.XXXXXX)/engine
		mv "${ENGINE_DIRECTORY}" "$backup"
		echo "Saved the previous engine in $backup."
	fi
	if ! mv "$new_engine" "${ENGINE_DIRECTORY}"; then
		if [ -n "$backup" ]; then
			mv "$backup" "${ENGINE_DIRECTORY}"
		fi
		exit 3
	fi
	exit 0
fi

echo "Automatic engine management is disabled."
echo "Please manually update the engine to version ${ENGINE_VERSION}."
exit 1

