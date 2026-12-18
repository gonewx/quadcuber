# U96 Geekservo case mounting: one OEM 55615 hypothesis rejected

Follow-up to the unchanged published U96 unloaded transmission (c5eca464). The single candidate is an intact original 55615 (Technic Pin Connector Perpendicular 3 x 3 Bent 90 with 4 Pins). This is not a claim that a different complete mount or a different case orientation cannot work.

**Real input-side approach:** Both integral W pins match the two otherwise free true holes at U112/U128,V0 of the +W 32316 input bearing. The receiver h motion (U96), real 16L shaft and U120 root attachment remain unchanged. The bracket stem/body classification uses the actual LDraw pin primitives. Excluding the named stock stem-to-bearing fits, no strict crossing was observed at h0/13.25/16, nor at 33 nominal 0.5 mm samples of the final unpowered +W16 insertion. Both imposed lateral ±0.10 mm samples find native pin-seat surface crossings, but so do the modeled nominal fit surfaces; this is not a load or retention measurement. A balanced V force pair at centers 16 mm apart may oppose either W torque sign through the two actual root seats, conditionally on physical fit and retention.

**Output-side rejection:** The genuine U-axis side hole of the 64179 case platform remains at V12,W64. The nearer of the two 55615 U-axis pins is centered V0,W64: centerline miss 12 mm. Pin reaches only V3.2 and the plate begins at V8, leaving 4.8 mm of full-body separation from the pin along V (4.0 mm even from the connector's non-pin body). Nominal axial movement of this connector or opening/closing U96 cannot close that gap. The case and its reaction never reach the support; do not squeeze, trim, assume spare inventory, or pile on unattached shims. Preserve the U96 motion evidence separately and make both positively supported signs of torque a design requirement of the next complete mount.

No appliance operated, no predecessor file or repository changed. Same original-project Git snapshots and manufacturer-family source asset archive digests are in the report. Exact module source dependencies are copied from previous frozen local source for portable relative imports.
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
