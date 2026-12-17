#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit.py" --repo "$repo" | cmp - "$here/witness.json"
printf '%s\n' 'Reproduced moving Z-axis end captures, both root signs, physical clearance and service geometry. No A or power-loss release.'
