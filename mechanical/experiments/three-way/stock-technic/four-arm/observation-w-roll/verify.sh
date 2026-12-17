#!/bin/sh
# Rebuild source-only numerical result. Doesn't acquire metadata, activate hardware, or change source.
set -eu
[ "$#" -eq 1 ] || { printf '%s\n' 'usage: sh verify.sh LOCAL_DD9887_ARCHIVE_OR_WORKTREE' >&2; exit 2; }
src=$(CDPATH='' cd -- "$1" && pwd)
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cd "$here"
sha256sum -c SHA256SUMS
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT HUP INT TERM
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 -B observe.py --repo "$src" --check-inputs-only
python3 -B observe.py --repo "$src" > "$tmp"
cmp "$tmp" observation.json
echo '112 recorded nominal CAD rays and pure W/U algebra reproduced byte-for-byte; no physical/calibration pass.'
