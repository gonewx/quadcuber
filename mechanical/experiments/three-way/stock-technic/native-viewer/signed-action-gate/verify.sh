#!/bin/sh
# Validates a HOLD result. No browser code, page access, service or CI changes.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-.}" && pwd)
ledger="$repo/mechanical/experiments/three-way/stock-technic/native-viewer/exact-motion-coverage/actual-coverage.json"
(cd "$here" && sha256sum -c SHA256SUMS)
w=$(mktemp -d)
trap 'rm -rf -- "$w"' EXIT
status=0
python -B "$here/signed_action_contract.py" --current-coverage "$ledger" > "$w/hold.json" || status=$?
if [ "$status" -ne 3 ]; then printf '%s\n' 'Expected frozen HOLD exit 3; no signed action approval.' >&2; exit 2; fi
cmp "$w/hold.json" "$here/current-source-denial.json"
QC_SIGNED_ACTUAL_LEDGER="$ledger" python -B "$here/test_signed_action_contract.py"
printf '%s\n' 'Reproduced 32 missing signed actions; no browser, WebGL or hardware execution.'
