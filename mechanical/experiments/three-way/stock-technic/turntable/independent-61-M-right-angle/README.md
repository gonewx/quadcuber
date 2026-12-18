# Two-stock-crank turn on the lower 61 short external bridge

Same unmodified native M-side support bridge. Move only the test upper 60483 to world Y32 (input stays Y8); use an original local 3705 around (72,20,80) rather than assuming that an existing motor key can pass through both independent cranks. The two 60483 parts share a 90° stock key orientation.

21 modeled input positions 39.50–40.50 mm map to a signed nominal Z→X displacement of ±0.5 mm near center. The output's secondary offset is up to 0.015640 mm; that is not manufacturing allowance. The fixture check includes the same stock seat and short bridge, removes the superseded fixed test bearing key, and records the factory axle-to-front-crossmember mesh interaction. The pin at the output is only a stock geometric witness, not a retained output slider.

At home, moving the local axle along either Y sign finds the identified axle fits; no independent rigid extraction keeper was established. This is a single end station, with no proved end capture, X pressure, two-side load, forces, full mechanism interference or actual driven motion. No physical acceptance.

Use the same verified source paths as [short bridge](../independent-61-M-short-output-bridge/README.md), NumPy/SciPy, and the original c5835d snapshot:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1 \
      python3 -B right_angle.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
