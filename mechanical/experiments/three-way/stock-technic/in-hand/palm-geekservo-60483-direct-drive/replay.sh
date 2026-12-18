#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
C=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
M=mechanical/experiments/three-way/stock-technic/turntable/correction
git -C "$1" archive "$C" 'generated/mechanical/models/FB0-held.mpd' "$M/native_check.py" "$M/geekservo-fit/geekservo-interface-measurements.csv" "$M/build_geekservo_drive_coupon.py" > "$w/pinned.tar"
tar -xf "$w/pinned.tar" -C "$w"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w" > "$w/evidence.json"
cmp "$w/evidence.json" "$d/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Native 60483 stock-crank/3705 cross-profile coupon; true servo fit and axial keeper not verified.'
