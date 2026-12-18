#!/bin/sh
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 -B "$here/build-with-static-hold.py" --repo "$repo" --audit > "$tmp/made.json"
cmp "$here/build-audit.json" "$tmp/made.json"
sh "$here/../../empty33-render-contract/verify.sh" "$repo"
cat "$tmp/made.json"
