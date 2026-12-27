#!/bin/sh
# Common OpenRA Mod SDK packaging helpers. Run in subshells to preserve the SDK variables.
install_mod_assemblies() (
	set -e
	cd "$1"
	dotnet publish OpenRA.Mods.Ezd/OpenRA.Mods.Ezd.csproj -c Release -p:TargetPlatform="$3" \
		-r "$3" -p:PublishDir="$2" --self-contained true
	test -s "$2/OpenRA.Mods.Ezd.dll"
)

install_mod_data() (
	set -e
	python3 - "$1/mods" "$2/mods" <<'PY'
from pathlib import Path
import shutil
import sys

source, dest = map(Path, sys.argv[1:])
for mod in ("ezd", "ezd-content"):
    shutil.copytree(source/mod, dest/mod, ignore=shutil.ignore_patterns("zz-test-*"))
for path in ("common/metrics.yaml", "common-content/content.yaml", "ra/mod.yaml",
             "ra-content/installer/downloads.yaml", "ezd/mod.yaml", "ezd-content/mod.yaml"):
    if not (dest/path).is_file():
        raise SystemExit(f"Missing mod data at {path}")
PY
	# Local checkouts may hold owner-only files (restrictive umask); packaged game data must be readable by everyone.
	chmod -R u+rwX,go+rX,go-w "$2/mods/ezd" "$2/mods/ezd-content"
)
