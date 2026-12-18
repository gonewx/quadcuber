#!/bin/sh
set -eu
here=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH="" cd -- "${1:-.}" && pwd)
(cd "$here" && sha256sum -c SHA256SUMS)
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
python3 -B "$here/build-preview.py" --repo "$repo" --output "$temp/11478.html" > "$temp/build.json"
cmp "$here/build-audit.json" "$temp/build.json"
node "$here/check-built.cjs" "$temp/11478.html" "$temp/build.json" > "$temp/cpu.json"
cmp "$here/cpu-audit.json" "$temp/cpu.json"
python3 -B - "$temp/11478.html" "$temp/inline.js" <<'PY'
import re,sys
from pathlib import Path
h=Path(sys.argv[1]).read_text()
data,x=re.findall(r'<script(?: [^>]*)?>([\s\S]+?)</script>',h)
Path(sys.argv[2]).write_text(x)
PY
node --check "$temp/inline.js"
cat "$temp/cpu.json"
