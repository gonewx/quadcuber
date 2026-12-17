#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-coax.py" "$w/source" > "$w/coax.json"
cmp "$w/coax.json" "$d/coax-evidence.json"
(cd "$d" && sha256sum coax-evidence.json)
printf '%s\n' 'Real centred clear corridor, no native torque coupling and signed stock stop/escape cases reproduced. Zero hardware moves.'
