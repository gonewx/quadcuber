# Lower fixed-layer shaft stop: native shoulder, quantified missed angle

**HOLD.** One new lower-root alternative. Use the actual stationary lower **32278** eyes at U±16,V128,W+16, not the prior upper 15100, original W-axis tower holes, or their rejected support pieces. Two original **32524** layers (centres V120 and V112) spread reaction to the two old rails. Their real V-directed **6558** pins register in the original under-eye holes. Opposite edge locations U±24/W16 support native **24316** capped axles through original **3713** top bearings and short native stock spacer stacks; full 18.41926 mm² CAD shoulder overlap on each of the four side/height wells. This is a nominal compression surface, not demonstrated shear, anti-pull, capacity or certified installation. No original part or keeper was removed. At low h0 the stack is 3713 + 3713 + 32123a; high h13.25 uses one 3713 between the same new stationary layers and raised cap. Genuine bore, fastener and source position are in the JSON.

## Same-height A/B metrology before doing service work

The complete model, original keeper at 10° and true A stop assembly clocked 9°, has **no unintended true-mesh intersections** at either height. Respectively, the highest point of any of the new fixed body (minimum in LDraw V-down) is exactly **87.200 mm** and **99.200 mm**.

For the entire continuous signed angle interval **9.00° down to 8.25°**, rotate each genuine A vertex around the old W-axis and compute its V extrema analytically (end values plus any extrema of its sine/cosine curve inside the interval). The furthest A point toward the new stop is only **87.100966648 mm** or **99.100966648 mm**. Thus the fixed stop is proved to remain separated from the whole new A assembly by a V slab of **0.099033352 mm**, not just observed at angle samples. First genuine 24316↔32054 mesh crossing does occur at **7.40°** in the subordinate 0.05°-step fallback scan, but it is too late to retain the required clock. No physical hold follows from that interference.

For this exact cap-facing planar geometry the ideal 9°-clear-to-8.25°-contact depth window is only about **0.09344 mm** wide before considering material fit, support bending or the transverse shape. Do not add a virtual 0.1-mm shim or infer a usable tolerance. A cap at the top of the early, **not assembled 62462 cup** had zero native shoulder overlap at the entrance; when truly seated in its counterbore it sinks another 0.8 mm (13.716 mm² internal ledge overlap). This is why **both** heights use the verified 3713 top bearing instead; the 62462 datum is left as an isolated metrology correction, not a second installed option.

As requested, service clearance and disassembly were **not pursued after failing the static-angle holding gate**. The old locked shape and its earlier separate release evidence have not changed. No claim about strength, cuts, real equipment operation, publication or stock on hand.

## Replay

Python 3 and NumPy. Immediate exact sibling `qc-four-arm-11478-park-tower16-stop` is provenance only (its alternate upper bracket is **not** present). Same frozen original CAD dependency chain, no added mesh assets.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
