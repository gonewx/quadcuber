# MindCub3r 31313 original flipper: source, datums and integration gates

**HOLD.** None of these files is a complete, force-verified, browser-tested or solved machine.

Source: [David Gilday's MindCub3r v1.0 author manual, pinned mirror](https://github.com/Pedro-Beirao/mindcuber-python/blob/f6692636d40c3d56b03a9c5f3672ec587105fa1f/MindCub3r-v1p0.pdf). 116 physical PDF pages, 28,644,894 bytes, SHA-256 `eb6cee210e8502f32ab6805156ed49f6b2bf0026724f7561d303d221c40f0b6e`. Page numbers below are physical PDF numbers; the printed page is one less. This is a fresh model of standard LEGO geometry, not the original PDF artwork. The original as-built machine appears in [Gilday's home EV3 video](https://www.youtube.com/watch?v=MQvG6IgrgYQ).

## Current parts and locating references

| File | Scope | Datum and remaining uncertainty |
| --- | --- | --- |
| `author-flipper-head-p69.ldr` | pp.68–69, step 3. Two 40490, two 32526, and four 6558. | X across jaws; Y rear to face; Z downward in local review pose. Crossbeams have Y = ±20 LDU. The 32526 uprights at X = ±80 have Z = 0 to 80 in 20 LDU increments. |
| `author-flipper-head-p71.ldr` | pp.68–71, step 8. 25 instances, 11 part IDs. | In the same head frame, red 42003 have their top X-directed pin rows at Z = 20 and the lower 87083 stop heads lie at Z = 60. The 87083 tails point away from the working face; exact slip/jamming limits are untested. |
| `author-flipper-rails-p65.ldr` | pp.60–65, rail skeleton only. 20 instances, 7 IDs. | X across rails, +Z toward cup, +Y downward. The 15L hole stations are verified in image order; lateral rail span is now 180 LDU (72 mm), derived from matching p65 homologous hole centers and the transverse pin projection. The transverse-mount layer is still nominal. No p72 single right/left join in this file. |
| `author-flipper-cradle-link-p77.ldr` | pp.74–77, 13 instances, 7 IDs. | Its two actual transverse axle assemblies are modeled independently. In native 32271 geometry the active upper axle and lower penultimate circular hole are separated by (16,0,132) LDU (53.19 mm); the inner rocker clock is a review approximation, not an author dimension. |

Open the stand-alone `.ldr` files with an LDraw-compatible viewer and a stock parts library; these files do not embed the OEM meshes. Automated readback covered exact bytes, type-1 row part counts and proper rotation matrices, **not** collision/trajectory/rendered Chrome verification.

## Interface order

1. pp.66–67: red connectors at the cup-side tip of the main 15L rails and two blue 43093 outside. From the p65 image, counting a top 15L rail from its motor end 0 through 14, observed holes: 3 black, 4 gray, 5 empty, 6 gray, 7 blue, 8 blue, 9 gray, 10 empty, 11 blue, 12 through-blue, 13 black, 14 empty.
2. p72: the two 87083 gray tails of the U-head face back toward the low underside blocks. The arrows point to the lower shoulder, not the blue pins. Model both shared pin/bore axes in one frame before marking the attachment proven.
3. p73: two black 60484 T pieces go on the outside; the blue 43093 points remain visible in p72 before them. Do not substitute those two blue points for the lower U-head mounts.
4. pp.74–80: build the nested link on the bench, add it to the main rails at p78, add its mirror/outboard 32271 at p79, add the transverse gray 4519 at p80. The independent bottom cross-shaft does not replace the upper 4519. Enlarged pp.74, 114 and 115 see the 55013 center in the penultimate circular hole of the black 32271 short leg; the keyed tip is empty. The three 32068 gray pieces visibly connect to a second axis region; do not ground the long cross-shaft because it happens to project next to a stationary beam.
5. pp.24–33 and 81: A large EV3 horizontal-output motor, its 7L axle 44294, bilateral output cranks (red 41678 plus black 32348), tan 32556 pin/link regions on either side, and an additional 4519 bridge at the p81 arrow. Do not model the whole arm as a single beam attached directly to the motor hub. Resolve both frame pivots, both crank pins and matching coupler holes in the **same** assembled geometry before prescribing any motion.
6. Plate/cup common frame: cup reconstruction keeps gear center at (0,0,0), +Z down, X from the gray 5x7 toward the turntable motor. Physical transverse flipper shafts are parallel to the cup frame Y direction; flipper along X from the gray frame toward the cup. This is an axis alignment only, not a solved translation or motor angle. At hold, log the real cube-touching component(s), which layers are loaded, and floor/support reaction. At flip use a free-body/contact or sequential static stability check instead of keyframing a floating cube.

## Movement and control acceptance (not yet tested here)

The [ev3dev owner implementation](https://github.com/ev3dev/ev3dev-lang-python-demo/blob/stretch/robots/MINDCUB3R/mindcuber.py) is a working-control reference, not PDF measurements. A holds/flips, B yaws/turns, C scans. Validate phases on the common assembly: (1) arm away, cup yaws entire cube; (2) arm holds upper section, bottom turns, backlash is taken up and target is settled; (3) cup stationary at a known quarter-stop, arm draws cube into a flip, then pushes it to a complete seating and returns to hold. The three can share actuator positions, but they do not share contact reactions. Motor encoder progress alone does not prove sticker state.

The manual-input prototype takes `{facelets: "<54 labels in URFDLB order>", orientation:{up:"U",front:"F"}, inputMode:"manual-facelets"}`. Enter each face in face-on row-major order and use its center to map color to the face label. Confirm the seated U/F physical directions and cup zero; reject impossible cube states before running; check solver moves through an independent sticker replay. Validate settled motor and abort on stalls or re-seat loss rather than advancing attitude blindly. Reserve the medium EV3 and color/IR sensing for the autonomous scan path. Do not implement old EV3 numeric angles as accepted calibrations.

Using the ev3dev orientation transitions, an independent BFS found all 24 whole-cube attitudes and the bottom-routing table passed 144/144 attitude/face combinations. That test is discrete only; it proves no part of the assembled contact or powered solve. Physical gate: check complete single move of each kind and two independent, legally scrambled 56 mm cubes through verified solved states. Until then these models are subassembly evidence only.
