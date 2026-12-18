# Common OEM Geekservo holding datum around the unchanged U96 experiment

Independent fixture only. Does not change the original machine, add a servo operating range, or allow loaded turning. This is a new supported ear-platform layout, not a shim for the previously rejected 55615. Starting from actual unused native holes on the positive-V primary 32278, U128/W48 and W56 at V32:
 
- At W48 exchange the old 12L stock axle for a genuine 50451 16L on the same V line. At W56 place a second same OEM size in the existing genuine native hole. Report preserves the old V32/V104 bearing locations, original intermediate fixed spacers and collars where they remain; the front V26 spacer occupies the original contact plane. New 32140 integral thick stops sit at V4 and V20; their two V axes are fixed 8 mm apart in W rather than one friction point. Original native pins on the independent ear plate are not used as imaginary shaft support.
- V12 genuine 6536 on the W56 shaft has an orthogonal native U round hole at W64; a real U-axis 3708 can receive the true middle U-side aperture of the stock 64179 platform. At V8 and V16 the 64179 presses genuine planar patches on 32140; those are 16 mm away in W from the U line and react the two signs of casing rotation about U. The sign-specific frontal studies neither measure assembly force nor identify the installed user's servo. Positive W-axis motor reaction still requires a real structurally captive tie: plain 50451/3708 with 32123a is not guaranteed axial release protection. No force/torque number is inferred.
- Safe-local motion and shell/assembly checks are separate from load transfer. Tests do not approve the manufacturer's real horn/ears or wires, a powered input, spindle wiring, rotating clearances with cube, or custody on power loss. The independent common base / whole-machine actuator and safety/feedback remain open. Do not disassemble any old machine based on these CAD sequences.

### Retention, drive-house and reversible stages

The native original W48 stack tests retain the V32 and V104 bridge meshes and V40/52/68/84/96 spacer meshes and the V110 collar with zero coordinate changes. The former front 32123a remains exactly at the V24–28 nominal stop (same actual shape, 3.55×10⁻¹⁵ mm floating representation difference), now next to genuine additional V4/20 support and not put on top of another axle. Original 3708 withdrawal +V88 and stock 50451 insertion −V120, with the named end collars off and stacked bearings and spacers independently positioned, were clear at 0.5 mm samples. Reverse this order for nominal empty service; temporary supports, real clips and physical load were not demonstrated. The 64179 platform seats and withdraws by −U approach only in this nominated alignment; a +U feed collides. Its independent cross axle was clear at 97 samples per side; both individual ear pins and U-end collars also had no unexpected sampled crossing. These directions do not establish any motor case shape or cable clearance.

True 64179 face patch areas at V8 and V16 are 5.079 and 10.904 mm². The signed −0.25°/+0.25° geometric casing perturbations about the W servo axis encounter the corresponding patch, not both at once; does not establish strength, the manufacturer's ears, a captive axial tie or load transfer. Twelve zero-angle neighbor/opposite h0/h13.25 endpoint combinations remain free of new strict native intersections. Earlier unchanged empty continuous multiwing stage and old drive's 65 samples are separate evidence; we did not run the current package with a cube or live control.

## Replay

Both inputs are original same-project snapshots dd9887f… and c5835d5…; exact imported source hashes appear in the report. Python 3 + NumPy.
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
 --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
