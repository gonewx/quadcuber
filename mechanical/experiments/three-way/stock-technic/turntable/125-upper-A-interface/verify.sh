#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit.py" --repo "$repo" | cmp - "$here/witness.json"
printf '%s\n' 'Reproduced fixed two-pin upper constraints, real single-pivot failure, and unactuated diagonal clearance target. HOLD.'
