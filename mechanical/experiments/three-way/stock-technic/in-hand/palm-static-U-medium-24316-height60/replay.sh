#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
C=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
T=mechanical/experiments/three-way/stock-technic
git -C "$1" archive "$C" \
 "$T/turntable/correction/native_check.py" \
 "$T/four-arm/axial/ldraw/32269.zip" \
 "$T/in-hand/five-ev3-medium-source.zip" \
 "$T/four-arm/wing-r8/front-reviews/mpd/R8-bare-24316-rear-stop.mpd" \
 "$T/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd" > "$w/pinned.tar"
tar -xf "$w/pinned.tar" -C "$w"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w" "$2" > "$w/evidence.json"
cmp "$w/evidence.json" "$d/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Fixed U: motor Y60 increases nominal overlap at both limits, old same-palm reaction and axial capture remain HOLD.'
