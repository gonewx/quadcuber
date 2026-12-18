# Open landing bed and captive keeper, original Technic only

**A real no-through-shaft landing concept and nominal captive keeper; still HOLD for operation.** Keeps the 8 OEM tray parts, the same 1152 zero-roll/q0 four-wing pieces and the known, unchanged R5 120-piece bottom frame. No new 39790, drilled part, loose shim or software-as-stop. Each fixed configuration is modeled independently: held all-h0 drops the tray by 20 mm; held all-h13.25 drops it by 32 mm. These setup choices are not an operational height change.

## A truly open load path

The LDraw [33299b original part](https://library.ldraw.org/parts/5983) is labelled “Open Central Axle Hole”, but it still has an axial closed cross section at the relevant band; do not interpret it as a radial docking fork. The older two captured short rails also cannot pass through the tray's closed eyes during pure vertical arrival. This design instead uses two separate **stock 32524 flat receiving rails**, normal to downward V, with nothing piercing the eight-piece tray.

- Each lower 32523 tray foot has **46.88823 mm²** nominal projected planar compression against its own receiving rail at V64 (held closed h0 setup) or V76 (held h13.25 setup). Each rail-to-crossbeam patch has about **14.69654 mm²**, each crossbeam-to-oriented 15100 ring patch **8.32736 mm²**. The four tower/eye stacks and unchanged lower guides return to the actual four R5 outer roots and the common V140 floor; axial/elastic clip force, stiffness, real uneven tabletop and load transfer are not measured. No part was permitted to fall freely to those seats.
- At the matching held h endpoint, under the same static original wings, the open lower bed passes the nominal drop. Its conservative continuous AABB lower bound reaches **zero** at the intended face-on-face contact, not a positive preload/tolerance. Numerical geometry cannot indicate whether both feet actually carry weight.

## Keepers and a nonremoved local latch, two actual part comparisons

The first one-pin **32523** keepers hit original L/R 11478 hardware at the **75°** sample in both setups. Opening farther is not an acceptable ramp. At nominal closed they stop a modeled upward tray shift of 0.41 mm, but an unconstrained hinge can turn away: the 1.0 mm lifted trial can have no strict intersection when that first keeper swings open 5°. This is not a positive lock.

The longer two **32316** rockers place the independent latch line farther outside at U±32, with a real hinge line at U±24. Anchored towers and receiving bed remain fixed in both physical configurations.

- The true **32054** gives a nominal **zero** opening margin: tip exactly W4 at the +8.0 mm park, and +8.02 already hits the outer tower. Do not use it to promise a tolerant return.
- The authentic **24316** has a small real kinematic window. At W0 the flange hits the inner fixed throat on a −0.05 mm trial. At +16.8 it is still clear, +16.85 hits the far throat. Nominal park +16.4 leaves the tip at W4.6: **0.60 mm past** the keeper face W4 while the pin still crosses the stationary guide. At W0 a +0.5° hinge attempt hits the actual inserted axle. Thus the captured shaft, not annular friction, supplies the signed end hardware, and the separately engaged stem supplies angular blocking. This is nominal CAD capture, not retention force or endpoint feedback.
- In both held configurations the complete fixed alternate fittings have no strict nonmating hits, no part below V140, and the 24316 0→16.4 scan (0.2 mm stations) records no unintended hits. Given the bolts at their modeled park, the rockers have no detected unintended hits through the tested 0→60° samples. At 60° the cassette's complete nominal drop has a sufficient **0.40 mm** bound to the open guard. A real positive 60° stop has not been built; no claim covers sliding loaded, 60…90° or simultaneous drive.

## Order and boundaries that still prevent installation

This is a conditional mechanical sequence for review, not motion commands. First establish independent support for the actual cube and for the empty tray; keep it until **both** lower pressure faces genuinely bear, at the intended height. Bounds and lock pins cannot certify left/right load state. Await actual confirmation before closing. Close the two physical keepers only after both sides sit; advance both still-retained original 24316 into the true rocker holes, then independently verify end positions. Reverse only after the receiving/return support is proven physical and present; verify both shafts retracted and both keepers actually open. **The model can have both keepers and bolts closed with no tray at all.** A closed indication is therefore not evidence of two-side bearing, actual workpiece seating or permission to rotate. No stop angle/load measurement, installed keeper return power, forced insertion or user device work.

## Replay

Python 3 + NumPy. Requires the same pinned dd9887f source checkout and c5835d5 object set, prior common/12-piece/18-piece/grounded/swing/short-rail packages. Exact parent manifest and original R5 source are checked. The 24316 is copied at replay from the original project’s native CAD asset on c5835d5 and SHA verified. No downloaded screenshots or synthetic CAD meshes used.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum --split ../qc-four-arm-11478-split-centre-support --cross ../qc-four-arm-11478-crosslinked-centre-support --ground ../qc-four-arm-11478-grounded-guide-duty --swing ../qc-four-arm-11478-outboard-short-swing --rail ../qc-four-arm-11478-compact-two-height-rail)
python -B audit.py "${args[@]}" | cmp - report.json
```
