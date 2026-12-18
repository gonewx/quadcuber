# Short external swing and shallow cassette, exact R5 / split-tray context

**HOLD for a machine.** The angular state is zero and q=0. The same native 1152 relocated four-wing parts and original R5 120-part frame remain. No R5 main beam, native hole or original pin is removed, moved or drilled. No proposed maneuver was run on a physical system.

## Short 24–32–40 link: a mechanically located geometry fragment

The initial horizontal 48 mm true-hole spacing trial is rejected before motion with all h=0: its exterior 32524 crosses original B 3707 at (−20,75.6,−42.3204) mm; at all h13.25 it also strikes its own 32316 foot at d14 and d16. Rooted short 40 mm links choose two actual holes of each further 32524, using a native 24 mm vertical / 32 mm horizontal separation. A no-cube d16 arc gives a +7.19184 mm W shift, keeping both 56 mm top seat planes horizontal. The two link pivots are real short U-axis pins; there is no floor-penetrating translating rod.

The physical stationary hinge stations are (U,V,W)=(−16,96,−48) and (+16,96,−16) through original 32316 support towers and 15100 perpendicular eyes. The foundation retains the four proven V128 seats at U/W±48 and original R5 frame. At the left station one newly added underframe 2780 (not any original R5 component) is replaced with an original 6558 engaging three aligned parts; the right station uses a native 2780. The seat root is a known compression route to the geometric V140 floor with attached radial force return through the existing R5 corner pins, not an asserted hanging strength.

- All h0: actual rooted geometry at the high end has no nonmating strict crossing, and all 11 assembled/empty arc poses d0–16 have no detected strict crossing. The analytic V envelope for the rotating stock links is at most V104.4, and the lowest stationary piece reaches the original V140 plane, not below. This is an angle sample result, **not continuous triangle clearance** or a supported transition.
- All h13.25: not a fit even at d0. The left native 32316 station crosses the B 32525 root near (−21.80443,92.85,−46.35887), and the left 32524 link crosses the B 3707 shaft as well. No right/left mirror implication, loading path or arbitrary mid-h authorization.
- Actual nominal 33-station access: both vertical root pin feeds clear **before** the short links and horizontal hinge pins are fitted; both get blocked from the first tested 16 mm offset if the links are already in place. All four horizontal short hinge pins fit from the designated outside approach in the all-h0 geometry after the relevant parts are placed. This witnesses local assembly order, not elastic retention force or removal while loaded. Preserve two-face compression. No fixed high stop, fixed low stop, positive release/capture or rotator interlock is established. One remaining side cannot replace the pair.

## Straight side exit: old 18 rejected; a shallower body gives a real corridor segment

The unchanged 18-part body's full cardinal movement to clear the ideal 56 mm plan needs 48.0 mm along U or 47.6 mm along W. At each tested d16, 24, 32, 40.8, 48, 56, 64 and 72 with each of the two fixed h values, all four cardinal paths hit true geometry before those endpoints. This is a finite family, not an exclusion of all continuous depths and motions.

The separate rigid **8-piece shallow cassette** retains both original 32316 V28 support beams but joins them immediately below with **2×32523 and 4×2780**, giving four actual 11.51195 mm² V36 compression patches. It has no assumed motion supports. Measured from center, a W travel greater than 39.6 mm is enough to clear the ideal cube's horizontal projection. The exact native AABB yields continuous sufficient separation **0.80 mm** in both successive legs and both lateral signs for the following positions:

| Frozen model | First leg, same 8 real parts | Second leg |
| --- | --- | --- |
| All h0 | V drop 0→20 mm | W±39.7 mm |
| All h13.25 | V drop 0→32 mm | W±39.7 mm |

At 44 mm measured coordinate samples in those corresponding side paths, the compact body hits 55013. The 39.7 mm result is **only to clear the ideal cube projection**, not full exit from the robot, not newly installed side rails, and not approved physical cube custody, stopping or actuator sequencing. No reuse of this lower link condition with the 18-part body's moving towers or novel wing orientations. Positive capture, real frame contact for the compact branch, fixed stops and an actual relieved position are still needed. Additional parts may erase the small bound; it is nominal and not a tolerance.

A separate independent screen rejects vertical cube entry at either zero-roll h setting: all four original upper 11478 contact parts intersect the swept interior volume of a sharp centered 56 mm cube moving from center V−100 to 0. A recorded triangle point penetrates that union 7.509 mm. Neither a fitted parked mechanism nor an open parked pose makes a vertical-loading entrance.

## Replay

Requires Python 3 + NumPy, the original same-project base dd9887f and stock c5835d5 inputs, and the four isolated pinned dependency packages below. Scripts verify their manifests before import, plus the exact original R5 file content. No network or vehicle controls involved.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum --split ../qc-four-arm-11478-split-centre-support --cross ../qc-four-arm-11478-crosslinked-centre-support --ground ../qc-four-arm-11478-grounded-guide-duty)
python -B audit.py "${args[@]}" | cmp - report.json
```
