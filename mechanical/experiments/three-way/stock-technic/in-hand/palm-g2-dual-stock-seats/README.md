# G2: two independent bottom support groups on the same local D plate (HOLD)

This station uses 23 original unmodified pieces. It is neither the X40 fixed-U experiment nor the static center-seat frame. The two support groups have four genuine 32316 top faces, and return vertically through real beams and one common low 39790 plate. The independent external frame, whole palm, positive escape restraint, actuator, and actual load transfer are not included. The original center group remains in the native input.

- On its own, the pair of feet gives the ideal centered weight a positive support polygon. Either group alone does not. If the center group is still at the original position, the old four caps can independently support the same ideal centered weight; a new group merely touching or a correct total weight is not evidence of it carrying anything. A separate force or independently calibrated compliant displacement check of both sides is required before losing the old support.
- For the isolated new G2 original pieces, the full original center group nominal CAD was checked against downward displacement samples up to 24 mm. A zero crossing result does not create a deployable support arm, guarantee real contact with the original cube, or guarantee that another frame is safe to install. The supports are not known to be able to open or retract without losing the cube.
- A lower ideal floor by 0.25 mm would geometrically intersect nominal flat shoes; a higher floor by 0.25 mm would separate them. Treat coplanarity as a nominal datum, not compliance or a specified tolerance. All pose coordinates and native measurements are source-only; no physical test, loading permission or machine movement.

Reproduce with the same c5835d native MPD and exact local stock cache as [the X40 snapshot](../palm-fixed-u-x40-local-return/README.md), Python 3/NumPy/SciPy and Node:

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B g2.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json

No geometry files are copied or included.
