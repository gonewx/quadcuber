#!/bin/sh
# Run from an isolated repository root only; large generated viewer caches are not source.
set -eu
ROOT=$(pwd)
D=mechanical/experiments/three-way/stock-technic
H=$D/in-hand
T=${1:?Provide an existing absolute scratch output directory}
test -f "$H/five-x-level-shoe-band-outboard-gate.py"
test -d "$T"
if [ "${QC_NATIVE_CACHE_READY:-0}" != 1 ]; then
  QC_EXTRA_MPD="$ROOT/$D/turntable/correction/turntable-stock-integrated-study.mpd:$ROOT/$H/five-x-direct-v4.mpd:$ROOT/$H/five-x-heel-short-inspection.mpd:$ROOT/$H/five-x-level-shoe-stock-band-x96-inspection.mpd" \
    node --max-old-space-size=4096 mechanical/experiments/three-way/viewer/build-assets.cjs \
    32269.dat 3706.dat 6536.dat 15100.dat 6558.dat 42610.dat 32140.dat 87083.dat
fi
node "$H/five-x-tolerant-a.cjs" "$ROOT" > "$T/a2.json"
printf '{"parts":[]}\n' > "$T/empty.json"
QC_LEVEL_RODS_OUTBOARD=1 node "$H/five-x-level-shoe-band-platform.cjs" "$ROOT" -.4 > "$T/coupon--.4.json"
node "$H/five-x-level-shoe-compact-band.cjs" "$ROOT" "$T/empty.json" "$T/coupon--.4.json" > "$T/new--.4.json"
python -B "$H/five-x-level-shoe-compact-assemble.py" "$T/a2.json" "$T/new--.4.json" "$T/all--.4.json" --two-stops
python -B "$H/five-x-level-shoe-band-outboard-gate.py" "$T/all--.4.json" "$ROOT" --output "$T/outboard.json"
cmp "$T/outboard.json" "$H/five-x-level-shoe-stock-outboard-gate.json"
python -B "$H/five-x-level-shoe-outboard-export.py" "$T/all--.4.json" "$ROOT" --output "$T/outboard.mpd"
cmp "$T/outboard.mpd" "$H/five-x-level-shoe-stock-outboard-inspection.mpd"
node --max-old-space-size=4096 "$H/five-x-heel-native-display-check.cjs" "$T/outboard.mpd" 471 "$ROOT" > "$T/display.json"
cmp "$T/display.json" "$H/five-x-level-shoe-stock-outboard-display.json"
