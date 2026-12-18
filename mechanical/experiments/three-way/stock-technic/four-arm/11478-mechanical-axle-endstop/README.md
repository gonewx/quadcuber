# Faulted front −V axle gate, old planar-jaw compensation comparison

One OEM candidate, explicitly rejected. Two transverse rigid stock 32525 rails (one at absolute V20 per jaw-side) were attached with stock 2780 pins, four fixed side eyes per side and two proper ties per side. This does not use friction to seat the intended forward stop; however, **at the normal nominal closed position the rail and its mounting pin already share volume with the existing 32054 pin-stop bodies at U40/U48**. Six true strict surface pairs in full two-sided coupon. The single +W assembly direction first hits by the 4 mm stand-off sample (8 mm sample is clear); other directions were not considered.

Even without that collision, the 55013 front tip at absolute V32.2 would only touch the cap's true V23.6 end plane after 8.60 mm free travel. All four original guide-shaft shoulder meshes already strictly meet their fixed V84 43857 at the 8.05 mm sample moving inboard (8.00 mm sample clear). E.g. for +V/U56 its world witness is [55.088696, 87.15, −2.218787]. Do not call this sampled onset an exact continuous threshold. No argument that only the rail endcap physically arrests anything is supported; no loaded or mounted release for the existing guide itself either.

At three local compensation settings (−0.75, 0 and +1.0 mm), the true guide shafts independently shifted to −8.00, 0 and +0.80 mm had no new hard crossing with moving parts in the filtered static checks. Thus long axial play does **not** directly imply first-contact geometry shifts by the same amount: genuine guide bores permit shaft axial glide. Unknown spring force, friction entrainment, wear, loaded angular tilt and axial contact reliability prevent approval. The useful new architecture is an independent gross opening/retreat carrier plus independently V-compliant, W-guided head, not this front rail and not ESP/PWM correction.

Base inputs: frozen `dd9887f89cb694b91a218a5c93368be3f4a5aa34` and native same-project stock Git `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f`, with exact asset digests emitted in the report. Python 3 + NumPy. No input or repository touched. Re-run:
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
