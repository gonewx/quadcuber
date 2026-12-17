#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
cam_mesh=$2
test -f "$cam_mesh"
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-dwell.py" "$w/source" "$cam_mesh" > "$w/dwell.json"
cmp "$w/dwell.json" "$d/dwell-reach-evidence.json"
(cd "$d" && sha256sum dwell-reach-evidence.json)
printf '%s\n' 'Continuous native forbidden wall bands and both OEM captured-cam reaching bounds replayed; no motion.'
