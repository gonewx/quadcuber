#!/bin/sh
set -eu
if [ "$#" -ne 5 ]; then
    echo "Usage: sh verify.sh <experiment-worktree> <c5835d-with-exact-cache> <dd9887-checkout> <b02261-correction> <authorized-original-dock51-source>" >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
p="$1/mechanical/experiments/three-way/stock-technic"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
(cd "$here"; sha256sum -c SHA256SUMS)
python3 -B "$here/test-ref-contract.py"
python3 -B "$here/export-native-refs.py" palm --stock "$2"     --extractor "$p/in-hand/palm-64781-slide-sweep/extract.cjs"     --witness "$p/in-hand/palm-fixed-u-foot-conflict/report.json" --output "$tmp/palm.ldr" > "$tmp/palm.json"
python3 -B "$here/export-native-refs.py" table --base "$3" --correction "$4" --dock "$5"     --prior57 "$p/turntable/independent-51-raised-deck-retains-collars/witness.json"     --prior68 "$p/turntable/independent-57-four-way-D-guide/witness.json"     --xsleeves "$p/turntable/independent-68-D-two-stage-limits/witness.json"     --witness "$p/turntable/independent-68-D-keyed-Z-sleeves/witness.json" --output "$tmp/table.ldr" > "$tmp/table.json"
cmp "$here/palm-q48-reference-audit.json" "$tmp/palm.json"
cmp "$here/table74-reference-audit.json" "$tmp/table.json"
test "$(grep -c '^1 ' "$tmp/palm.ldr")" -eq 5
test "$(grep -c '^1 ' "$tmp/table.ldr")" -eq 74
! grep -REq '^[2345] ' "$tmp/"*.ldr
printf '%s\n' 'Two exact isolated HOLD references, no mesh, browser, release or motion.'
