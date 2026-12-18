# Relocated original OEM ring and zero-angle four-head gross-opening geometry

**Independent no-cube prototype; not a machine.** Retains the genuine 18938/18939 ring pair and original front-facing 32526 (four seats/6558 pins) in a distinct fixture with rotor center U160. The native groove/center remains in place locally, so coaxial evidence stays from the original model; no old machine part was changed or removed. The genuine forward connection U120, V±8, W±24 couples to a single vertical OEM 32525 on each W±32 face using actual holes. Proposed 6536 links offset from U120 to U128 and reach a V32 forward guide face instead of forcing orthogonal parts into the same former V40 space. This local mount does not define the stationary ring-to-base bracket or get torque from a driver.

- Each outside vertical 32525 front mount allowed the nominal ±W straight approach over 20 mm, 41 native samples with the four ring pins/L holders in place; stock 2780 fitted pin lips not claimed to rigidly snap from CAD. The actual V32 primary mounting face and native non-mated candidate meshes do not show an added crossed pair at the local sampled mount.
- Repeating full-length 15L 32278 main crossbars hard collide between orthogonal heads at zero and ±45°. On the new mount a genuine 11L 32525 centered at U80 retains all four operative U40/104/112/120 real holes exactly. Its near end moves from U12.4 to U36.4, removing no used connection. Repeating identical shortened arm geometry eliminates those original hard crossings at the 15 selected pose combinations (R parked/both closed, or directly given its already-opened ±45/±90 pose against F/B/L closed). **No rotation path is proved by those samples.** Spare stock availability was not read or assumed.
- A separate nominal **unloaded empty station**, all rotor angles zero, first operates R's lower half alone and upper half alone, then both R halves, then independent geometrically simultaneous R/L. F/B never move in this section. Both fixed-to-moving in a single wing and moving/stationary parts of other wings are screened. This is a straight parameter h ∈ [0,13.25] with the same geometry traversed in reverse, not jumps between animation states. Pairwise swept world boxes are separated by at least 4.4 mm between neighboring wings and 40.8 mm opposite. Eight/16 own-wing candidate pairs from the whole-part AABBs are discarded by swept triangle bounds in each respective single/both stage; the remaining noncandidate closest AABB gap is 0.400 mm (outer moving washer vs fixed tie spacer), not a measured tolerance or true minimum. Known matching guide and pin interfaces are marked, not asserted to slide under load. No powered control/synchronization or support transfer.
- Three earlier blockers remain: a genuine new base (lower stationary 18939 must react both torque signs), real rotor drive and all safeguards, and any rolling with cube custody. The independent 2× stress 11478 hard entry at +39.30° does **not** get solved by shortening these rear beams; 13.25 cannot be used as a loaded allow. No sequence involving a cube is released.

## Replay and native display

MPD has complete four identical arms at zero rotor angle for closed, either R half, R both, R/L both and a mid pose. Shared native submodels preserve source positions and keep the file compact. Gray is fixed for the showcased step or not selected; blue is original ring stator; yellow is the active group; orange marks contact geometry. It is a staged local fixture, not a complete base/drive. Two project commits dd9887f… and c5835d5…, exact asset archive checksums in JSON.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B audit.py --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
python -B audit.py --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --mpd | cmp - OEM-relocated-ring-empty-V-stage.mpd
```
