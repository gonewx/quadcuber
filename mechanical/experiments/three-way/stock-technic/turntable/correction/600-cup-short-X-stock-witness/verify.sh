#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
source=${1:?Provide the original 600 correction source directory}
: "${QC_FROZEN:?Provide the local frozen repository with the original native part objects}"
(cd "$here" && sha256sum -c SHA256SUMS)
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B "$here/audit.py" "$source" | cmp - "$here/witness.json"
printf '%s\n' 'Reproduced the original 600 cup short guides and the conditional front-then-down assembly path. HOLD.'
