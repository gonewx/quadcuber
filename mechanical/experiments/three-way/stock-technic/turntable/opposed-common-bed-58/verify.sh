#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-$(git -C "$here" rev-parse --show-toplevel)}
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/audit-bed.py" --repo "$repo" | cmp - "$here/common-bed.json"
printf '%s\n' 'Reproduced conditional 58-root shared stock bed. Real D drive/loads/assembly remain HOLD.'
