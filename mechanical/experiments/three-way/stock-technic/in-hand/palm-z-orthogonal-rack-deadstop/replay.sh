#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w/source" > "$w/evidence.json"
cmp "$w/evidence.json" "$d/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Rebuilt same-commit native inputs, checked relative travel, true pickup obstruction and stock stop gaps. No actuation.'
