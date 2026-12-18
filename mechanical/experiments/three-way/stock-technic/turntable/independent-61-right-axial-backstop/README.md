# Right 32054 replacement and removable axial stop (HOLD)

This right-only native CAD witness extends the independent low 61 / RHS 14 / 32140 branch. It uses the existing 32140 brace, a headed 32054 instead of the previous auxiliary 2780, and separate stock 15100 / 43857 / 2780 for a removable backstop. No new drive, other-side clamp, hardware command or tested snap force.

- At nominal seat the 32054 stem bridges two adjacent 8 mm receivers. Its head bears toward +Z on the side beam. The reverse shoulder from the 43857 bears toward −Z and returns separately through the 15100 into the fixed top frame; the extra 2780 only retains the removable stop laterally.
- Without that stop, an inward 7.2 mm loss already removes positive overlap with the far cylindrical zone; a bulk outline or visible pin end does not certify the remote connection. Pressed or elastic fit and exact permissible seat depth still require verification.
- In the specified CAD service sequence the dedicated 2780 can leave toward +Z with its two named fit partners; then the 43857 slides out +X without an unrelated crossing; then the 32054 can leave −Z with its original two named fit partners. Nothing else is authorized by those named crossings.
- **Not single-fault tolerant:** remove just the new retaining pin and the stop can travel +X8 without a hard crossing. Keep that retaining pin but let its separate support disengage, and the modeled stop package has no separate rigid catch against upstream lift beyond its named factory snap fit. A fully visible or seated 32054 does not witness the retaining gate. Carry forward independent gate/catch, support, bending and two-direction load verification. No physical or power release.

Use the verified source paths and true frozen worktree listed by [the right return witness](../independent-61-right-stock-return/README.md). The sibling's source audit is hash-pinned.

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B backstop.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py | cmp - witness.json
