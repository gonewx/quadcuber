# Independent 32140 brace for the low 61 right side — HOLD

Uses the same +Z side of the 14-piece closure on the 61-piece low carrier, with only stock 32140, 6558 and 2780 added. Neither an integrated upper clamp nor the independent 74 cup.

- Continuous rigid entry of the bent beam from +Z24 crossed no tested stock assembly. Each new pin from +Z40 intersected only its two stock fit partners. Intended local elastic geometry is not proof of assembly force.
- With the old high side pin removed, the remaining lower pivot, chassis pin and new upper brace pin make a non-collinear triangle. Virtual ±1° changes the required third distance by about 0.39–0.40 mm. The auxiliary pin reports opposite signed surface crossings; even the nominal pose has an intended fit crossing, so this is not zero backlash.
- With both original pins and the auxiliary 2780 removed but the brace still in place, +Z extraction of the 32278 side beam crosses the 32140. With the brace removed entirely the same +Z24 clears. The studied service order is auxiliary 2780, then 6558, then 32140, then the side beam.
- The 6558 spans 8 mm of air between the frame and the brace. Loss of a new pin can reopen the joint. Real independent axial retention, two real anchored sides, the loaded structure, snap forces and actual motor are not verified. No physical acceptance or permissions.

Use the same verified dock, correction, and B65 custody audit paths as the [sibling right-return witness](../independent-61-right-stock-return/README.md); its audit source bytes are pinned. From this directory:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1 \
      python3 -B triangle.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py | cmp - witness.json

No new mesh data are distributed.
