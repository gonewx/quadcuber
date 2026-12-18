#!/bin/sh
set -eu
if [ "$#" -ne 3 ]; then
    echo "Usage: sh verify.sh <experimental-checkout> <exact-dd9887-files> <local-repo-containing-c5835d-checkout>" >&2
    exit 2
fi
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
out=$(mktemp)
trap 'rm -f "$out"' EXIT HUP INT TERM
export OPENBLAS_NUM_THREADS=1
(cd "$here"; sha256sum -c SHA256SUMS)
python3 -B "$here/test-bridge.py"
python3 -B "$here/audit-interface.py" --repo "$1" --base "$2" --stock "$3" > "$out"
cmp "$out" "$here/interface-audit.json"
printf '%s\n' 'Named coordinate bridge verified; paired R only, no installed drive, hardware, viewer, or load.'
