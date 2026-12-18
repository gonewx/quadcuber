#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-.}" && pwd)
source="$repo/mechanical/experiments/three-way/stock-technic/four-arm/11478-crosslinked-centre-support"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
export OPENBLAS_NUM_THREADS=1
(cd "$here"; sha256sum -c SHA256SUMS)
python3 -B "$here/test-source.py" "$source/common-foot-preview.mpd"
python3 -B "$here/build-preview.py" --repo "$repo" --output "$tmp/foot.html" > "$tmp/build.json"
node "$here/check-built.cjs" "$tmp/foot.html" "$tmp/build.json" > "$tmp/cpu.json"
cmp "$here/build-audit.json" "$tmp/build.json"
cmp "$here/cpu-audit.json" "$tmp/cpu.json"
printf '%s\n' 'Common foot same-source 3 snapshots; zero legacy matches, actual Three CPU only; browser and load transfer HOLD.'
