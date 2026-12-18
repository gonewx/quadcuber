#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${QC_FROZEN:?actual Git worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
case "$here" in
  *short-leg-keeper) test "$#" -eq 13;;
  *fixed-leg-keeper) test "$#" -eq 12;;
  *) exit 2;;
esac
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$@" | cmp - "$here/witness.json"
printf '%s\n' '74 Z48 old-leg stop: rigid geometry replay only, no power release or load acceptance.'
