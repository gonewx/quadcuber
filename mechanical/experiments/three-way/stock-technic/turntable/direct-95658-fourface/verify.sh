#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
source_checkout=${1:-.}
pin=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
object=generated/mechanical/models/support-raised.mpd
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
(cd "$here" && sha256sum -c SHA256SUMS)
if ! git -C "$source_checkout" cat-file -e "$pin:$object"; then
    printf '%s\n' 'NO pinned MPD object in this local repository; no download attempted.' >&2
    exit 2
fi
git -C "$source_checkout" show "$pin:$object" | python -B "$here/audit-fourface.py" | cmp - "$here/fourface-frozen.json"
git -C "$source_checkout" show "$pin:$object" | python -B "$here/audit-frame-slip.py" | cmp - "$here/frame-slip-frozen.json"
