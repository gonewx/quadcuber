#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit-64179.py" --repo "$repo" | cmp - "$here/correction-expected.json"
printf '%s\n' 'Independent audit reproduced: 18 wrong-direction solid overlaps; 16 directional controls. HOLD.'
