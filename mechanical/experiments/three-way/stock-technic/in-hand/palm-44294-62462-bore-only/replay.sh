#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
C=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
M=mechanical/experiments/three-way/stock-technic/turntable/correction
git -C "$1" archive "$C" 'generated/mechanical/models/FB0-held.mpd' "$M/native_check.py" > "$w/pinned.tar"
tar -xf "$w/pinned.tar" -C "$w"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w" > "$w/evidence.json"
cmp "$w/evidence.json" "$d/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Native 62462 tube bore refutes shaft rotation with the preserved gear phases. No physical or drive acceptance.'
