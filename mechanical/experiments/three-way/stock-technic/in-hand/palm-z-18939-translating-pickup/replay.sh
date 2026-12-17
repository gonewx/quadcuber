#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit.py" "$w/source" > "$w/evidence.json"
cmp "$d/evidence.json" "$w/evidence.json"
(cd "$d" && sha256sum evidence.json)
printf '%s\n' 'Confirmed native 18939 translating ports, actual recessed shoulders and blocked installation; no physical acceptance.'
