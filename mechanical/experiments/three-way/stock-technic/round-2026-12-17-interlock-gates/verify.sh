#!/bin/sh
# Re-run the applicable same-repo geometry, and check the other immutable records as records.
set -eu
test "$#" -eq 1 || { printf '%s\n' 'usage: sh verify.sh LOCAL_DD9887_GIT_WORKTREE_OR_ARCHIVE' >&2; exit 2; }
base=$(CDPATH='' cd -- "$1" && pwd)
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cd "$here"
sha256sum -c SHA256SUMS
export QC_979_REPO="$base"
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v test_records
