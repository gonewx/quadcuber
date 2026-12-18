# Lowered 61-part carrier: right-side 12/14-piece response, HOLD

Three distinct right-side CAD experiments against the same lowered independent 61-part carrier (21 fixed and 30 rotating original parts, lowered 16 mm, plus ten original fixed floor parts). No 74, 67, 600 or 239 geometry; no mirrored left clamp, real M/U contact, drive, or release. Native poses in the report are source rows, not printable substituted pieces.

| Right-side candidate | What was reproduced |
|---|---|
| 12 parts, original 15100 | About 0.40005 mm unclosed at each of two separate low-series compression interfaces; these are not one at the high and one at the low station. |
| 12 parts, reoriented 15100 | In the same Z+16 location the 8 mm stock body almost closes the two nominal spaces (micrometre-scale mesh witnesses are not material tolerances). Around the sampled world Z pivot, angles −0.05° and −0.25° produce strict crossings at the upper pair and lower shim; +0.05° and +0.25° do not. Lower shim is not proof of reverse hard retention. |
| 14 parts, two raw vertical 64179 walls, no 15100 shim | Pressure crossings against the fixed right walls were audited separately. Lower pin line uses Y −96, not the −104 blind location. Nominal closure cannot clear the separate single-high-side-pin failure. |

With the positive Z high 2780 removed, the +Z 32278 nominal rigid probe was swept about the low hole at (40, −104, 32) in 81 samples from −1° to +1°, excluding the intended retained bearing pair only. The high real hole at (40, 8, 32) changes by about **1.955 mm**. This is not measured deflection, a force rating, confirmed free travel of a correctly installed pin, or a proof of nonzero continuous clearance. Losing one whole wall is a separate failure, not the same simulation. A second hard reaction cannot live on the moving leg or depend on the lost shear joint. Use a genuine return to the original fixed base at separated heights, prove actual retention and assembly, then recheck the two-sided upper clamp.

## Exact replay

Use the experimental source worktree, NumPy and the real frozen dd9887f full worktree. The verification script extracts just two text source files from the **existing same-branch original** carrier archive; verifies their hashes, then reads native geometry in place. It does not repackage model assets or require a download.

```sh
QC_FROZEN=/real/worktree-at-dd9887f89cb694b91a218a5c93368be3f4a5aa34 \
  sh ./verify.sh /real/worktree-at-the-current-experimental-branch
```

This is the reproducible subset of the full design notebook: it does not verify press fit force, loaded behavior, complete assembly order, or machine operation. The contact source uses strict triangle crossings; coplanar touches are not positive clearance.
