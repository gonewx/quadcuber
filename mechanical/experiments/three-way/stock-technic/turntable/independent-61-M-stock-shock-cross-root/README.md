# Two real outer ears for a redirected M-side spring; no complete clamping drive

On the same lower 61 fixture with the existing split-ear frame kept, two stock 15100 share the existing crossmember's Y0/Z40 empty hole positions X64 and X80, and support an original 3705 along X. The genuine spring assembly's fixed cylinder eye is centered at (72,0,48); geometry points along +Z, not inward X. Nominal 44 mm assembly, and its separately interpreted native 4255/4254 bodies at 39.5/40/40.5 mm, were checked as different stationary poses without mechanical spring loads. No new motor assumption.

- The two peg-to-crossmember crossings are the intended stock fit locations. The new common rod has no independent positive pull-out stop in this early condition; the report keeps raw axial service sweeps separate from force paths.
- A stock 6536 local orthogonal interface and native trial 60483 motion fit the tested original fixture at three positions. Those placements remain a floating right-side trial. It does not close the +Z distance from the fixed old Z44 plane to the proposed output axis Z80 or provide a valid X direction pressing face.
- Do not import the earlier U-side clip, claim the same motor pin remains at the spring, or declare actual automatic left/right pressure and rotation. No measured motion, force, retention or hardware acceptance.

This uses the original assets and verified arguments of the [right U spring study](../independent-61-U-stock-shock-study/README.md), not copied-third-party geometry:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B M-cross-root.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
