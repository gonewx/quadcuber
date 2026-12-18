# Fixed guide and known R5 frame: linkable geometry, but no rotation or travel release

**HOLD.** Uses the frozen 18-part common-foot candidate, the same 1152 native four-wing bodies at zero roll and q=0, both all h=0 and all h=13.25. Also uses the actual original R5 120-part frame at its existing coordinates (four existing 39790, no fifth). No old machine work.

### A. Stationary through-guides leave steel-sized plastic in the working space

Two real OEM 50451 rails on the diagonal existing hole axes (U,W)=(-16,-8)/(16,8) extend over V28.2…155.8, even after the tray is deliberately down. The raised or lowered tray cannot make these stationary axes vacate the cube. A centered unrounded ideal 56 mm outer layer has no penetration at 0 and at the last tested ±1.15° in the failing signs, and incurs the first scanned inward witness at **+1.20° on U-negative / −1.20° on U-positive**, at 0.05° spacing. This is an early sampled witness, not a physical angular threshold. The separate ±2° confirmation is roughly 0.125 mm on each side. No rotor permission can be inferred from seeing the tray below.

### B. Downward moving rails transfer to a different root, then hit the floor

- Adding two 32278 crossmembers *above* the R5 lower frame at V120 cannot mount even at the first static pose. The W−48 bridge first reported strict crossing with actual R5 line 61 (32526) occurs at (−59.32604,119.2,−49.37772), independently of any tray motion. Existing native pins also collide; four apparent free V holes do not make the shelf installable.
- The alternate underneath arrangement uses two 32278 floor crossbars at V136, two 32278 V-axis-bearing beams at V128, and eight 2780 joints (plus two 50451 moving shafts in place of diagonal floating 3705). Actual base anchors are V128 at U±48/W±48 (R5 file lines 52/54/56/58). Static rigid geometry leaves the added floor parts clear of the exact R5 and same four-wing CAD at both held h poses apart from named snap fits. On the common-foot cassettes **alone**, the underfixture has a 15.2 mm swept-AABB separating-coordinate lower bound over d0…40.8; this excludes penetration of the floor by rods. No installation/deformation force approved.
- Underfloor transfer is directional. The four guidebeam-to-underbeam V132 compression patches are **14.69654 mm²** each. They reach the new lower footing on the same V140 CAD support plane as the original R5 feet. The old lower beam is above the underbeam: a supporting compression route uses the common flat table, not downward face force into the old beam. The eight real pin interfaces route radial guide reactions toward the actual existing frame; original underbody touching and nominal elastic clip engagement are not proof of downward frame loading or positive anti-lift.
- On that unchanged V140 floor model the selected moving 50451 tails reach V155.8 already when high, and V196.6 when down 40.8: **15.8 / 56.6 mm floor conflict**. Even an arbitrary shorter co-linear, fixed-length solution before reaching a full V124…132 guide only has **8 mm max stroke** on the same flat floor. Full 40.8 requires at least **32.8 mm** additional unobstructed path below the old feet under that full-thickness condition. This is a limit on this geometry, not every possible support design. The d16 clearance outside the ideal cube circle if the floor were removed is not a validation.

### Physical release and sensitivity are separate

There is no independently attached, positively captured high or low stop, no actual load handoff and no hardware interlock. A physical rotor lock cannot be released unless the real grips hold, the two support interfaces are truly off the cube, the entire guide/shaft envelope clears the swept layer and real low-state restraint is captured; no software flag replaces these. The next candidate needs outboard positive guidance or a different captured side-motion architecture, not a longer straight near-axis shaft.

For clarity: a **hypothetical** 100 g verification coupon would apply nominal gravity 0.981 N, or 0.245 N per four equal supports under symmetry only (no applied load or rated patch pressure). Example independent error inputs of 0.20 mm lateral offset and 0.10° slope over 40.8 mm consume 0.2712 mm of the older 0.4 mm local cassette bound, leaving 0.1288 mm before omitted effects. This is sensitivity only: no OEM dimensions, frame/part compliance, table flatness or owner-manufactured tolerances verified. No real device start, force test or remote changes.

## Reproduce

Python 3 and NumPy; both native same-project copies (dd9887f and c5835d5), prior exact common-case, split-support and 18-part crosslinked packages. Their manifests are verified transitively. The original R5 input itself is fixed by content SHA; no network required.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum --split ../qc-four-arm-11478-split-centre-support --cross ../qc-four-arm-11478-crosslinked-centre-support)
python -B audit.py "${args[@]}" | cmp - fixed-guide-report.json
```
