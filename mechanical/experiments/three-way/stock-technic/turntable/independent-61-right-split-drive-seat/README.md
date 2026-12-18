# Right split-ear stock seat, separate from a verified servo drive

Same independent lower 61 carrier and both existing side reference frames. The original stock 60483 crank's nominal axis is at X60/Y−20 and the drawing shoulder at Z44. The factory 60483 mesh and recursively referenced native surfaces come from the existing c5835d FB0-held document. No geometric stand-in for the Geekservo housing or real engagement is introduced.

- With the two original proposed crossmembers through the crank center (one at each Y−24 and −16), 73 out of 73 tested ±180° native poses intersect at least one beam. This is a finite angular witness, not actual motor travel or torque.
- The alternative uses 15 original stock parts: four ears off to the sides, outer upright, two bridges above/below the shaft area and eight stock pins. At 37 points covering −45°…+45°, the nearest tested clearance to the fixed base and new mounting parts was 4.799909 mm. Bounding the maximum stock crank motion between adjacent points gives a sufficient lower bound of 4.546841 mm for that modeled interval only.
- The correct sequence still needs a positive stop, actual servo housing support independent of the crank, shaft phase and both directions of axle retention. No material deflection, holding force, drawing variant, installed servo, actual crank position or linkage to the upper clamp is validated. A free sweep cannot give permission to actuate; the candidate is an isolated fixture concept.

Use Python 3, NumPy/SciPy, the same three verified dock/correction/four-arm sweep inputs as [hard nose](../independent-61-upper-hard-nose/README.md), and the c5835d snapshot containing the pinned FB0-held MPD. Run from this directory:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B split.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json

Original assets consumed in place, not copied into this witness.
