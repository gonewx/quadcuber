# Simultaneous two rear guides and geometric independence of the pressure path

Continuation of the same isolated aft 41677 keeper. On **each** of the two pressure sides move both actual V100 / U56 & U88 32523 shelves along the common V insertion line by the same offset. Both true V68/V84 lower holders, both 55013 axles and their aft 41677 retainers stay fully placed. Rear beams remain 8.8 mm separated in U throughout this translation. The 24 mm stroke sampled every 0.5 mm (49 poses per side) has zero new strict surface crossings **only when the later upper parts are absent**: V106 outer tie collars, rear 6536 pressure eye seats/pins and rear eye axle/collars, and shock cylinder. The lowered piston and earlier holder remain. With later fittings already present, at a 19.5 mm stand-off both stock rear beams already strictly cross the upper U64/U80 V-pin half-bushes (39 blocked sampled stations per side). No separate removal of one V68/V84 bearing needed in the positive geometry; no full assembled refit/test claim.

The axle flange tests give the two bracket pairs (inner 3.20 mm clear/touch, 3.25 mm strict; outer 0.80 mm clear, 0.85 mm strict). This justifies comparing about 4.05 mm end-play as a **geometric bracket** (sum of clear sample endpoints 4.00 mm; sum of first strict samples 4.10 mm), not a measured or continuous tolerance. In the new rigid, wheel-free 11478 assembly, independent axle positions [-3.2,-1.6,0,+0.8] mm and five independent pressure settings (−0.75, −0.39874, 0, +0.42660, +1.00 mm) leave the current rigid 11478 support plane coordinate and actual 9L native eye spacing unchanged at fixed q. Every moving 40490 bearing still receives a full 8.00 mm plain-key section; no sampled hard shaft intersection with jaw, spring rod or cylinder. No equality of true first-contact force, friction, loaded lost motion, retained spring rate, load handoff or operating reliability is implied. Only stage separation, not an attachment, positive motor actuation or fold-back route.

Two controls are distinct: a local independently supported qV compensation stage, and a structural extra opening/retreat carrier moving both stators and pads together. Native 9L must not be asked to provide main opening. Gross demand candidates 13.25 mm normal or 8.75 mm normal plus U10 mm carrier retreat account for an uncommitted −0.75 mm residual q; neither is proven physical on the original machine.

## Replay

Same pinned `dd9887f…` native mechanical input and `c5835d5…` stock asset archives, digest in report. Python 3 + NumPy. No remote or hardware changes.
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
