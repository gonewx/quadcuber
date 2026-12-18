# Matched stock 2:1 rocker paths, independent 40 and 72 mm pivots (HOLD)

This is a study of two correct geometry posers near the same existing mechanical turntable output axis and the existing right split-ear candidate. No fixture pieces are physically assembled or actuated. The original drive stop's nominal angular lower endpoint is borrowed *only as a digital screen*: −37.1713282° to +45°. The implied X output and Y deflection are kinematic positions, not a verified follower or locking surface.

- The X40 pivot, nominally the straighter output, gives an X endpoint difference about 2.006 mm and total Y drift about 0.204 mm over the finite samples. The actual link crosses the old +Z 32278 column in all 45 frames. The genuine native position cannot be substituted by a 2D ideal pivot, even if the leverage looks better.
- The X72 pivot samples do not show an independent block at the same named column, but the total Y drift is about 5.70 mm, so the output does not match a purely linear clamp follower. At the chosen angle the X derivative is −0.002522 mm/° while Y derivative is about −0.061616 mm/°. This does not certify an over-center force direction under simultaneous side loads, a hard stop, or safe service of the captive pins.
- Report entries are **raw fixed-world crossing witnesses**, without subtracting named intentional fit intersections; other parts in the same moving four-joint chain are not credited as dynamic clearance or evidence of retention. No packed key, actual housing, force transfer, lack-of-gear backlash, or physical turning proof.

Reproduce with the same verified dock, correction, integration checker, and original c5835d source as [split-ear](../independent-61-right-split-drive-seat/README.md). Its script definitions are hash-pinned:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B ratio.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
