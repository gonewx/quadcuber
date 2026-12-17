# One removable B0 key: real withdrawal, false indexing

**HOLD.** Keep the exact original high tray and the old 979 geometry. This uses a different point on the B rotating structure, not the B52 spine, old transverse axle, or old cheek shoes. One original 32526 mounted to two true B40 (40490) X-axis ports at Y16/Y24, Z−112 guides one manually removable stock 24316 along X, at Y0/Z−96. The original cheek-stop candidate is a reference, not overlaid as if both alternatives were fitted. No hardware action, load evidence, tolerances, position sensing or operating clearance is assumed.

### What can actually pass

- The 32526 at `(−40,0,−112)` has a rigid nominal straight 32 mm body approach at B0, before the two 2780s. The latter show the expected native snap mating with the short guide/B40; no strain, ease of seating or retention has been measured.
- The one 24316, centered at `(−33,0,−96)`, can be translated outward by 32 mm without a continuous *strict triangular edge/face crossing* in the model. Its furthest inward end after withdrawal is X−53, a real 9 mm gap from the carrier outer face X−44. This is a genuinely detached position, not a bracket parked while still contained. The original B head's native radial swept tube at full opening also separates from the fixed mounting pieces and withdrawn key at all B angles. This is limited to the full-open simulated B geometry and the original R/L/F ±65° parking snapshots.
- Reverse the same nominal axial path at **any of B0, +65°, −65°, and 180°**, and the key goes back to exactly the same depth without a strict native witness. This negative check was repeated for both B jaw endpoints and the stated R/L/F parks. A true in/out action is therefore not a B0 reading. The continuous test does not claim plastic mating or pinch-free operator access.

### Why it does not close as a hands-free work lock

At X−24, Z−96 the native opposing B96/B97 32526 pieces present inner edges at Y−4.4/+4.4: it is a split gap, not a single closed registration bore. It has **2.0 mm nominal half-clearance** to the 4.8 mm shaft on this ray. With the key in, the first strict signed sample is only **−3.17° into B96 / +3.17° into B97**, after clear samples at −3.16°/+3.16° (0.01° grid, not certified exact contact angles). This does not match the original actual double-shoe small-angle reaction. The nominal 24316 flange has zero coplanar bearing area on the stationary guide's X−44 face. It can slide further inward at least 1.80 mm in the checked samples; at +1.85 mm it instead hits the original **moving** B114 18938. It can slide the full sampled/continuous outer path. Neither direction has a verified hands-free captured work endpoint. Do not interpret key presence, insertion depth, the old ring collision, or a hand holding the key as work permission.

### Automation boundary

For a solve that keeps physical B at B0 all the way through, a *different, verified* manually fitted and positively retained restraint before the start could coexist with an unattended solve after manual loading. It cannot require a hand at any time after the run starts. If the requested cycle must lock/unlock while solving or load and unload without intervention, a hand-pulled key does not meet it. In either case, actual tray/cube custody, true work orientation, rigid bidirectional return, and hard retention must be established independently. This test authorizes no real operation.

### Reproduce

```sh
python -B audit.py /authorized/local/LDraw/24316.dat /path/to/frozen-quadcuber > /tmp/b-split-gap-key.json
cmp result.json /tmp/b-split-gap-key.json
```

The stock 24316 LDraw definition is an explicit, hash-pinned input, not redistributed. The continuous affine edge/face calculation uses the same kernel as the earlier `B-fixed-manual-side-cap` audit. Only source and numerical results are included.
