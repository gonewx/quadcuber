#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
test -f "$2"
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-park.py" "$w/source" "$2" > "$w/park.json"
cmp "$w/park.json" "$d/park-evidence.json"
(cd "$d" && sha256sum park-evidence.json)
printf '%s\n' 'True innermost-contact bracket, all-angle outboard corridor, and same-boundary return proof reproduced; zero actuation.'
