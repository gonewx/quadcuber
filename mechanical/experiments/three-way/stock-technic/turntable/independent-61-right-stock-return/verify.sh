#!/bin/sh
# Only extract the two hash-pinned Python donors from the existing tracked archive.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-.}" && pwd)
p="$repo/mechanical/experiments/three-way/stock-technic"
: "${QC_FROZEN:?Full read-only dd9887f worktree required}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
(cd "$here"; sha256sum -c SHA256SUMS)
python3 - "$p/turntable/independent-dock/carrier51-and-94-rejection.zip" "$tmp" <<'PY'
import hashlib,sys
from pathlib import Path
from zipfile import ZipFile
expected={
'verify_bowl94.py':'5004d9de83911d1d3cc0dab3c8800ddba4a6325384282b1f5d5ac32cd40fcf17',
'dock_geometry_v2.py':'af628df3927700a65a6181f9fd44b934c0ec5710dca768c2323e2cd3ec9ff277',
}
with ZipFile(sys.argv[1]) as z:
    for name,digest in expected.items():
        raw=z.read(name); assert hashlib.sha256(raw).hexdigest()==digest,name
        (Path(sys.argv[2])/name).write_bytes(raw)
PY
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B "$here/audit.py" "$tmp" "$p/turntable/correction" \
    "$p/four-arm/B65-FB-custody-geometry/audit.py" > "$tmp/report.json"
cmp "$tmp/report.json" "$here/witness.json"
echo 'Right-only low 61 return variants: exact geometry replay, no load or physical release.'
