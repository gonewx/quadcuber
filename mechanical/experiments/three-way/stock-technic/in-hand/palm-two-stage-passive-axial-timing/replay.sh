#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-timing.py" "$w/source" > "$w/timing.json"
cmp "$w/timing.json" "$d/timing-evidence.json"
(cd "$d" && sha256sum timing-evidence.json)
printf '%s\n' '2:1 passive axial parking separation and phase-independent native cup-wall conflict reproduced; zero hardware motion.'
