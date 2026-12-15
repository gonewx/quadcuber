#!/bin/sh
# Only from the isolated checkout root. Native geometry/caches remain independent of the original assembly.
set -eu
T=${1:?provide an existing absolute scratch directory}
H=mechanical/experiments/three-way/stock-technic/in-hand
sh "$H/five-x-level-shoe-outboard-replay.sh" "$T"
for Y in 0 .25 .8; do
    QC_LEVEL_RODS_OUTBOARD=1 node "$H/five-x-level-shoe-band-platform.cjs" "$PWD" "$Y" > "$T/coupon-$Y.json"
    node "$H/five-x-level-shoe-compact-band.cjs" "$PWD" "$T/empty.json" "$T/coupon-$Y.json" > "$T/new-$Y.json"
    python -B "$H/five-x-level-shoe-compact-assemble.py" "$T/a2.json" "$T/new-$Y.json" "$T/all-$Y.json" --two-stops
done
python -B "$H/five-x-level-shoe-near-cup-fit.py" "$T/all--.4.json" "$T/all-0.json" "$T/all-.25.json" "$T/all-.8.json" --output "$T/near-cup.json"
cmp "$T/near-cup.json" "$H/five-x-level-shoe-near-cup-fit.json"
python -B "$H/five-x-level-shoe-near-seat-24316.py" "$T/all--.4.json" "$PWD" --output "$T/near-seat.json"
cmp "$T/near-seat.json" "$H/five-x-level-shoe-near-seat-24316.json"
