# One genuine center tray against the new four-wing zero-angle fixture

**Reject stock 64179 here.** A single native 40×56 mm 64179 ring fits the centered sharp 56 mm cube's parked nominal support position without touching the parked four open arms. That static pose does **not** have an exit or an installed seat: the unadorned tray already collides on the mandatory drop. No original tray, added carrier, virtual support or motor body is used as backup. Input is the exact four-way common-case assembly (1152 OEM nodes at each selected pose, zero roll), not the old 100-piece D moving grid.

- Candidate position (U,V,W)=(0,32,0) mm with V down. V28 is the nominal cube seat; V36 is the ring's underside, a possible reaction datum only. Actual native summed planar triangle areas are **322.182 / 365.540 mm²** at V28/36 respectively, not measured pressure or clearance. Two genuine V-direction holes are (±16,32,8); there is a second pair at W24. No physical high/low stop or outer tie has been built or claimed. A fixed stop providing the true height is still essential for any other carrier.
- All four wings at h13.25, no case motors or cube: no strict interaction at tray d0; over d0→5.25 the continuous conservative AABB separating-coordinate lower bound against the entire four-assembly context is **0.0 mm** at the endpoint and does not certify margin. No mesh crossing at the 5.6 mm sample; at **5.7 mm** both F/B lower 11478 hard faces are crossed (F: [2.54556,41.3,28], triangles 691/1560). These are a sampled last-negative/first-positive pair, not a proof of exact onset beyond the stated continuous 5.25 bound. The d40.8 endpoint is mesh-clear, but is not reachable by that path, also in reverse. Static all-closed h0,d0 intersects both pressures and liners.
- Timing the jaws cannot rescue the same pure-V path at zero roll and q=0: on every continuous trajectory from (d=0,h=13.25) to d40.8 with 0≤h≤13.25, d−h changes sign. At d=h the tray/lower pressure surfaces are exactly the previously rejected h0/d0 relative geometry, based on the actual translated triangles. This does not rule out a wholly different tray or nonvertical path. It does not claim mechanical capture or retain load if stopped.
- Independently, even if the upper tray could be latched, an ideal centered sharp 56 mm F-layer sweep ±0.1° already intersects the raised ring, with at least **0.03477 mm** inward at the recorded triangle points. The nominal zero layer is not interior. This is a modeled geometry counterexample in both signs, not an actual wear or pressure reading. Do not rotate a layer on this high tray.

The next seat profile must leave the *true* lower pressure faces and liners a usable path while retaining its measurable high datum and real high/low stops. Do not route around the collision by moving the 56 mm load datum or unloading an unverified grip. No other part was selected; quantity 1 candidate does not imply availability in the owner's stock.

## Exact replay

Python 3 + NumPy, same fixed dd9887f and c5835d5 inputs and the complete maker-case parent package, which is checked by immutable content manifest before import. The --common argument consumes that prior isolated directory (contains its own source manifest and report); nothing is looked up on the network at replay.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 \
  --stock ../five-cad-next/baseline-c5835d \
  --common ../qc-four-arm-11478-common-case-datum | cmp - report.json
```
