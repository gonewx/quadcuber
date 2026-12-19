# Offline 600 fixture provenance gate

Run in this directory using Python 3. The two bundles are the cases included in the exact historical local 600 review HTML. The file is not redistributed here.

```sh
set -o pipefail
python3 -B -m unittest -v  # portable semantic tests; artifact suite skips if not supplied
QC600_HTML=/path/to/600-offline-trace-review.html python3 -B -m unittest -v
python3 -B gate.py /path/to/600-offline-trace-review.html | cmp - result.json
```

The gate pins the input HTML, embedded archives, reported source, HOLD flags and counts, then independently verifies every turn with a sticker-coordinate permutation. It outputs `PINNED_FIXTURES_MATHEMATICAL_ONLY`. It refuses Python optimization and tests six false-claim mutations in addition to the known-positive artifact. Reported geometry counters are compared with the source metadata, not independently regenerated. Passing cannot certify the controls in a browser, mechanical fixture, physical solve, or the user's own scrambles. See [the verification note](../TRACE-VERSUS-MACHINE-2026-12-19.md) for what the original viewer itself checks.
