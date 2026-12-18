# U96 paired OEM mechanical opening transmission; no installed Geekservo release

This is the new, independent relocated-ring zero-angle fixture, not the user's originally deployed arm. The actual selected stock 32056 arms use genuine centers 16 mm apart and face opposite directions on one OEM 50451 16L W shaft. Two stock 32525 rods use genuine 80 mm end-hole spacing into the unoccupied U96 round receivers, one per moving half. Real 32316 outboard plates have W-axis receiving holes U96 and U120: the first is the crank shaft bearing, the second pins to the relocated 32525 root. Existing U112/U120 moving corner pins are untouched. The first U112 proposed layout is recorded as rejected (occupied corner pin, real 80 mm link vs V32 carrier collision, crank pin vs original-stock forward root), not reused.

## Three deliberately separate gates

1. **Motion envelope for the linkage alone.** The end positions for h 0 to 13.25 mm are −8.70318618° and 39.62811444° (relative swing 48.33130062°); no operating interval or PWM endpoints of the user's motor are inferred. 65 real mesh samples from h=0 through 16 mm at 0.25 mm spacing showed zero non-mating hard intersections for the new links/supports against the local fixture. Both directions retrace these same discrete poses. The extra 2.75 mm of sampled local linkage is only a geometric interval, not a physical hard-stroke margin, surround clearance or continuous transport proof. Opening at h>13.25 and rotating here are not released.
2. **Staged native parts, separate from press-fit and case holding.** In the stated unloaded stage the 50451 approaches the installed pressure/fixture from external +W in 129 samples (coupler not yet present), then 59443 2L from +W has 35 samples; receiver 2780s have 33 samples each in their signed W directions. No unexpected strict crossings in those isolated samples. Pure axial fit/lip versus actual installation force, complete sequence (including body fixture) and axial-retention performance remain outside the claim. Actual shaft tip W63.8 and native joiner W56–72 imply a raw 7.8 mm nominal engagement before chamfer. Pinned manufacturer-family datum says 5.6 mm male axle on the reference variant, not a measured claim about the owner's unit. The manufacturer's ear geometry and current old approximate depiction are not practical motor clearance validation.
3. **Ear support and power loss.** Use original mechanical ear scheme as conditional model: true 64179 rectangular platform and two genuine OEM 6558 short-end-down pins; projected ear U76/108 have 32 mm spacing. The positive-V support plate and input axis are measured from the placed native plate and old approximate circuit shape respectively; the original user servo variant, full mount drawing and cable clearance are missing. The direct platform does not demonstrably attach to the existing bearing-frame rows (different axes/actual offsets); do not let the cross shaft carry the housing reaction. Independently, this crank is nonsingular and geometrically reversible at both evaluated positions: no original-component positive lock in the layout. Actual motor gearbox friction, unpowered holding and power cutoff are not measured and should not be inferred from an ideal virtual-work number. **Independent real lock or already validated other custody is required before any cup/tray handoff or load.**

A clean 64179-only approach (41 +W samples) is not a housing support: the nearest genuinely fixed local mesh shows 4.4 mm axis-bound separation. The case's plate ear coordinates U76/U108 and bearing row U96/104/112/120/128 differ by a 4 mm offset modulo the 8 mm grid and the axes at the named interface are orthogonal. Therefore this plate is **not** a mount. The old rough case datum predicts W72.4 vs joiner W72.0, nominally 5.2 mm overlap if variant matches; do not silently replace this with the 5.6 mm standalone datum or count it as actual insertion.

Current engineering status HOLD: local unloaded geometry, nothing is wired, powered, certified or pushed. Shared project assets and native component archive hashes are embedded in report only.

## Replay

Use Python 3 and NumPy. Both input checkouts are fixed to the two previously approved project snapshots (dd9887f… and c5835d5…).
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
 --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
