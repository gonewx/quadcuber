# Distinct orthogonal, shouldered opening stop on a real original tower

**HOLD: an angular anchor is missing.** This one construction is different from the removed W-axis 42610 and old 87° 6536 keeper/withdrawal experiment. The new body is a perpendicular connector to the **fixed** U±32, Vd+56, W8 40490 bore, not tied to the moving short keeper or the old Vd+48 pusher. No lower rail or other trial stop placed in the model. Frozen frame, actual front cantilever, keeper hinge, both original 24316 and both W8 shoes stay present; both h0/d20 and h13.25/d32 checked.

## A real native shoulder and useful contact sign

Three original parts per side: the stationary tower bore receives one **43093** from W−; its keyed leg receives the **6536** whose round eye is 8 mm offset toward U24 and whose eye axis points approximately down/up V. A **32054** seats with its genuine shoulder on the 6536. The genuine rigid planar patch on this shoulder is **8.32736 mm²** in CAD; this demonstrates the contact plane, not stiffness, seating force or rated load.

At the **true full shoulder seat** and block clock **±9.0°** (mirrored), all original components including the front cantilever are statically clear at the keeper's 10°. The opening side first intersects short 43857 at **7.50°** on a 0.05° mesh sample, above the 6.25° functional gate and well before the earlier 6536 wrong-side case. Low right contact [23.794303, 62.550764, 16.931447] mm. The tested 8.25..9.25° clocks give first opening contacts 6.55..7.85°; 0° is quiet but does **not** engage by 6.25°. Closing direction through 14.75° is not arrested by this unit. The isolated cap below does not imply that the old negative-W shoe reaction is redundant.

**Decisive missing link:** With the real pin/old round hole installed, the whole 9° assembly has an unobstructed sampled clock path down to 0° (0.25° sampling) while the original rocker remains at 10°. The approximate downward reaction near U±24 has an 8 mm arm about the U±32 mount and points **toward loss of the useful clock**. The orientation is therefore only held in the drawing; friction, the round hole and the true shoulder do not arrest that rotation. A physically attached second, noncoaxial locating/torque path is necessary. Do not use the ±9° position as a safe stop.

## A bounded, reversible segment of the real parts

At that held phase and with the short rocker still at 10°, the 43093 alone can move **−W32 mm** in 0.2 mm steps (161 poses) without unintended mesh intersections. After its modeled removal and while supporting the **complete** 6536 + 32054 independently, the complete unit can move **+V32 mm** in 0.5 mm steps (65 poses), each tested pose free of unintended crossings. This is a reversible geometric segment by reversing the same nominal transforms, not fabricated evidence of full removal below the machine, sufficient tool clearance, retention, pry force or a real guide. Do not release the unit to fall.

Other paths provide a check: +W on the mounting pin reaches the original outer tower at +9.0 mm. Moving the complete unit upward encounters the actual keeper at 0.5 mm, towards +W the old moving carrier at 1.5 mm, and −W an original tower at 0.5 mm. Trying to pull the cap alone upwards in the seated arrangement hits the original keeper after 0.25 mm. Into its round eye, the collar-body hard crossing is separately verified by extracting only the native flange geometry from a fitted pin model (0.45 mm sample), not as a safety stop via rigid penetration. The prior +W8.2 procedure is not part of this model and still needs independent stationary support.

No physical loading, electrical action, operation or publication. Geometry does not lift the HOLD.

## Frozen replay

Python 3/NumPy, immediate sibling frozen `qc-four-arm-11478-park-opening-rim` and its exact already-fixed dependency chain. It is provenance only; none of the earlier proposed rim, latch or lower rail is merged into this assembly. No extra part meshes needed.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
