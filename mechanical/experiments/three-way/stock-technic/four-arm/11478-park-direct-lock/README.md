# Removable native locking pin for the original 10° parking rocker

**HOLD.** Test a true independent hard lock rather than interpreting the existing W-axis stop, gravity, friction or a commanded angle as an angular hold. Same h0/d20 and h13.25/d32 held, both sides, both shoes actually parked W8, original 24316 keys fully present, retained original nominal hinge and 43857 short rocker. No lower-rail change, old dual-round-guide not reinstated; all model scene components come from the specified relaxed-roof parent. No force/pressure or hardware action.

## Direct pin axis and necessary geometric boundary

The true free 43857 round eye is 8.00 mm from the W-axis hinge at (±32,d+40). Its analytical position at angle α is (±(32−8cosα), d+40−8sinα). A pin exactly on the pre-existing W-axis root (±24,d+40) thus has eccentricity e=16 sin(α/2); at 10° this is **1.39449 mm**. The actual native 43857 hole has radius 6 LDU = 2.40 mm through its cylindrical throat (not the counterbore). A straight round probe at the original axis can fit behind both surfaces only if its diameter is at most 2(2.4−e) in the ideal round-cylinder model: **2.011 mm at 10°**, only **3.056 mm at 6.25°**. For example, even an ideal Ø3.2 mm coaxial bar would run out of space already at 5.732°, below the previously useful lowest angle. This is an ideal shape calculation for a *particular common axis* and is not a new part recommendation or a general diameter limit. Cross/stepped stock pieces are checked using their genuine mesh.

- Seven native pins/short axles, four clock angles, both directions in the W8 tower, eight actual fixed U/V lines: **448 snapshots per signed/height frame**. **206** pass nominal 10° static, not necessarily assembly. The working U24/Vd+40 line does not admit any of the trial pins at 10°. The adjacent Vd+32 line shares the existing straight axle/hinge. Other roots can be completely clear but have no rotational holding action at 6.25° or 14.75°. The scan additionally probes intervals inward from 10° each 0.25°, with only a sample-based statement, not continuous swept clearance. The inner-band probe found zero signs of hard angular holding for the 206 seated-clear candidates in those samples. Real 43093 feed at Vd+40 sees the old keeper first from negative W at offset −23.8 mm, and the old moving carrier first from positive W at +23.2 mm, before the short rocker intersection at nominal seating. At Vd+48 one separate **positive geometry** result survives: −W-side feed from −32 mm and its reversal have zero unintended hard intersections at 161 poses (0.2 mm spacing); +W-side feed is blocked by the old lower 32523 at +31.0 mm. This correctly seated lower pin is **not** an angular stop, and the nominal fitted pin/tower pair was masked; insertion force and axial retention were not measured.
- A distinct removable **32056** axle-ended elbow on two parallel **43093** pins, using respective true 40490 holes in one original stationary tower and with real two-key spacing **16 mm**, was tested as an independent fork rather than a long tail on the rocker. All **32** grounded orientations per signed/height frame have unintended intersection already at 10°. Real witnesses include short rocker, stationary hinge, the original captured 24316 and on some registrations the original inboard tie. No positive insertion or withdrawal can be assigned to these exact stationary rejected configurations. No installation by flexing, or removal of a key/old wall, was assumed.

The next credible design is a genuine **eccentric pin carrier or an external fork supported in a different W plane**, with two opposed angular stops and a direct reversible pull path, not a smaller straight pin in the incompatible hole. The 10° body by itself still only proves the separate axial W stop. The gate remains HOLD; no inference about material loads or mechanically safe operation.

## Frozen replay

Python 3 and NumPy, the immediate sibling relaxed-roll-roof package and its original frozen dependency chain. No new mesh assets or operating code. A compact JSON preserves counts plus first witnesses; rerun with `--full` to emit raw static rows in place of the compact normal report. `--root`, `--base`, and `--stock` select that same checkout geometry if necessary.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
