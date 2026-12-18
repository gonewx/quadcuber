# Separate palm native bore and short shoulder experiments (HOLD)

No change to the stock 3708 set on the existing G2 concept. The candidate below does not import its restraint into the rotating palm.

- Matched rows of original 32523 at (−4,−104,−4) and (4,−104,4) in millimetres do not provide an evidenced route to the existing new moving 64179. In the sampled original parts with 3713 hats and 32123a bushings already present, the two vertical approaches first hit the real hat or real bushing, not a virtual box. The spare-row 2780 at X±12 also overlaps the moved ring in its modeled fitted position; the actual ring holes are centered differently. No physical removal or spring fitting attempted.
- A separate genuine 55013 stock axle at center Y −60 ends at −28.2 mm and has a real molded head at the lower end. For the candidate native 43857 and 32316 seats, ±0.025 mm displacement toward the relevant edge produces a strict axial contact. However, moving the same short shaft +0.2 mm to match the old top Y−28 reference interferes with the upper plate. The old seat at −124 is too far and no fixed assembly returns this pair of new plates to the target cage. These are separate packetized geometries, not a complete shortened-palm design or an authorization to substitute those pieces.
- Nothing here proves whole-cage motion, combined four-axis holding or any change to external cube supports. Existing inventory and real rod/cap tolerance are unknown.

Reproduce using the same pinned c5835d native files as [moving-cage](../palm-g2-candidate-moving-cage/README.md), including the named original stationary-ring MPD for the short axle:

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B audit.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
