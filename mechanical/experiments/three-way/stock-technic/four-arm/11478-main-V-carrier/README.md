# Separate true OEM gross V stage, open +13.25 mm — local prototype only

The original OEM 11478 aft-keeper pressure fixture is carried as a rigid local assembly. Two independent new long 3708 guide lines are at U128, W±40. Thick 32278 fixed stations at V40/V104 are tied via stock 3708 and OEM column spacers at W±48. Each moving guide uses true 6536 bores from the nominal V52/V68 pair, a 32140 elbow with two different W pins at U112/U120 and two 32278 crossbars. These furnish real U/W constraints rather than a single common hinge. A true mounting aperture exists for a prospective link; neither link, servo angle, complete rotor mounting, gross axial capture, installed motors nor new stock inventory is claimed. The extra geometric parts list represents this whole two-sided fixture, not a recommended kit.

## Direct checks

- With corrected washers outside the actual W28–44 pivot stack, the five test poses across h = 0…13.25 mm have zero unintended strict intersections in the checked pairs; the wrong W30/W42 washer placement retains its native old negative witness. These are samples for internal fit. Continuous whole-robot swing and axially closed stator ends remain outside the check.
- Intact ideal two-rail layout gives rank 5, only common V translation unrestrained. At h0 and h13.25, all three world rotations ±0.25° provoke the physical bearing/rod pairs, as contact witnesses rather than actual free-play measurements. A single missing main rail has rank 4 and the fixture may rotate about the surviving V line even though the nearby spring position still looks correct.
- At three modeled closed compensation poses and each of the normal / 1.5× / 2× past digital error boxes, bound of the new area to an independently turning adjacent square stays positive. The 2× closed witness lower bound is at least +0.6026 mm in this local coupon. No preceding carrier, adjacent real head, retaining tray or force was modeled. The box inputs are parameters, not measured variation.
- At fully commanded h13.25 and residual q −0.75, own empty roll sufficient bound at 1× is +0.3380 mm; at 1.5× only +0.0371; 2× bound negative is **not itself the proof**. The direct strict 2× test, all 16 sign corners, found four with true hard entry. For (world V−0.24, W−2.5, U roll+4°, W pitch+0.42°) the first +0.05° sampled witness at +39.30° is true +V 11478 triangle 14, [23.644158, 27.992001, 27.904483], 0.007999 mm strict interior of the ideal square. The same case on negative rotation first shows strict entry at −44.50°. Other mirror signs are in JSON. This is a sharp ideal cube, sampled signed angles only, not an actual measured onset. Twelve other sign corners are excluded for these frozen states even by the disk check; this does not cover every interior of a real tolerance distribution.
- Loss of a structural guide or either verified pressure contact must remain HOLD: ideal gravity may be balanced by a lower normal alone in a special static pose, but the upper alone cannot oppose gravity and neither isolated pressure condition proves all force/torque/movement support. No operations or recovery are authorized. Before withdrawal or empty return use physically confirmed independent custody, not an actuator still reading its set angle.

The original 11478 pressure section, both 9L eye centers and gross motion are mechanically distinct. Contingent values h13.25 or h8.75 followed by another entire-module U10 movement are input demands, not existing machine travel or an excuse to preload by servo code. All OEM assets are from the same two pinned project commits in JSON. No extra 39790 or prohibited thin all-round-hole beam is introduced.

## Replay and model

The MPD shows three separate entries: local closed, isolated normally opened, and highlighted native intrusion at +39.30°. It uses true LDraw parts from a standard library and a translucent ideal cube, not a ready-to-build powered machine.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B audit.py --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
python -B audit.py --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --mpd | cmp - OEM-gross-carrier-V-three-poses.mpd
```
