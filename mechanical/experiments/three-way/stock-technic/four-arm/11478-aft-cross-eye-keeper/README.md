# Aft dual-cross-eye shaft stop and two-stage input contract

Original-part 41677 is a genuine dual-cross-hole thin member, not a prohibited thin round-hole beam. On both V sides replace the two original 3713 tie spacers near V92: a true 41677 spans original tie U48 to guide U56 and U96 to guide U88 inside the aft V88–92 window; a true 32123a lives in V92–96 **only on the fixed tie** for stack spacing. The keeper is supported by the actual 43857 stations and the essential original V100 rear shelves remain.

## Actual local evidence and assembly order

- The 55013 axle head inboard shoulder first nominally lands at 3.20 mm inward travel on 17.13937 mm² of mesh-derived positive pressure area. The 41677 passes that load directly onto the V84 fixed guide over 26.32770 mm² real coplanar patch at its own V88 entrance. The head region only strictly overlaps the keeper at 3.25 mm inward and the separate V100 rear wall at 0.85 mm outward, first sampled at 0.05 mm spacing. These different physical faces are not friction on the spacer. The clear flange samples bracket about 4.05 mm total geometric travel, not a measured dimension/tolerance.
- Actual axle and tie cross flanks show eight triangulated nominal crossings at the intended stock keys. The close-neighborhood parity sample, axial contact and intended interference are reported separately. Do not replace the 3.20 mm true flange stop by the flank's 0/0.05 mm crossing; do not treat a finite no-interior sample as certified no-bind fit. Force, complete manufacturing tolerance, press/withdraw and retaining the tied housing are unmeasured.
- For each shaft, the rear-open stage contains 73 sampled poses of pre-threaded shaft and keeper along the true axis with no crossing against retained parts tested. With V100 fitted before this step the keeper itself hits it 15.5 mm before seating. For each stock V100 shelf alone next, 33 samples showed no crossing against the seated shaft, keeper and already installed tie/liner, before the intentionally deferred upper hardware. This is geometric order evidence only; it excludes certain simultaneous/later pieces, physical fitting, reversibility and full enclosure mounting.
- For tested pressure positions −0.75, 0 and +1.0 mm, shafts were checked at each clear-side axial bound and receipt position without pushing the rigid moving 11478 local assembly. Correct shaft orientation & W guide reaction cannot be substituted away with a spring or PWM.

## Two separate motions

1. **Local V-only compliance**: two independent pressure outputs on the true V bores. For the historical model, −0.75 to +1.0 mm bounds enclose ≤0.427 mm of geometric correction; they are examples, not hardware tolerance. Stop if either independent normal reaction goes missing, if clamp torque direction slips, or if true layer-angle/clearance are inconsistent. The spring acts along V; the true two-point guide accepts W reaction. Friction, material marking and loaded contact still have to be measured.
2. **Gross rigid-carrier withdrawal**: translate the entire holder (both rods, shoulders, stator and preload) as one independently actuated geometry. If local correction may remain −0.75, nominal gross +13.25 mm of normal movement gives the same geometric released plane as earlier net +12.5. The alternative net +8 mm then whole carrier +U10 mm needs gross normal ≥8.75 mm then the separate +U coordinate. Both are proposed controller/frame inputs; no existing drive stroke, second carriage, coupling, release path, load handoff, chamber clearance or motor count was demonstrated. There can be no roll until release and custody are verified on the same hardware and the final geometry is cleared.

## Replay

Same two frozen project inputs, check `SOURCE-SHA256SUMS` and the emitted OEM archive hashes. No repository change or apparatus operation. Python 3 + NumPy:
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
