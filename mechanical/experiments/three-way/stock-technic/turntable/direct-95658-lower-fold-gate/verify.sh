#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit-gate.py" --repo "$repo" | cmp - "$here/gate-frozen.json"
python -B "$here/audit-eye.py" --repo "$repo" | cmp - "$here/eye-frozen.json"
printf '%s\n' 'Both archived records reproduced byte-for-byte using only these sources and committed geometry. HOLD.'
