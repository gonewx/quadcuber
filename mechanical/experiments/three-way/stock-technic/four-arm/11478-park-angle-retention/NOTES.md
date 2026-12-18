# Parking angle retention: authentic candidate rejections, not a lock

**HOLD.** The parent held a genuine 43857 parking rocker at 10° in CAD and proved a reverse W-direction blocking contact. This package checks whether selected original parts can give an independent physical **angle hold**. It does not use the separate lower-rail proposal or assert that either fixture is a released design.

## Why the existing 10° face doesn't hold the rocker upright

Do not equate a face blocking a slide with an angle retainer. Its real reaction is axially along W (normal at W20, returned through W12), so it supplies **no moment around its own W hinge**. For the symmetric ideal bare 43857 the centre is one half stud from its end pivot. At the 10° park position the U moment arm under downward gravity is about 3.939 mm, signed oppositely left and right; each mirrored sign is in the **opening direction**. Only the direction is used here. There is no assertion about assembly arm mass, detent friction, motor power or external loads. A separate physical angular hold is required even before any loaded operation is considered.

## Two bounded original-part constructions tested

- **Native 6575b cam.** Exact cam key is offset by −10 LDU in its authored file; the audit rotates around that actual axis rather than around the outline midpoint. Trial support is aligned to real W-facing holes of the original U±24 and U±32 towers with a genuine 43093, picking 0/90/180/270 keyed orientations and three axial placements W14/16/18. **144** candidate mount snapshots at each held height. None has a clean host scene or a clean parked 10° scene; real tip/host obstructions include old cross16 and pins, keeper hinge/guide axle and the parked shoe. A particular cam can cut the rotor at 0°, but only while it already occupies unrelated original hardware. It is not an acceptable detent, and even a clean version would need a demonstrated fixed keyed torque anchor and release motion.
- **Outward tail on the same real pivot.** To look for a separately supported end reaction with 32523/32316 tails, hold the old pivot U±32,V40+d,W16, keep both normal 24316 keys parked, and keep the fore shoes at W8. The longer stock beam does not intersect at the selected 10° static sample. Nevertheless both native candidates, on both sides, hit the old captive **24316** on the very next 0.25° sample away from −90° (at **−89.75°**). The arc cannot reach the otherwise present 10° snapshot. Do not remove an old key to “make it work,” or use its collision as the angular hold.

The existing smaller candidate still has its positive **conditional** reverse reaction and its independent W7.9 refusal from the prior package; this is not proof of stored angular state. To progress, the independent restraint has to fit away from the old captive-key plane, physically hold a bounded angle window (including tolerance), and have a verifiable deliberate reverse release while alternate support remains. Neither an indicated angle nor a rigid interference is permission to move. No hardware action or publication.

## Replay

Python 3 + NumPy, original held h0/d20 and h13.25/d32. Immediate sibling sealed `qc-four-arm-11478-relaxed-roll-roof` and its exact source chain. The only newly read original asset archive is fixed c5835d5 `mechanical/experiments/three-way/stock-technic/four-arm/phase-spring/ldraw/6575b.zip` SHA256 `15e28057ac5cf64701dec91cad41651d79eb3a5f2e7eb674d1eca92c84ec13ad`. Optional `--root`, `--base`, `--stock` locate those exact frozen inputs.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
