#!/bin/sh
set -eu
d=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(realpath "$1")
destination=$2
test ! -e "$destination" || { echo 'refusing to overwrite an existing derivative' >&2; exit 2; }
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
node "$d/build-original-lower-mpd.cjs" "$root" > "$w/original.mpd"
printf '%s  %s\n' db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9 "$w/original.mpd" | sha256sum -c -
OPENBLAS_NUM_THREADS=1 python -B "$d/export-locator-registration.py" "$root" "$w/original.mpd" "$d/five-frozen-station-registration.json" --mpd "$w/locators.mpd"
printf '%s  %s\n' c3d1361da182a6b67051773318b797b2f9d5db5cd9a172f07cb2ae53fdaa2d48 "$w/locators.mpd" | sha256sum -c -
# Export only after verification, never write into the original checkout.
case "$(realpath -m "$destination")" in "$root"|"$root"/*) echo 'destination must be outside source' >&2; exit 2;; esac
cp "$w/locators.mpd" "$destination"
