#!/bin/sh
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
stock="$repo/mechanical/experiments/three-way/stock-technic"
bridge="$stock/turntable/239-discrete-pose-bridge/build.py"
python3 -B "$here/build-guarded.py" --repo "$repo" --output "$tmp/239.html" > "$tmp/guarded-audit.json"
cmp "$here/guarded-audit.json" "$tmp/guarded-audit.json"
python3 -B "$bridge" "$stock/turntable/193-Z-following-double-stop" > "$tmp/bridge.json"
node "$here/check-bound.cjs" "$tmp/239.html" "$tmp/bridge.json" > "$tmp/cpu-audit.json"
cmp "$here/cpu-binding-audit.json" "$tmp/cpu-audit.json"
python3 -B - "$tmp/cpu-audit.json" <<'PY'
import sys,json
p=json.load(open(sys.argv[1]))
print(p['scope']+'; Three '+p['threeCPU']['revision']+'; '+str(len(p['authored']))+' authored points; '+str(p['trueMatrixSlotComparisons'])+' native CPU instance checks')
for i in (0,32,72):
    print(p['authored'][i])
print(p['negative'])
PY
