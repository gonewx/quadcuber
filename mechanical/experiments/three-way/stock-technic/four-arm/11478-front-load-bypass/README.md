# Same front position, different front load

**HOLD.** The two rooted front feet from the preceding model provide a valid compression direction, not proof that either foot is in the actual load path. This check distinguishes contact geometry, plausible positive force, and reverse unloading without a powered test or added sensors.

## A same-machine bypass using original parts only

Use the nominal cold/end-state positions of the same R5 and tray at h0/d20 or h13.25/d32. The actual front 18654 contacts are at W≈+8, the rear series shoes W≈−10.50982. The original two 32524 hard catches are **also already coplanar with the original lower tray feet**. On each original catch, the clipped fore regions near W+6 and W+10 yield genuine contact areas **2.37002** and **0.99035 mm²**, with W centroids **5.94472** and **10.01981**. Positive combinations supply a resultant at exactly W+8.

The audit normalizes total vertical demand to one and constructs two feasible *force balances*, with no tensile normals and no external holder included. In both, left and right rear each carry 0.21610 and the rigid pose, spring shortening, and interlock indication (not an output of the script) may be identical.

| Case | Each new front 18654 | Each old catch inner/outer fore strip |
| --- | ---: | ---: |
| A: front feet carry | 0.28390 | 0 / 0 |
| B: full front-foot bypass | 0 | 0.14071 / 0.14318 |

The vertical forces sum to one and both moment residuals are numerically zero. These are statically **admissible alternatives for the same unilateral geometry**. Nothing assumes that real material stiffness selects either allocation. The result is stronger than showing that a floating tray can fool a height probe: even both new front surfaces geometrically touching doesn't identify their force. It does not invalidate the independent old hard catches.

## Reversible short side check, not a force sensor

With +V down, measure (g_F=V_{front\,pad}-V_{tray\,underside}) **separately** at each actual new footprint U±16 and nearby W+11.25. Positive gap rejects front contact. This only requires a short relative measurement within the same local structural reference, not a global camera scale. At a 0.40 mm reverse lift the front gaps both open to **0.40 mm**, while both rear series shoulders still represent **3.20 mm** nominal shortening. Actual rear free length appears at a 3.60 mm reverse lift; it is near touching without shortening (and before 3.70 the modeled shortener is not necessarily carrying). At 0 mm lift the shoe touching does not prove any force, as cases A and B show. No available measuring device, accuracy, operating trajectory or load value is implied.

One straight side-ray example to the 0.40 mm mid-gap, from W150 at the same U/V: on the left it intersects the real F 32525 link at W103.746/102.988 mm in the two setups. A **local** line from W24 to W11.25 has no tested strict obstruction on either side. This is an infinitesimal nominal sightline, **not** a licensed tool path, view/camera calibration or usable hand volume. No user action or photograph requested.

## One short true-component force-path candidate, rejected

The isolated candidate places the genuine 45590 around two W-axis stock axles, with the genuine old 42610 rim as **a trial fore support under the tray**, not on a cube or in the gripper, and with the existing axle/spring position unchanged elsewhere. Retain both original grounded catches. The current R upper experimental front foot and its longer fastener were omitted only for the local geometry challenge, then the original cross fastener restored. No real mounting point or compression material model is presumed.

- W8 and W12 put the rim in the footprint but already cross the old 40490 or 32524 keeper tower at the free pose; the first overlap is at V around 63.3 or 75.3 with U20.4. Forcing the rigid upper diagnostic parts down 0.40 mm also cuts the lower stock axle. Nothing is claimed for the elastic deformation.
- W16 clears that free obstruction but its nearest W12 is **0.40 mm beyond** the true foreground tray beam W11.6, so the fore load path is absent. The +0.40 mm diagnostic still reaches the axle. Do not save it by moving the keeper/backup or interpreting the unloaded no-collision sample as compliance. This is one bounded OEM assembly study, not a proposal to buy or install another front rim.

Minimum future release requirement: independently verify each front **in-series** compression/load signature above its separately calibrated hysteresis and uncertainty over the relevant positive/reverse short stroke; ensure the parallel old hard catch **remains available** but is independently verified unloaded during the decision phase, and any external fixture or gripper is still independently retained until actual custody transfers. Neither a zero-gap check nor a posterior rear spring position may authorize closure/release. No force scale or true dynamically loaded input currently exists.

## Deterministic replay

Python 3 + NumPy. Verify the sibling `qc-four-arm-11478-front-reaction` manifest and its prior native inputs. The only newly mounted original assets in the digital experiment are 45590 and four traceable LDraw dependencies from pinned c5835d5 Git under `mechanical/experiments/three-way/stock-technic/four-arm/ldraw/`; the exact accessed files and hashes are in JSON. No new externally downloaded meshes. Optional `--root`, `--base`, `--stock`.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
