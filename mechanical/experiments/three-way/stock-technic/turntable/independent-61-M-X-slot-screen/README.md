# Native X-output slot fit, the frame and load path remain absent

Same M right-angle linkage and pinned 21 input positions as the original lower 61 thought experiment. Use the real 41665 original piece at X=112−L / Y40 / Z92 and the shorter real 32062 at the genuine predicted stock output-hole center. An ordinary original 2780 of larger geometry is a separate control, not an alternative that fits.

- At each of the 21 held examples the nominated short part does not strictly cross its own slot. Relative X perturbation ±0.10 mm vs ±0.15 mm demonstrates actual opposed slot walls. The local onset in this narrow comparison is a geometry probe, not measured clearance or a slot material strength assertion.
- The larger 2780 crosses the slot in all 21 comparable cases. Using a wrong output-axis projection that leaves X at 72 mm crosses the intended moving slot at 16 of 21 cases; the midpoint alone would not catch that mistake.
- A physically fixed one-axis carriage, a reaction structure on both signs, real preload and confinement of the outgoing crank, a terminal touching the intended cube layer, and recovery under slip or power loss are all still absent. This witness only validates stock surfaces and pose discrimination, not completion of a turntable solver.

Use the same donors as [right-angle trial](../independent-61-M-right-angle/README.md) and the existing source 41665.zip at the named c5835d object. Run from this directory:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1 \
      python3 -B slot.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
