#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-dock.py" "$w/source" > "$w/gear-dock.json"
cmp "$w/gear-dock.json" "$d/gear-dock-evidence.json"
(cd "$d" && sha256sum gear-dock-evidence.json)
printf '%s\n' 'Real 18938/3648b geometry and exact one-stock-gear exclusion reproduced offline; zero motions.'
