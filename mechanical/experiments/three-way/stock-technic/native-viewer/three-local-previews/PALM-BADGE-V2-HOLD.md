# Palm badge v2 (opt-in, HOLD)

This candidate adds an ID to the existing HOLD badge on the 193-station palm 16/16+24 coupon. No state, controls, geometry, poses or HOLD wording change. The existing generator, `build-all.sh`, published audit JSON, original three-/five-page runner and historical checksum consumers remain pinned to the old palm output (6680c862…).

Run from an authorized Linux checkout containing the original local Git objects. Keep the legacy preview directory intact; use a new, separate V2 directory:

```sh
set -eu
V=mechanical/experiments/three-way/stock-technic/native-viewer
OUT=/absolute/path/to/new-palm-badge-v2
mkdir -- "$OUT"
python3 -B "$V/four-arm-11478-local-preview/build-preview.py" --repo "$PWD" --output "$OUT/11478-LOCAL-HOLD.html"
python3 -B "$V/orthogonal239-bound-preview/build-guarded.py" --repo "$PWD" --output "$OUT/239-bound-HOLD.html"
python3 -B "$V/palm-16-24-drive-local-preview/build-preview-palm-badge-v2.py" --repo "$PWD" --output "$OUT/Palm-16-24-LOCAL-HOLD.html"
LOCK="$PWD/$V/three-local-previews/SHA256SUMS.palm-badge-v2"
(cd "$OUT" && sha256sum --strict -c "$LOCK")
python3 -B "$V/three-local-previews/chromium-smoke-palm-badge-v2.py" --previews "$OUT" --chromium /absolute/path/to/chromium
```

The dedicated V2 runner enforces all three artifact hashes and reports `inputLockVersion=palm-badge-v2`. No mixed set or legacy palm bytes will pass its preflight. Do not use this directory with the old evidence-page or four-/five-page consumers. The legacy palm retains its known selector blocker. Only a complete real-browser run from a working, already-authorized Chromium can establish rendering, gestures and sample-switching. CPU audit and input hash checks are not browser or hardware acceptance.
