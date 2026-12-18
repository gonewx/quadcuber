# Lowered 61: opposite-side original stock CAD, no complete clamp

Exact left 20 fixture against the existing frozen right 20 and shared low 61; not the distinct 74 cup. The source uses a reflected coordinate frame with a separate proper pose correction for the molded 32054 shoulder, the downward 15100 pin and the 32140 elbow. Naive mirroring reverses all three functions. None of the right-hand settings were replaced.

For all 600 left-addition vs original 30 rotating part pairs, a sufficient cylinder-or-height separating bound is at least **4.40 mm** across ideal yaw. This tests those 20 additional stock parts only, with no new upper clamp, no real tolerance and no drive. Nominal left 32054 stop faces show strict crossings in opposing virtual directions. If the separate 2780 is lost, the left 43857 can still release sideways by 8 mm in the audited model; the auxiliary pin can then retreat until the existing mating partners themselves separate. An installed-looking pin does not prove its stop is retained.

No proof of left/right preload, continuous handoff, real pitch, layer clamping, independent mechanical fail-safe, or actual assembly loads. No machine command or test was performed.

Use the same verified inputs as [right axial backstop](../independent-61-right-axial-backstop/README.md) and the earlier right return. Run from this folder:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1 \
      python3 -B left_local.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py | cmp - witness.json
