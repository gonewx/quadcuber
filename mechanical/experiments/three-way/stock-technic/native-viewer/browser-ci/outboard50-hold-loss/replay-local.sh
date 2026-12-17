#!/bin/sh
set -eu
H=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if [ "$#" -ne 6 ]; then
  echo "usage: $0 <exact 542ecc base HTML> <exact red refs-only MPD> <exact numeric proof JSON> <pinned existing parser dir> <existing acceptance JSON> <pinned existing renderer test harness>" >&2
  exit 2
fi
BASE=$1; REF=$2; PROOF=$3; PARSER=$4; INDEX=$5; HARNESS=$6
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT HUP INT TERM
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
python -B "$H/build-patch.py" --base "$BASE" --output "$W/default.html"
cmp "$BASE" "$W/default.html"
build(){
  python -B "$H/build-patch.py" --base "$1" --enable-local-hold-loss --reference "$2" --proof "$3" --parser-dir "$4" --output "$5"
}
build "$BASE" "$REF" "$PROOF" "$PARSER" "$W/opt-in.html"
build "$BASE" "$REF" "$PROOF" "$PARSER" "$W/reproduced.html"
cmp "$W/opt-in.html" "$W/reproduced.html"
reject() {
  error=$1; shift
  if "$@" >"$W/rejected.log" 2>&1; then
    echo 'unexpectedly accepted invalid/disabled source' >&2; return 1
  fi
  grep -F "$error" "$W/rejected.log" >/dev/null
  test ! -e "$W/rejected.html"
}
reject 'opt-in required' python -B "$H/build-patch.py" --base "$BASE" --reference "$REF" --output "$W/rejected.html"
cp "$REF" "$W/misnamed.mpd"
reject 'unexpected input basename' build "$BASE" "$W/misnamed.mpd" "$PROOF" "$PARSER" "$W/rejected.html"
mkdir "$W/wrong" "$W/parser"
cp "$REF" "$W/wrong/$(basename "$REF")"; printf '0 unwanted extra line\n' >> "$W/wrong/$(basename "$REF")"
reject 'wrong source SHA-256:' build "$BASE" "$W/wrong/$(basename "$REF")" "$PROOF" "$PARSER" "$W/rejected.html"
cp "$PROOF" "$W/wrong/$(basename "$PROOF")"; printf ' ' >> "$W/wrong/$(basename "$PROOF")"
reject 'wrong source SHA-256:' build "$BASE" "$REF" "$W/wrong/$(basename "$PROOF")" "$PARSER" "$W/rejected.html"
cp "$PARSER/build.py" "$W/parser/build.py"; cp "$PARSER/native_geometry.py" "$W/parser/native_geometry.py"
printf '# wrong parser revision\n' >> "$W/parser/native_geometry.py"
reject 'wrong source SHA-256: native_geometry.py' build "$BASE" "$REF" "$PROOF" "$W/parser" "$W/rejected.html"
cp "$BASE" "$W/wrong/base.html"; printf ' ' >> "$W/wrong/base.html"
reject 'wrong source SHA-256: base.html' build "$W/wrong/base.html" "$REF" "$PROOF" "$PARSER" "$W/rejected.html"
for mode in valid wrong-root bad-asset bad-block bad-index no-digest; do
  node "$H/test-viewer.cjs" "$BASE" "$W/opt-in.html" "$INDEX" "$HARNESS" "$mode"
done
echo 'Verified: byte-exact default; deterministic opt-in; six build refusals; six local runtime variants; no pages retained.'
