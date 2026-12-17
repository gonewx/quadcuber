#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
gitroot=${1:-.}
geom=${2:-$here/../direct-95658-fourface}
pin=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
obj=generated/mechanical/models/support-raised.mpd
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
test -f "$geom/mpd_geometry.py" || { echo 'Missing only the repository source loader for the earlier direct four-face study.' >&2; exit 2; }
git -C "$gitroot" cat-file -e "$pin:$obj" || { printf '%s\n' 'Missing pinned Git MPD; no download attempted.' >&2; exit 2; }
git -C "$gitroot" show "$pin:$obj" | python -B "$here/audit-ear-from-git.py" --geometry "$geom" | cmp - "$here/external-original-frozen.json"
