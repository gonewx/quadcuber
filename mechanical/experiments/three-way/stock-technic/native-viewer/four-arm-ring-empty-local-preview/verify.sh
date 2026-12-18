#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-$here/../../../../../..}" && pwd)
stock=mechanical/experiments/three-way/stock-technic
assembly=${2:-$repo/$stock/four-arm/11478-relocated-ring-root}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
export OPENBLAS_NUM_THREADS=1
(cd "$here"; sha256sum -c SHA256SUMS)
python3 -B "$here/test-bind-source.py" "$assembly/OEM-relocated-ring-empty-V-stage.mpd"
python3 -B "$here/build-preview.py" --repo "$repo" --assembly "$assembly" --output "$work/ring6.html" > "$work/build.json"
node "$here/check-built.cjs" "$work/ring6.html" "$work/build.json" > "$work/cpu.json"
cmp "$here/build-audit.json" "$work/build.json"
cmp "$here/cpu-audit.json" "$work/cpu.json"
printf '%s\n' 'Exact published MPD/review and native render CPU; 6 static samples, no real browser or hardware.'
