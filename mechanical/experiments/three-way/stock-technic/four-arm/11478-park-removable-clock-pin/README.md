# Same maintenance slot: real removable short index pin, wrong clock

**HOLD.** A single new indexing principle rather than another nose against the short keeper or the old 32054. The experimental A’s original trial 43093 is replaced by one compact native **24316** shouldered axle with OEM **32123a** sleeve; its keyed output through the existing 6536 carries a thin **41677** with two native axle holes 8 mm apart. No original machine part, guide key, 32054, short keeper or retained wings removed. The short index **43093** approaches from the old fixed outer 40490 W32 tower through its genuine Vd+64 W-facing round hole. Its short keyed end is meant to mate with the free 41677 hole, not the keeper or contact shoe. The native final ranges at perfect alignment provide 3.8 mm of modeled overlap into a 4 mm thin key plate; fitted elastic holding and retention are not verified.

## Correct phase fails in the solid shape, not merely numerically eccentric

The new clock plate without the index pin is geometrically clear with the full original frame at 9° and every 0.05° sample down to 8.25°; old keeper remains at 10°. The true outer moving eye at 9° is U±30.748524,Vd+63.901507,W22; the old fixed bore remains U±32,Vd+64. Geometric radial mismatch is 1.255346 mm at 9° and 1.150922 mm at 8.25°. These coordinates explain the issue but do not determine it: the actual native 43093 keyed end **strictly intersects** the 41677 on every intended seated 9→8.25° sample, without masking the non-matching moving plate. E.g. right h0 first flange/key edge [32.61232,85.47824,24]. This is the positive proof of rejection, not a lock force or actual physical jam.

## Same real service direction, opposite results

- **Correct 9°, low h0:** From +W32 mm toward the nominal seat, the first sampled unintended geometry is at **+3.8 mm** from seat; actual keyed end reaches the 41677 face and refuses. The −W path runs into the old inner tower, so it does not restore access.
- **Correct 9°, high h13.25:** +W approach from the same +32 mm already intersects the original F-wing half bush at **+13.0 mm**, before reaching the keyed eye; the 9° seated end is still separately invalid.
- **Wrong 0°, low h0:** The exact same +W service path has **161 clear unintended-geometry samples** (0.2 mm), symmetric on the nominal reverse path, **only** allowing the intended rigid CAD mates of original round journal and truly aligned moving cross hole. Raw nominal mesh contact at the keyed pair is retained as a separate observation rather than hidden. With the 43093 held in this wrong seated location, the actual tab/key surfaces show strict interference already at the first ±0.05° off-index samples. This is a **false index**: a consistent nominal insert/hold/withdraw could physically encode the wrong angle. At 0° the inherited 32054 does not meet the opening-angle guard. No claimed real snap/force/human access.
- **Wrong 0°, high h13.25:** Alignment alone again appears to permit seating, but the same F half bush blocks service at the +13.0 mm sampled approach. This does not rescue the intended phase or make a full 0° system candidate.

Only insertion and withdrawal of the independent short index pin are covered here, with other parts held at each stated pose; no retention or installation certification for the proposed main axle or thin plate. Before any actual use, positive clock retention must align physically at the actual working phase, reject the 0° false index, and pass the exact service axis at both heights. Do not force, bend, or use materials to “fit” the clashing specimen; no operation, modification, load or external publication.

## Replay

Python 3/NumPy. Immediate pinned sibling `qc-four-arm-11478-park-single-side-nose` and its exact native dependency chain. Prior negative short-nose assembly is not present. No new mesh downloads.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
