#!/bin/sh
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 -B "$here/build-preview.py" --repo "$repo" --output "$tmp/candidate.html" > "$tmp/audit.json"
cmp "$here/build-audit.json" "$tmp/audit.json"
python3 -B "$here/check-built.py" "$tmp"
node --check "$tmp/inline.js"
cat "$tmp/audit.json"
