#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-thin.py" "$w/source" > "$w/thin.json"
cmp "$w/thin.json" "$d/thin-evidence.json"
(cd "$d" && sha256sum thin-evidence.json)
printf '%s\n' 'Native 6632 keyed contours, 18938 axial gap, 64179 signed reject, and true stopper-path rejects independently replayed. No motion.'
