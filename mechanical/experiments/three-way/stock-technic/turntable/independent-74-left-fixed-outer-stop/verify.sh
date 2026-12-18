#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${QC_FROZEN:?real worktree pinned dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
test "$#" -eq 9
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$@" | cmp - "$here/witness.json"
printf '%s\n' '74 second fixed stop face can intercept negative yaw if ideally held, but actual old-foot route hits before seating. HOLD.'
