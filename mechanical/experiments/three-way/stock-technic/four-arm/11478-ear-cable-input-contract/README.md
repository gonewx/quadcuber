# Common datum: factory-ear limits, optional parked cable corridor and six-to-65 input join

Independent read-only evidence join. Existing same-project immutable inputs: native OEM commits dd9887f/c5835d5 and exact report SHA for relocated six modes, U96 65 samples, fourth common-case datum. The physical user machine is neither read nor operated. The new case sample includes true 64179 and 6558 seat positions/insertion, not the manufacturer ear material, cable fixation or the owner's servo geometry. DP3009/JM9G family nominal exposed 5.6 mm and geometrically overlapped 5.2 mm under the selected old approximate shoulder are different numbers and neither is a measurement.

## Verify the few things this source actually says

- The unchanged pressure transmission q(h), two independently verified case-support directions, and load loss are distinct. Both input endpoint derivatives are nonzero in the ideal model, which means no geometric self-lock. This cannot predict how the actual gearbox resists power-loss backdrive. Case bracing does not lock the main opening carriage. Do not transfer a cube or retract independently required support without new positive custody evidence.
- The **conditional** rear exit window is U88–96, V−4…4, W101.4–103.4 relative to the example parked motor. The sample center path exits +W 12 mm, turns +U on a nominal R12 path and runs 8 mm farther in +U. Plus even 5 mm cable radius, the whole sampled curve support envelope includes a 0.05 mm chord-error margin and has at least 4.35 mm AABB separating coordinate against modeled full-drive stationary fixtures and pure 0→13.25 V travel of the same four-arm nominal rig, with all rotated structures parked at 0°. Radius 1.5 and 3 mm cases have 7.85 and 6.35 mm lower separating coordinates. It's not a measurement of minimum bend radius or actual separation; it excludes the intentional exit overlap into the selected case proxy itself. Among local native U96 drive shapes at 65 snapshots the lower value is 24.35 mm; the four combinations using per-part unions of all 65 sampled drive shapes give 19.15 mm. The latter still **only bounds those discrete positions**, not unmodeled curved drive swept motion or whole arm roll.
- With the physical wire exit, actual bundle OD, strain/relief clamp, fixed-side harness anchor and service-loop length unknown, the installed route remains HOLD. One end of these boxes is not anchored to a model of an actual stationary base. Real ear fit, two signed static reactions and loaded layer operation are not certified.
- Six selectable zero-angle geometry states and the 65 anchor rows are joined by h in mm, no electronics command. Nominal 13.25 is row 53 (zero indexed); mid 6.625 is not any 0.25 grid row. Because U96 links both case-side pressure carriages, R-only +V and -V are diagnostic single-half displays, not producible by one powered paired input. R/L simultaneous arcs would require separate actual wing inputs and measured synchronization before anything powered. Rows beyond 13.25 are CAD diagnostics only. Script emits no command.

## Replay

Set the same three frozen source paths. NumPy only plus original assets. Use the final common datum report, not a staging file if that package is still being generated.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 \
 --stock ../five-cad-next/baseline-c5835d \
 --six-proof ../qc-four-arm-11478-relocated-ring-root/report.json \
 --drive-proof ../qc-four-arm-11478-geekservo-paired-gross/report.json \
 --common-proof ../qc-four-arm-11478-common-case-datum/report.json)
python -B audit.py "${args[@]}" | cmp - report.json
python -B audit.py "${args[@]}" --csv | cmp - zero-angle-h-samples.csv
```
