#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
b=$(realpath "$1")
export PALM_LOCATOR_MPD
PALM_LOCATOR_MPD=$(realpath "$2")
out=$(mktemp)
trap 'rm -f "$out"' EXIT HUP INT TERM
OPENBLAS_NUM_THREADS=1 python -B "$d/audit-retention.py" "$b" > "$out"
cmp "$out" "$d/evidence.json"
sha256sum "$d/evidence.json"
printf '%s\n' 'verified: two real reaction signs distinct from original shaft escape; stock 24316 fails mounted state; +Z space rays only; all four caps fixed; no layer commits'
