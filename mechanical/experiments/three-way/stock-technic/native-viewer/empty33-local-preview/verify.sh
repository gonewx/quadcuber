#!/bin/sh
# Rebuild the real candidate for inspection in a temp directory. No browser, site, network or install.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
python3 -B "$here/build-preview.py" --repo "$repo" --output "$out/empty33.html" > "$out/audit.json"
cmp "$here/build-audit.json" "$out/audit.json"
python3 -B - "$out" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

path=Path(sys.argv[1])
raw=(path/'empty33.html').read_bytes()
summary=json.loads((path/'audit.json').read_bytes())
assert sha256(raw).hexdigest()==summary['htmlSha256']
page=raw.decode()
scripts=re.findall(r'<script(?: [^>]*)?>([\s\S]+?)</script>',page)
assert len(scripts)==2 and "connect-src 'none'" in page and not re.search(r'<script[^>]+\bsrc=',page)
d=json.loads(scripts[0])
assert d['slots']['99550c01-case']==summary['statorSlots'] and d['slots']['99617c01-rotor']==summary['rotorSlots']
assert d['meta']['poses']==summary['poseSHA256'] and len(d['slots'])==34 and len(d['attributions'])==148
assert all(any('CC BY 4.0' in c for c in a[1]) and any(c.startswith('0 Author:') for c in a[1]) for a in d['attributions'])
assert f'data-target-sha256="{d["meta"]["poses"][1]}"' in page
assert 'button.addEventListener(\'click\',click)' in scripts[1] and 'm.setMatrixAt(i,matrix(row))' in scripts[1]
(path/'inline.js').write_text(scripts[1])
print('Verified generated actual HTML SHA and native geometry identity; browser not run.')
PY
node --check "$out/inline.js"
cat "$out/audit.json"
