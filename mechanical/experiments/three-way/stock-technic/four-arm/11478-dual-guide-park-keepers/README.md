# Dual guide and parking keeper: a nominal geometric improvement with a binding counterexample

**HOLD.** A second physically separate stock guide can limit roll in the exact frozen geometry, and a separately pivoting parking keeper can oppose reverse W motion at its held angle. The added guide is badly sensitive to alignment in rigid CAD and the angular keeper has **no demonstrated positive latch at 10°**. These are not an assembled mechanism or permission to move the original cube/robot.

## Original pieces retained, actual change

Both prior fixed-height trial configurations (h0/d20 or h13.25/d32), zero roll/q0 old wings, R5, previous working/backup feet, and eight-millimetre W travel are unchanged. Each front 18654 and its formerly dangerous V-direction 2780 still move together exactly as before. The moving U cross beam **changes from 43857 to a 32523**, retaining its true middle joint and outer 15100. The new inner 15100 is mounted at U±8, V32+d, alongside the previous U±24 guide; a stock 3705 and 32123a run through the existing anchored 32140 at its real U±8 end hole. Thus the two W journals are **16 mm apart**. No new 39790, fake friction-geometry ring, altered OEM material, or changes to shafts of the four arms.

- At the unchanged held tray plane (0) and with the tray independently held 0.40 mm above it, 648 nominal samples per setup (one side at a time, other side held at 0 or 8) find no nonmating crossing in W0–8 with the parking arms properly open at **−90°**. At 0° the parking arms already obstruct the traveling bracket; the geometric plane at tray height zero does not provide operating load clearance. The 0.40 mm held tray offset is a test state, not a force test.
- At W0/W4/W8, forced ±0.10° roll about the original outer circle strikes the added 3705 against the inner 15100. This is **not** a measured angular play or a stiffness advantage. The two rigid guides are a very sensitive alignment constraint: at those three stages, moving only the inner stationary shaft in either U or V by **±0.05 mm** gives strict native interference against the real eye for both sides and both signs. No robust ±0.4 mm fit claim. An appropriately floating secondary bearing or a true dual-sided flat keeper with verified running room is still needed; the exact passing zero alignment is not a physical acceptance band.

## An independent proposed parking barrier and the false-state tests

A genuine 43857 pivots around its own 2780 at U±32/V40+d, on the existing inner W8 tower hole, **not** on the travel shoe. It moves in the U/V plane with a W-axis. At actual W=8 the tested angle path −90°→10° reaches the block without a rigid clash. Held at 10°, its W20 front plane overlaps the traveling 15100 by **0.77008 mm²** and its W12 rear face transmits axial compression into the fixed original tower over **10.99014 mm²**. Neither area or press-fit provides a calibrated load or tells us what holds the parked angle.

- W8→7.95 returns into the actual reverse blocking face when the arm is physically held at 10°. When the same arm is released to **−90°**, the 0.05 mm sampled reverse path is nominally clear. At the false “open 0°” branch return instead hits by W7.55. At 15°, the keeper itself strikes the guide even at W8. Finite held samples indicate 6.25°–14.75° for this bare restraint, not a rated allowable angular band. A side already at W7.90 refuses the proposed closure at **6.25°** (the other side may be exactly W8). Both sides require distinct real state checks; a reported position, motor current or the other keeper is not authorization.
- The tried small stationary angular-stop addition, using original **42610** on the proposed 3705/6536 support, is rejected: the actual rim hits original tower/keeper at 10° and its support axle cuts the parked cantilever and residual pin. It is not a supported latch. There is no positive angle holder in this model, and the 32123a shaft collars' axial strength is not assumed.
- Keeping no powered behavior or imaginary software detector, repeat the held tray lowering diagnostic. Both cartridges truly at W8 retain all original pins and encounter the lowered 11478 catch at **4.05 mm**. An unparked side presents its actual pad first; if its pad is the detached failure but its pin stays at W0, that same original pin stops the tray at **0.85 mm**. No failure result grants permission to descend.

## Deterministic replay

Python 3 + NumPy. Sibling `qc-four-arm-11478-recoverable-front-cassettes` and its pinned native sources; no new remote assets or repository changes. Optional `--root`, `--base`, `--stock` resolve the same frozen inputs. Results contain native geometric meshes/point references only, no physical testing or powered commands.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
