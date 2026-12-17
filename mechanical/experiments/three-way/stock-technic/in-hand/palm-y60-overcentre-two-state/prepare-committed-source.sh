#!/bin/sh
set -eu
repo=$(realpath "$1")
dest=$(realpath -m "$2")
rev=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
case "$dest" in "$repo"|"$repo"/*) echo 'destination must be outside source checkout' >&2; exit 2;; esac
test ! -e "$dest" || { echo 'destination already exists' >&2; exit 2; }
mkdir "$dest"
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
T=mechanical/experiments/three-way
O=$T/stock-technic
git -C "$repo" archive "$rev" -- "$T/four-arm" "$T/in-hand" "$T/turntable" \
 "$T/viewer/build-assets.cjs" generated/mechanical/models web/native-presentation.json web/candidate-colors.ldr \
 "$O/turntable/correction/turntable-stock-integrated-study.mpd" "$O/turntable/correction/native_check.py" \
 "$O/in-hand/five-x-level-shoe-stock-band-x96-notes.md" \
 "$O/four-arm/phase-spring/16mm-keeper-charged.mpd" \
 "$O/in-hand/five-x-direct-v4.mpd" "$O/in-hand/five-x-heel-short-inspection.mpd" \
 "$O/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd" \
 "$O/in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd" > "$w/commit.tar"
tar -x -f "$w/commit.tar" -C "$dest"
R="$dest"
QC_EXTRA_MPD="$R/$O/turntable/correction/turntable-stock-integrated-study.mpd:$R/$O/in-hand/five-x-direct-v4.mpd:$R/$O/in-hand/five-x-heel-short-inspection.mpd:$R/$O/in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd" \
 node --max-old-space-size=4096 "$R/$T/viewer/build-assets.cjs" \
 32269.dat 3706.dat 6536.dat 15100.dat 6558.dat 42610.dat 32140.dat 87083.dat
(cd "$R" && printf '%s  %s\n' 26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063 "$T/viewer/meshes.js" | sha256sum -c -)
