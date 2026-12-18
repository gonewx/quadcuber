# Original R115 rotor roots, rejected direct aft bridge

The one tested reduction (4×40490 + 4×32316 + 4×2780) uses original four 6558 centers R117…120 at U96, V±8, W±16 to match true same-axis W holes. The original R115 18938 axis is world U and R116 39793 retains its original pushrod guide function only. Opposed V force components over nominal pin midstations W±16 produce ±32 mm × F geometric torsion about U if a real support path exists, not measured capacity or equal load sharing.

**Locked rejection:** rigid aft-running 40490 A-axis plate at the old nominal link socket strictly crosses both rotor R115 and original stator R34 at [107.32604, 9.37772, 25.05836] in R0, and the untouched R1 64179. Four rotor phase samples (0, ±90, 180) all retain crossings of original rotor/fixed group: 22 each at 0/180, 15 each at ±90. These are not plastic pin lips or transport tolerances. It additionally occupies the actual unchanged original 32526 at all four roots; merely stacking a beam farther W has zero nominal spare pin length at the existing 6558 ends (pins and 32526 outer face both reach |W|28). Testing the W straight insertion gives native collisions; no alternative arbitrary insertion directions claimed.

In the hollow proposed connection to the main V carrier, the W-end hole of the new upright and a V-axis hole in proposed primary V40 station meet U128,V40,W±32 but have **orthogonal axes**, and actual beam bodies cross in four pairs both nominal close and full +13.25 mm opening (q−0.75). Thus same axis of rotation and local positive cube/neighbor clearance on that demonstrator do not create a physical torque path to its slides. No old frame was removed, trimmed or moved. A relocated or opposite/front-exiting torque root is structurally different and must be validated as such.

Replay original native commits dd9887f… and c5835d5… as logged in report (Python 3 + NumPy):
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
 --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
