#!/bin/sh
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 -B "$here/build-preview.py" --repo "$repo" --output "$tmp/local.html" > "$tmp/build-audit.json"
cmp "$here/build-audit.json" "$tmp/build-audit.json"
node "$here/check-built.cjs" "$tmp/local.html" "$tmp/build-audit.json" "$tmp/inline.js" > "$tmp/cpu-audit.json"
cmp "$here/cpu-audit.json" "$tmp/cpu-audit.json"
node --check "$tmp/inline.js"
python3 -B - "$tmp/cpu-audit.json" <<'PY'
import json,sys
a=json.load(open(sys.argv[1]))
print(a['setting']+'; Three '+a['THREE']+'; CPU-matrix checks '+str(a['actualCPUPartMatrixChecks']))
print('Clip:',len(a['frames']),'frozen stock steps; no browser, WebGL or hardware.')
print(a['checkpoints'])
PY
