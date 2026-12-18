# Same lower 61 carrier: separate radial and axial U-side candidates

This right-side single mechanism study preserves the original drive axis and the same split-ear structure. Original LEGO 89953 assembly, its separately identified 4254 piston and 4255 cylinder, and existing 32054 pin consumed from hash-pinned original stock files. No force, damping, spring rate, compressed coil model or shopping recommendation is implied.

- Exact 44 mm free assembly and the 39.5…40.5 mm kinematic rigid-body position comparison only test existing shape. The compression interval 3.5…4.5 mm is a *geometric demand*, not a measured valid travel range or a tested load. No clamp contact sequence is implemented.
- Independent right U ear at **(72,+8,+24)** anchors the rear cylinder in the studied closed pose. For the 32054 nominal Z pin, CAD predicts Z20…44 seated and actual named mesh fit with both cylinder and original vertical member. At +8.4 mm Z it is out of the cylinder but still meets the fixed upright; at +24 mm it can be entirely removed. No external axial retaining stop is established for that retreat.
- The original molded head blocks only the negative-Z sign against the chosen upright. This proof separates X piston travel/pressure from a distinct axial input for the anchor: neither a shared motor angle nor a visible pin proves both. The (Y=-16) register is a geometry comparison, not a second independent M anchor; nearby original ear pins still need their own non-conflicting path.
- Need real installed stock shape and phase, controlled capture and release, both true pressure paths, negative outcomes on loss/drift, and whole action clearance before any physical determination. No device activity or through-action renderer.

Offline reproduction with the same verified source inputs as [right split ear](../independent-61-right-split-drive-seat/README.md), plus original native c5835d stock objects:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B shock.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json

No original part geometry is copied into this package.
