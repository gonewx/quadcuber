#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-relay.py" "$w/source" > "$w/relay.json"
cmp "$w/relay.json" "$d/relay-evidence.json"
(cd "$d" && sha256sum relay-evidence.json)
printf '%s\n' 'Independently replayed the true headed-axle shortfall and original Z end-window geometry. No actuation.'
