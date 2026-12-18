# Opposed short stationary faces: wider coupled aperture, no usable assembled slot

**HOLD.** One short static OEM pair on the same frozen A clock/keeper frame, both sides and heights. The original 6536 + 32054 at 9° is unchanged; no 24 mm moving lever, prior rejected fixtures or lower rail are added. The original short keeper remains at 10°. Existing closing/withdrawal flows are not modified or rerun after the static rejection.

## Native-mesh two-face metrology

Use two levels of the existing **32054**: a fixed face from the **inner U side near its top**, and a second face from the **outer U side near its foot**. Their two nominal normal directions can both oppose loss of clock (right side, +U force above the pivot and −U force below it; mirrored on left). This requires two separately located real faces, not friction at the round A pivot.

Clip the actual mesh to two V/W patches: upper Vd+42.8..43.2, lower Vd+66.25..66.65, both W15..17. Native triangle extremes at the 9.00° and 8.25° endpoints agree for both sides/heights:

- **Upper inward reference-plane interval**, signed outward U magnitude: **22.134612..22.282725 mm**, width **0.148113 mm**.
- **Lower outward reference-plane interval**: **24.909320..25.048835 mm**, width **0.139516 mm**.
- For the **difference between planes sharing a common datum**, the ideal aperture interval is **2.626594→2.914223 mm**; width **0.287629 mm** exceeds the 0.2-mm coupled CAD screen. Neither individual face has 0.2 mm. A centre cut gives 0.302245 mm; the finite patch result above is the tighter bound. These are endpoint projections of actual mesh, not independent tolerances, installed clearance, safety margin or verified continuous hardware engagement.

## Single actual OEM pair and early result

Two independent stationary W-facing holes: original keeper tower at U±24,Vd+48 and old outer key tower at U±32,Vd+64. Each stationary short face is **32123a** at W14 on its own unmodified **43093**. Only the physically corresponding stock fit pairs are masked.

- **Without experimental A**, both short faces fit in the otherwise unchanged old keeper/frame static scene at each height/side. With A at 9°, the upper bush and pin already intersect A's original 6536/32054 in all four cases. Low right bush × 6536 witness **[25.692165,71.115893,13.000000] mm**. This is premature interference, not an upper keeper face.
- The lower face never contacts in the sampled 9→8.25° range. The native lower bush starts at inward U=28.4 mm, outside the required lower reference plane near U24.9..25.05. The upper bush likewise does not land on the intended V patch. The width of an unrealized slot does not validate those two parts.

No new attachment, assembly sequence, physical load, electrical action or publication. A real proposed slot would need both reference planes located together and an independently supported service path; this candidate was rejected before service work.

## Replay

Python 3/NumPy. Immediate frozen sibling `qc-four-arm-11478-park-long-arm-window` is provenance only; none of its extra arm/stand is assembled here. Original native meshes from its preserved dependency chain.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
