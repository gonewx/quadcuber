#!/bin/sh
# Source/CPU gate only. Does not run a browser, network, or generate a model.
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
proof="$here/../../turntable/direct-95658-fourface/empty33-five-stations/actual-five-source.json"
[ -r "$proof" ] || { printf '%s\n' 'HOLD_MISSING_SIGNED_EMPTY33_SOURCE (stage empty33-five-stations first)' >&2; exit 3; }
(cd "$here" && sha256sum -c SHA256SUMS)
export QC33_GIT_REPO="$repo"
node --test "$here/test-render-tap.cjs"
python3 -B "$here/test_contract.py" -v
