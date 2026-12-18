#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${QC_FROZEN:?set true worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
test "$#" -eq 7
(cd "$here" && sha256sum -c SHA256SUMS)
for z in 52 54; do
    OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$@" --shoe-z "$z" | cmp - "$here/Z${z}-witness.json"
done
printf '%s\n' 'Same 74: ordinary Z52 interferes; Z54 disconnected local approach/return/retreat and false-release countercase. No A/no hardware; HOLD.'
