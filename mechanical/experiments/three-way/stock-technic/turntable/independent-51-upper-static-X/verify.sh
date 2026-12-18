#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
dock=${1:?original independent-dock source path}
correction=${2:?archived correction helper path}
: "${QC_FROZEN:?set to true worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$dock" "$correction" | cmp - "$here/witness.json"
printf '%s\n' '83-piece same-51 upper X walls: nominal return fragments, zero admission margin; HOLD.'
