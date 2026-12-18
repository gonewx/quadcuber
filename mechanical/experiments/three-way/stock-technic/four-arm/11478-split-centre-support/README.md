# 12-part split center support, original Technic only

**Geometry passes this local comparison; physical handoff stays on HOLD.** Replaces the rejected 64179 *concept* with two independent centered cassettes and no member through the cross-layer jaw corridors. No old machine change. The new CAD uses four 32316, four 62462 and four 3705, all original Technic geometries. Availability in user stock is unknown.

- Each raised cassette's centered 32316 deck has **85.449 mm²** modeled planar area against the ideal 56 mm bottom at V28, in W intervals [−11.6,−4.4] and [4.4,11.6]. Across four local columns the compressive path is deck → actual 62462 annulus at V36 → lower 32316 foot at V52, each modeled contact **10.461 mm²**. Each 3705 enters from underneath through three true aligned bores by a nominal 32 mm feed (65 points), ending within V28–60 and not protruding into the modeled cube. The bare axle is not positive pull-out retention; material stress, real compressive capacities and foot fixing are unproven.
- If two fixed coplanar bases actually support these feet, both deck patches straddle the centered ideal cube's center of mass. With only either one left, centered weight cannot balance without some independent reaction because W=0 lies outside its entire patch. Do not lower either cassette before the real grips have already taken and retained the load. No non-overlap handoff is authorized.
- With the exact 1152-piece new four-wing common fixture (R/L/F/B zero angle, q0, either all h0 or all h13.25 held), either cassette can independently translate +V0→40.8 while the other is anywhere in that interval in the nominal CAD. Actual part swept AABBs have a **0.40 mm** minimum sufficient separating coordinate versus the wings, and a **8.0 mm** cassette-to-cassette W separation. This is a zero-angle, rigid, no-error proof at the two fixed travel endpoints h; it does not approve continuous changing h at the same time, any wing roll, unknown fixed guides, or wiring. Conservative clearance alone does not establish tolerance: at 0.4 mm of unfavorable projected error this lower bound is exhausted.
- At d16, the tray begins at V44, geometrically outside a centered sharp cube's entire nominal Y cross-section swept by any horizontal-axis ±90/180 layer or whole rotation by **4.402 mm**. This checks the tray against the cube only, not a working machine. In contrast an ideal F-layer at ±0.1° already intrudes the raised positive-W tray; both seats must be down before any layer motion can even be considered. Do not deliberately drive a layer with one cassette up.
- The new feet's geometric high and proposed low faces are V60 and V76. Fixed measurable stops, true guide and base anchorage, fail-safe capture and transfer hardware have **not** been built or substituted with virtual alignments. The preview is five independent poses of the coupon, not a device control or full assembly. Only the centers and signed no-power fixture movement were modeled.

## Old low tray source, reference only

Pinned dd9887f original mechanical/candidate.py, core_parts(40.8, locks=False), selecting actual role=moving. Its three OEM 32524 decks have top V68.8, bottom V76.8, U−27.6…+27.6; each strip is 7.2 mm wide (W centers −8/0/+8). All 100 moving parts bound U±107.6 / V61.2…108.4 / W−24…40. This is native CAD, not a photo or measured height. It is not part of this split cassette and its old base/lever/pivot paths must not be applied to the new assembly.

## Replay

Python 3 / NumPy. Same immutable OEM inputs dd9887f and c5835d5 and the complete prior common case package. No external material fetched at replay. The MPD references ordinary official LDraw parts, not custom generated solids; a standard local LDraw part library is needed to visually open it.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum)
python -B audit.py "${args[@]}" | cmp - report.json
python -B audit.py "${args[@]}" --mpd | cmp - split-support-stages.mpd
```
