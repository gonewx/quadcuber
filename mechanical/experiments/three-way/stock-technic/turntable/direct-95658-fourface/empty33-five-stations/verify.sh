#!/bin/sh
# Does not build a viewer, retain models or resolve remote Git objects.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-.}" && pwd)
source="$repo/mechanical/experiments/three-way/stock-technic/turntable/direct-95658-fourface"
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL='' GIT_TERMINAL_PROMPT=0
(cd "$here" && sha256sum -c SHA256SUMS)
w=$(mktemp -d)
trap 'rm -rf -- "$w"' EXIT
python -B "$here/trial.py" --repo "$repo" --published-refs "$source/empty33-refs" --published-helpers "$source" > "$w/current.json"
cmp "$w/current.json" "$here/actual-five-source.json"
QC33_GIT="$repo" QC33_REFS="$source/empty33-refs" QC33_HELPERS="$source" python -B "$here/test_trial.py"
printf '%s\n' 'Byte-exact empty coupon audit; no D action, browser, hardware or complete-group pass.'
