# Wider conditional section window, but an assembled long clock arm is rejected

**HOLD.** Do not try a 0.1-mm spacer on the old cylindrical support. One mechanically different layout: transmit the experimental A head clock along a genuine **3706** cross-axle through the original W8/W32 round bearings, to a low native **32449** axle-ended 4L thin link at W38. Its true axle-hole spacing is 24 mm. The trial replaces only the shorter *candidate* 43093 from A, keeps its 6536 + shouldered 32054, and leaves every original machine component and the old short keeper at 10°. No metal, printed part, altered beam, or previous proposed floor stop was used.

The proposed **different fixed root** is the original W40 32525 keeper base, in its U±40/V120 V-facing hole. OEM 15100 gives the sideways round eye, with the stock 32002 nose pointed along U near the long arm. Low height uses one 62462 and one 2780 as the trial stand on the original hole; high uses a real round hole of an axle-ended 32449 thin spacer. No friction fit or axial lock of the little nose is proven. This is one layout at two fixed heights, not two trials with freely adjustable parts.

## What a longer lever changes, and what it does not

At Vd+76 and W38/39/39.5/39.8, intersect the actual 32449 triangles with a line parallel to U and compare the outward envelope in **9.00° and 8.25°** clock initially holding the original short keeper. Both sides/heights give the ideal outward face interval **32.47718565 to 32.73778259 mm** in signed U magnitude. Width **0.26059694 mm** satisfies the requested local 0.2-mm CAD screen at these *sections only*. It is wider than the old floor cap's 0.09344-mm ideal planar interval; neither value is an installed, manufacturing or load margin. The measured change is on real triangles, not a 24-mm constant-length line proxy. A real continuous working face/root and valid machine pose would still be required.

They are not present in this layout:

1. At the initial **9° keeper10°** pose the real 32449 tail and replacement axle already interfere with the unchanged **W40 keeper root** and **F wing** on both sides/heights. E.g. low right tail × old key-anchor [30.36158, 102.61695, 38.02776] mm; the long shaft also intersects the preserved F wing. Nothing has been sanded, removed or masked for those pairs.
2. The genuine fixed-root nose ends at outward U magnitude **32.0 mm**, too far inboard for the geometric section interval. It already crosses the clock arm at the unchanged initial pose. At high height the nose alone, before inserting the moving arm, also crosses the original key-eye and key-anchor around W40. Low fixed-root stand alone was geometrically clear; that does not rescue the complete layout.
3. Because the genuine initial gate fails, a loose numerical contact at 8.25° would not prove an effective angle. No service-insertion or withdrawal path is claimed or extrapolated after failing the gate. Existing physical hold/readout status remains unchanged.

No cutting, hardware, electrical or publication action. A meaningfully wider clock lever has geometric merit at a section, but this implementation through the keeper/F lane is rejected.

## Frozen replay

Python 3/NumPy; immediate frozen sibling `qc-four-arm-11478-park-floor-shoulder` is provenance only and none of its extra pieces are assembled here. Its exact chained native source supplies all meshes.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
