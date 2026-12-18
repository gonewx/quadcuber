#!/bin/sh
# Local wrapper for existing audited builders; no install, network, Git mutation, or browser.
set -eu
umask 077
if [ "$#" -ne 2 ]; then
    echo 'Usage: sh verify-four-previews-linux.sh <experimental-repo> <new-local-output>' >&2
    exit 2
fi
fail() {
    printf 'HOLD: %s\n' "$*" >&2
    exit 3
}
for bin in git python3 node tar sha256sum mktemp cmp mv; do
    command -v "$bin" >/dev/null 2>&1 || fail "MISSING_TOOL $bin"
done
test ! -e "$2" && test ! -L "$2" || fail OUTPUT_EXISTS
repo=$(CDPATH='' cd -- "$1" && pwd) || fail REPOSITORY_NOT_FOUND
parent=$(CDPATH='' cd -- "$(dirname -- "$2")" && pwd) || fail OUTPUT_PARENT_NOT_FOUND
dest="$parent/$(basename -- "$2")"
export GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL='' GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_OPTIONAL_LOCKS=0
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
base=dd9887f89cb694b91a218a5c93368be3f4a5aa34
stock=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
for ref in "$base" "$stock"; do
    git -C "$repo" cat-file -e "$ref^{commit}" 2>/dev/null || fail "MISSING_HISTORY $ref"
done
python3 -B -c 'import numpy' || fail 'MISSING_TOOL Python/NumPy'
node -e "if (Number(process.versions.node.split('.')[0])<18)process.exit(1)" || fail 'MISSING_TOOL Node >=18'
stocktree="$repo/mechanical/experiments/three-way/stock-technic"
viewer="$stocktree/native-viewer"
ring="$stocktree/four-arm/11478-relocated-ring-root"
bridge="$stocktree/four-arm/11478-ring6-u96-interface-audit"
for path in "$viewer/three-local-previews/build-all.sh"     "$viewer/four-arm-11478-local-preview/verify.sh" "$viewer/orthogonal239-bound-preview/verify.sh"     "$viewer/palm-16-24-drive-local-preview/verify.sh" "$viewer/four-arm-ring-empty-local-preview/verify.sh"     "$ring/OEM-relocated-ring-empty-V-stage.mpd" "$bridge/verify.sh"; do
    test -f "$path" || fail "MISSING_WORKTREE_INPUT ${path#"$repo"/}"
done
scratch=$(mktemp -d "$parent/.quadcuber-local-review.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT HUP INT TERM
mkdir "$scratch/dd9887"
git -C "$repo" archive -o "$scratch/base.tar" "$base" mechanical/candidate.py mechanical/inputs mechanical/parts ||
    fail 'MISSING_HISTORY dd9887 worktree bytes'
tar -xf "$scratch/base.tar" -C "$scratch/dd9887"
rm -f "$scratch/base.tar"
if ! sh "$viewer/three-local-previews/build-all.sh" "$repo" "$scratch/out"; then fail THREE_PAGE_BUILD; fi
out="$scratch/out"
for suite in four-arm-11478-local-preview orthogonal239-bound-preview palm-16-24-drive-local-preview four-arm-ring-empty-local-preview; do
    if ! sh "$viewer/$suite/verify.sh" "$repo" > "$out/$suite.cpu.log" 2>&1; then
        cat "$out/$suite.cpu.log" >&2
        fail "CPU_REPLAY_FAILED $suite"
    fi
    printf '%s\n' "CPU_OK $suite"
done
python3 -B "$viewer/four-arm-ring-empty-local-preview/build-preview.py" --repo "$repo" --assembly "$ring"     --output "$out/11478-four-wing-empty-HOLD.html" > "$out/four-wing-build.json" || fail FOUR_WING_BUILD
if ! sh "$bridge/verify.sh" "$repo" "$scratch/dd9887" "$repo" > "$out/ring6-u96.local-CAD.log" 2>&1; then
    cat "$out/ring6-u96.local-CAD.log" >&2
    fail U96_COORDINATE_REPLAY_FAILED
fi
printf '%s\n' 'LOCAL_CAD_OK 7144040 vs c5eca464; paired R only'
(
  cd "$out"
  sha256sum -c - <<'SUMS'
d108724b13776911dff533146786162596be80afaa5b0563955d64fd3a3fe836  11478-LOCAL-HOLD.html
d1e0c77aa7d50f614990915566ec54e4d21fd4845bd35055206d17ef2bc18026  239-bound-HOLD.html
6680c8621f8a6677a3fd5a7cd3f0eab75ee21dd2c121483162a83cd929bae877  Palm-16-24-LOCAL-HOLD.html
19128d07afd05345c931c0843c990bac2c0444b77ffea9f2dfbc62fbe6d680b5  11478-four-wing-empty-HOLD.html
SUMS
) || fail PREVIEW_HASH_MISMATCH
test ! -e "$dest" && test ! -L "$dest" || fail OUTPUT_EXISTS
mv -T -n -- "$out" "$dest"
test ! -d "$out" || fail OUTPUT_EXISTS
printf '%s\n' 'PASS_LOCAL_CPU_AND_OFFLINE_CAD_ONLY; browser/WebGL/physical not tested.' "$dest"
