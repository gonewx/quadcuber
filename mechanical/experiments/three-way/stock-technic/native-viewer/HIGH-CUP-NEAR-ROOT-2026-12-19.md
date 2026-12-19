# High D cup: stock near-root crosslink, HOLD

Unlike the distant folding side bridge, the candidate attaches close to the native lower support pivot. The original origin pin at [52,−96,16] remains. Only `fixedRailPin32-2780` is removed in this named source. The exact stock candidate is:

| Stock part | Center in source geometry (mm) | Nominal connections |
|---|---|---|
| 32524 | [64,−88,32] | Crosslink; orientation X-rotation 90° applied to the native vertical basis |
| 6558 | [56,−72,32] | Link, extended OEM 32526 outpost, original 32524 outboard rail |
| 2780 | [60,−96,32] | Link and original lower OEM 32524 rail |

On the named p1-omission source, all three successive +X24→0 stages and their reverse checks individually clear at 481 samples after excluding explicitly expected pin mating pairs. The old root and the additional support-side axis differ by 16 mm in Z (same X axis direction); the anchored outboard link line is displaced 24 mm in Y. This is the native arrangement geometry, not a verification of transmittable reaction forces. With both original keys deliberately released, the bar remains clear in the two directions of the original X120 path at lowered Y by 0.25 mm (601 points each) and through the checked final raise. Exact independently replayed local SHA-256: `30811a3d1eb8451f780c7ac7fdcddb5789520eb7cf15a0a4a3ba7a1fc9022ba0`.

Additional unclosed fault gates: when the newly added short pin is absent, the nominally held link hits the rotating outboard part at +6.25°; when the new long pin is absent and the link translates with the surviving axis without added roll, contact occurs at +5.75°. These are restricted poses, not exclusions: either omission leaves a separate circular pivot freedom. Check coupled link roll, stock pin extraction or deformation, bar and full assembly simultaneously, and native load/origin. No real forces, whole-machine, browser, or physical pass claimed.

## Distinguish single original p1 loss from combined loss

With p1 omitted but both new link pins seated and their centers ideal, the origin, moving support pin and fixed outboard pin form a rigid 3R triangle. In Y/Z these centers are (−96,16), (−96,32), and (−72,32). An original support rotation t would demand `(24+16 sin t)^2 + (16 cos t − 16)^2 = 24^2`, with a link length derivative of 16 mm/rad at nominal. The next isolated mathematical assembly is roughly −112.62°, not continuously reachable in this ideal joint geometry. The linear conversion from an *assumed* effective link allowance C to small-angle roll is C/16 rad, not a measured LEGO tolerance. The original bar still first meets the true bottomCatch at −Y0.425 on the checked nominal path when both new pins are present, and both original keys can individually withdraw 24 mm on their tested aligned route. The ideal moment-arm ratio is 35.5992/16 = 2.22495 as an axial link reaction relative to unit vertical bar load; this is not a stock pin-strength estimate.

A different exact **two-omission** failure (p1 AND newly added short pin absent) still lets the link rotate −t around the original remaining long pin as the native moving lower support rotates +t. At matched ±15.25° with .25° samples, the modeled bar still clears −Y8.05 then +X120 with the remaining pin included. The angular link test excluded its own intentional mate (not unrelated obstacles), and this is a finite witness limited to the pairs tested, not a general demonstration of real escape feasibility. Reproduced comparison evidence SHA-256 `fe7f3b893c9f0a6e17cdef295784b70effeb3f45dd51c4134fec4a9bcf1c9011`. Do not report this as single-fault failure or the ideal triangle as actual no-play qualification.
