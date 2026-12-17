#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(realpath "$1")
rev=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
target=$d/commit-inputs-sha256.txt
# Listed committed paths are fixed and contain no shell whitespace.
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
mkdir "$w/source"
git -C "$repo" cat-file -e "$rev^{commit}"
git -C "$repo" archive "$rev" -- $(awk '{print $2}' "$target") > "$w/commit.tar"
tar -x -f "$w/commit.tar" -C "$w/source"
(cd "$w/source" && sha256sum -c "$target")
sh "$d/regenerate/regenerate.sh" "$w/source" "$w/B-workstate.mpd"
export PALM_LOCATOR_MPD="$w/B-workstate.mpd" OPENBLAS_NUM_THREADS=1
printf '%s\n' 'replaying old 4519 vs 24316, then endpoint space, then separate orthogonal-seat CAD'
sh "$d/retain/replay.sh" "$w/source" "$PALM_LOCATOR_MPD"
python -B "$d/retain/audit-outboard-window.py" "$w/source" > "$w/window.json"
cmp "$w/window.json" "$d/retain/outboard-window.json"
python -B "$d/orthogonal/audit-orthogonal-stop.py" "$w/source" "$d/retain" > "$w/orthogonal.json"
cmp "$w/orthogonal.json" "$d/orthogonal/orthogonal-evidence.json"
(cd "$d" && sha256sum retain/evidence.json retain/outboard-window.json orthogonal/orthogonal-evidence.json)
printf '%s\n' 'all detached source paths reproduced; no hardware, operation, or layer commitment'
