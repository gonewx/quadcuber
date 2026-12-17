#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-frame.py" "$w/source" > "$w/frame.json"
cmp "$w/frame.json" "$d/frame-evidence.json"
(cd "$d" && sha256sum frame-evidence.json)
printf '%s\n' 'Native real two-root fit and Z-path refutation replayed. No actuation.'
