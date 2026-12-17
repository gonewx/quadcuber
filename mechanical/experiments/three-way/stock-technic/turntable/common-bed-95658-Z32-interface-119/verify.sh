#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit-interface.py" --repo "$repo" | cmp - "$here/interface.json"
printf '%s\n' 'Reproduced both clearance routes and seated signed Z stops. No loading, actuation, power loss, actual snap, or tolerance release.'
