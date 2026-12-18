# Four-arm angle-retention rejection: frozen report

The original [audit notes](NOTES.md) describe the nominal 10° reverse face, the
unusable OEM cam placements, and the rear-tail collision. They do not give an
angle lock, a physical tolerance or authority to run. This is a **separate
variant**, not the independent lower rail.

The machine-readable record here is compressed losslessly to keep the exact
large triangle-witness report. The archive contains **JSON only**, not original
part meshes. Its decompressed SHA256 is pinned in ORIGINAL-SHA256SUMS.

## Reproduce

Provide the retained original source layout described in the notes, or point
`--root`, `--base` and `--stock` to the corresponding pinned inputs. From
this directory:

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
work=$(mktemp -d)
gzip -dc report.json.gz > "$work/report.json"
test "$(sha256sum "$work/report.json" | cut -d' ' -f1)" = 106cdc268539b488f43a40d99832097524a90c39ac85e0ccb4d8ecba137a736c
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B audit.py | cmp - "$work/report.json"
```
