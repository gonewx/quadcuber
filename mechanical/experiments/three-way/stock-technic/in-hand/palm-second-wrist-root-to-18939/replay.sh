#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
sh "$d/prepare-committed-source.sh" "$1" "$w/source"
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-roots.py" "$w/source" > "$w/second.json"
cmp "$w/second.json" "$d/second-root-evidence.json"
(cd "$d" && sha256sum second-root-evidence.json)
printf '%s\n' '48 signed wrist-extension and wrist-column apertures reproduced; native rod-routing collision to both old rings; no motion.'
