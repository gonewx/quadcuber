#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${QC_FROZEN:?set true worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
test "$#" -eq 5
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$@" | cmp - "$here/witness.json"
printf '%s\n' 'Two-stage 68: X guide sleeve motion, Z round sleeve rejected from first sample; HOLD.'
