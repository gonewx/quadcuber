#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-axis-choice.py" "$w/source" > "$w/axis-choice.json"
cmp "$w/axis-choice.json" "$d/axis-choice-evidence.json"
(cd "$d" && sha256sum axis-choice-evidence.json)
printf '%s\n' 'A: both signed cap witnesses; B: both signed existing guides retained and direct rigid stock relocation rejected. No motion or layer committed.'
