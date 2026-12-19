# Four-arm V104 independent jaw travel under frozen bias

Status: **HOLD**. The original design has not been changed. This is a sizing screen for the next all-stock redesign, not a demonstrated mechanism or solve.

The previous R V104 test held each jaw's initial adjustment fixed after first contact at 0°. With the two frozen signed W/roll disturbances and common V/pitch disturbance, the first checked turning angles already showed one jaw leaving the intended layer while the other penetrated the ideal face.

This follow-up uses the same model and independently solves each pad position along its original local guide at each angle. The target is a sharp ideal 56 mm cube and the cube rotates about its own world U axis. The head-frame error is applied after the commanded rotation; the cube and tilted head are not forced to co-rotate. At each of 22 states (two signs of bias, eleven angles over ±90° including 0°, ±0.05°, ±1°, ±10°, ±45°, ±90°), the solver first found pad tangency then scored the actual native part meshes near the target and uncut remainder. There were no strict ideal-cube mesh clips at those states. This does not verify continuous geometry or physical contact force, backlash, guide retention, material strain, stock packaging, tray custody or neighbor safety under torque.

| Quantity in those states | Result |
|---|---:|
| Independent local pad travel q, min / max | −1.117706 / +1.403782 mm |
| Largest absolute difference between two local travels | 2.521489 mm |
| Largest absolute half-difference d | 1.260744 mm |

The q axes are local and opposite in machine coordinates. If a single servo drives the common closing displacement, a mechanical candidate is a floating equalizer with a center pivot and separate articulated links. Express both outputs in the same closing sign convention before mapping d to the actual mechanism. At an 8 mm lever radius, the measured model span corresponds to roughly ±9.07° of equalizer rotation and ~0.10 mm of transverse end motion (which a pivoted link must accommodate, not a rigid slider). A longer 16 mm radius roughly halves rotation and transverse error but doubles end-pin spacing. Stock pivots/links, physical motion limits, clearance, preload, measured backlash and behavior when one jaw jams remain to be designed and checked. These CAD demands are not real part tolerances or pass thresholds.

Exact independently computed local JSON SHA-256: `8dc703a63251cac749734dbf8eb4e4c9d48a97d050292b73ac93749ff5e72a0a`. This note does not redistribute dependent geometry.
