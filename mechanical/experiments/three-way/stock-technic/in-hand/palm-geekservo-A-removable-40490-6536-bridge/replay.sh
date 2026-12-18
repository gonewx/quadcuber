#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
C=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
T=mechanical/experiments/three-way/stock-technic
M=$T/turntable/correction
A=$T/four-arm/axial/ldraw
git -C "$1" archive "$C" generated/mechanical/models/FB0-held.mpd "$M/native_check.py" \
 "$M/build_geekservo_drive_coupon.py" "$M/build_geekservo_slot_study.py" "$A/55013.zip" "$A/64781.zip" "$A/94925.zip" > "$w/pinned.tar"
tar -xf "$w/pinned.tar" -C "$w"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w" > "$w/evidence.json"
cmp "$w/evidence.json" "$d/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Confirmed a separate A keeper geometry and the rigid bridge-root/rack first-strike refusal; no working fixture claim.'
