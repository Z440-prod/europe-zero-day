#!/bin/sh
# Rebuild a map from scratch: make.sh [europe|central-europe|world], europe by default.
# Needs: built mod (make), RA content installed,
# the playtest clone and .NET 8 for the tiler (see README.md).
set -e
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd)

mkdir -p data out/art
for f in ne_10m_land ne_10m_minor_islands ne_10m_lakes ne_10m_lakes_europe ne_10m_rivers_lake_centerlines \
	ne_10m_rivers_europe ne_10m_geography_regions_polys; do
	[ -s "data/$f.geojson" ] || curl -sfL -o "data/$f.geojson" \
		"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$f.geojson"
done

if [ ! -s out/art/temperat.pal ] || [ ! -s out/art/snow.pal ]; then
	(cd "$ROOT" && . ./tools/dotnet-env.sh && ezd_select_dotnet "$ROOT" && ./utility.sh --extract temperat.pal snow.pal >/dev/null)
	mv "$ROOT/engine/temperat.pal" "$ROOT/engine/snow.pal" out/art/
fi

REGION=${1:-europe}
OUT=out
[ "$REGION" = europe ] || OUT=out/$REGION

python3 geo.py "$REGION"
./tile.sh "$OUT/mask.txt" "$OUT/tiles.txt" 1
# The tileset is shared by all maps; only the Europe build regenerates it.
[ "$REGION" != europe ] && [ -s "$ROOT/mods/ezd/tilesets/europe.yaml" ] || python3 tileset.py
python3 build.py "$REGION"
python3 check.py "$REGION"
