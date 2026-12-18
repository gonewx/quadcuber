# Moving cage: separate stock X flank screens

This is a local, independently named design on the relocated original 64179 of the candidate cage (at Y−112). It is not the original wrist structure. Ten original parts add two native 11478 thin side surfaces, four 15100 and four 32002 joints. The original four groups of cap/axle/bush keep their old coordinate and are moved only in the numerical fault probes.

- At both signed X directions the old bush flanks first strictly meet the thin walls at the 0.625 mm sample. A separate join receives an overlap at 0.875 mm. The native flow is through the moving 64179 only; the test imposes the old bush's original Y as a reference, not verified real retention.
- Along Z the original group can shift ±2.25 mm without hitting any of these new parts. This is not a two-axis guide or any protection against the bare 3708 releasing independently of its old bush. No positive upward X or vertical axle capture, pull force, or real retention is demonstrated. Do not merge this design with an independent candidate Z bracket without a same-station combined collision check.
- No mechanical process, physical test, support release, part alteration or active actuation. This source-only output is a diagnostic numerical sample, not a manufacturing tolerance.

Replay with the exact original stock input and c5835d cache as the [candidate moving cage](../palm-g2-candidate-moving-cage/README.md):

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B x-keeper.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
