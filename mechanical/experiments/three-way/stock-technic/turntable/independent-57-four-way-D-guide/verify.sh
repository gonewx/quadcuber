#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
dock=${1:?original independent dock source}
correction=${2:?archived correction helper path}
prior=${3:?frozen 57 raised deck witness JSON}
: "${QC_FROZEN:?set true worktree at dd9887f89cb694b91a218a5c93368be3f4a5aa34}"
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$dock" "$correction" "$prior" | cmp - "$here/witness.json"
printf '%s\n' '68-piece four-way D guide: staged empty path, ±5.30 degree native take-up; HOLD.'
