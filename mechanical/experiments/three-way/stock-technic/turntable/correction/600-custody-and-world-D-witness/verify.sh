#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ref=${1:?Provide the original A-three-native.json path}
(cd "$here" && sha256sum -c SHA256SUMS)
python -B "$here/contact_requirements.py" "$ref" | cmp - "$here/contact-requirements.json"
node "$here/observe.cjs" | cmp - "$here/observation-controls.json"
printf '%s\n' 'Reproduced immutable 600 native contact gates and 11 synthetic observation controls. No physical pass.'
