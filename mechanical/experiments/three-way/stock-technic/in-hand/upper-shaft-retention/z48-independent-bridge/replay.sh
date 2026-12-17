#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(realpath "$1")
staging=$(realpath "$2")
rev=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
wanted="$staging/commit-inputs-sha256.txt"
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
mkdir "$w/source"
git -C "$repo" archive "$rev" -- $(awk '{print $2}' "$wanted") > "$w/commit.tar"
tar -x -f "$w/commit.tar" -C "$w/source"
(cd "$w/source" && sha256sum -c "$wanted" >/dev/null)
sh "$staging/regenerate/regenerate.sh" "$w/source" "$w/workstate.mpd"
PALM_LOCATOR_MPD="$w/workstate.mpd" OPENBLAS_NUM_THREADS=1 python -B "$d/audit-z48-bridge.py" "$w/source" "$staging/retain" > "$w/bridge.json"
node "$d/verify-original-workflow.cjs" "$w/source" > "$w/workflow.json"
cmp "$d/bridge-evidence.json" "$w/bridge.json"
cmp "$d/workflow-evidence.json" "$w/workflow.json"
(cd "$d" && sha256sum bridge-evidence.json workflow-evidence.json)
printf '%s\n' 'bridge and minimum workflow CAD scope verified; no hardware, no layer commitment'
