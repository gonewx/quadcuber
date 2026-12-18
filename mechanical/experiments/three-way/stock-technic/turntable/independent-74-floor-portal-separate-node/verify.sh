#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${QC_FROZEN:?actual worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
test "$#" -eq 10
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$@" | cmp - "$here/witness.json"
printf '%s\n' '74 portal: separate Z48 brace avoids old shared pin, modeled entry and whole-yaw envelope pass; original two-root extraction/load gate remains HOLD.'
