# Opening-side true face, incorrect physical fit: the W-axis 42610

**HOLD.** Correct the sign before adding structure. The original short rocker must resist opening *before* leaving the old useful 6.25°..14.75° range around the 10° park. Test one different stock contact **42610**, now coaxial with the existing **W** bore at U=±24,V=d+48 with body centre W16 and trial original 43093. This is not the earlier U-axis rim placement or the 6536 closing-side case. Neither prior guide-lower geometry nor a combined pair of stops is installed. Native full frame, both h/d stations, original 24316 keys and both W8 shoes retained.

## Correct geometric sign; reject actual installed shape

In the **isolated pair only**, decreasing keeper angle from 10° makes the true W-axis 42610 rim first strictly intersect the short 43857 at **8.80°** (0.05° samples), both sides/heights. The low-right witness is **[23.987510, 62.402484, 17.200000] mm**. Increasing the angle through 14.75° has no such sample. That is the required opening-side sign and is distinct from the earlier 6536's +12.25° closing event. But the full original scene with 42610 at the exact intended position is unusable before either motion: at **10°** it already intersects the unchanged nearby **43857 front cantilever**, low-right **[19.600000, 71.301025, 17.200000] mm**. This is not an axial retention interface, good assembly fit, or useful physical collision. Both candidate signs cannot be combined as two supports: they are different trial bodies on the same real outlet.

A limited packaging control with *unattached* actual mesh moved laterally at the same W16 does not provide an OEM offset. At +0.8 mm outward the old front cantilever still intersects; at +1.0 mm both that old cantilever and the short rocker intersect at 10°; at +1.2 mm the cantilever is clear but the rocker still intersects *at 10°*. This transition matches all four held configurations. No +0..3.2 mm sample (0.2 mm steps) was clear at 10°. Moving only W through W12..24 (0.5 mm) likewise yielded no clear 10° sample at exact U/V. These are separate finite one-axis projections, not a proof about all replacement geometries or compound mechanics.

The previous **6536 +W8.2 then down** clearance has not changed. It still requires a separate physical support or captured guide once the stop is wholly beyond 43093; the isolated correct opening sign supplies no such support. A next design must furnish a distinct force-bearing surface/anchor clear of the original front cantilever, rather than reuse this 10° hard overlap or hope friction will store the angle. No material strength, hold force, physical accessibility, or automation permission asserted; no hardware or publication action.

## Replay

Python 3 and NumPy. Use immediate sibling frozen `qc-four-arm-11478-park-eccentric-6536` and its original nested source tree; the preceding package is only a provenance dependency, not new 6536 geometry in the trial. Existing native 42610/43093 sources only.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
