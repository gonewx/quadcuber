# Four relocated wings: actual ear drawing, one OEM stop, and the passive start gate

**HOLD: no installed servo, no two-way case retention, no tray-and-gripper start.** Same independent zero-degree CAD, same 13.25 mm nominal gross gap. The added sample is one genuine axle candidate, not a full machine or validated new bill of materials. No physical operations or controls.

## Manufacturer ear and actual pin are distinct

The [JiBei DP3009-01 JM9G Rev A specification, page 5](https://nettigo.eu/attachments/589#page=5) shows the side ear we are attempting to engage: along V, a 4.80 mm bore with U-column spacing 32 mm. The four front ears have a separate 32 × 8 mm pattern oriented along W. The printed side view calls out three 9.60 mm W bands, but does not dimension the V-axis bore's W coordinate or tolerance. No per-feature manufacturing minima/maxima, snap recess, actual case interior or owner's exact model are available. The supplied two stock 6558 use U76/108, W88 and the V axis; the real CAD lip radius is 2.60007 mm at V−7.2. Comparison to a 2.4 mm *nominal* side bore radius is not a snap-fit, elasticity, or pull-strength test.

On the picture only, the rough visible center is about 13.50–14.25 mm behind the output shoulder, used here as a sensitivity illustration and **not a drawing tolerance or rejected hardware fit**. At proxy shoulder W72.4 that implies W85.9–86.65, not a guaranteed W88. Moving the illustrated shell until those centers coincide would leave only 3.10–3.85 mm nominal overlap with the unaltered 59443, versus the old proxy's 5.20. No manufacturer minimum coupling or retaining force is qualified. Do not move the case or select new drive lengths based on this picture ratio.

## One real axial stop is not two

Single study BOM delta: test **one stock 55013 (8L axle with stop)** in place of one ordinary U-axis 3708 on one wing, and omit its two independent loose collars in this test. Preserve U/V/W axes, real carrier bores, rocker and travel. Place part origin (U100,V12,W64); flange occupies U131.2–132.0 inside the actual 6536 counterbore, rather than treating U132 as the hard shoulder. A +U-side approached 80 mm path to the shoulder yields no unexpected nonmating hard crossings at 161 stations. Named bore fits are logged apart; the true flange collides with the counterbore at −U0.05 mm and not at nominal or at +U0.05/+0.10. At +U80 the shaft tip is at U148.2, outside the last captured U bore. Reversing the modeled insertion therefore supplies an escape when opposite loose bushes are not treated as fixed capture; it does not make a bilateral latch or full physical service sequence. Relative to the two real V bearing rows 32 and 104 spaced 72 mm, the proposed 55013's total physical CAD span 63.8 mm is insufficient even to reach both row center planes. The current W48/W56 50451 ground axles retain their own unverified signed axial restraint. This case retention is separate from both powered axes and does not lock the h carriage under power loss.

## Earliest supported step, same new geometry

At the required *initial* all-zero-angle, all-h13.25 position, overlay the 100 native moving parts of the old D high tray at their existing coordinates, no old frame invented. The first reported strict pair already intersects statically: R:+1:pin40 **32054** against original R_bridge_native_web **32140**, at **(42.2172, 52.4, 0.9184) mm**. Additional listed collisions independently reject using the old carrier as-is. Its true 32524 planar deck patches against the sharp 56 mm ideal cube's V28 are approximately 124.009 mm² each, not force/strength or connection to the new base. Moving only the new straight carriages through h13.25→13.00 *without* that tray is an entirely different result: 8.4 mm continuous separation lower bound by AABB from the centered ideal cube for those carriages only; curved links are excluded from that bound. Do not convert this into a supported passive first step. Ear fit, both signed capture directions, actual seated high support with its force path, a still-held initial position and both independent end stops must all be true before closing onto a cube. No tray withdrawal or powered command is implied.

## Exact replay

Same-project roots dd9887f and c5835d5 only; the four derived sibling artifacts are pinned by SHA (three report files and the common study's source/content manifest). The web drawing interpretation is explicitly a separate stated input, not incorporated as native mesh. Python 3 + NumPy.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
 --base ../root-quadcuber-qa/frozen-dd9887 \
 --stock ../five-cad-next/baseline-c5835d \
 --common ../qc-four-arm-11478-common-case-datum \
 --six-proof ../qc-four-arm-11478-relocated-ring-root/report.json \
 --drive-proof ../qc-four-arm-11478-geekservo-paired-gross/report.json | cmp - report.json
```
