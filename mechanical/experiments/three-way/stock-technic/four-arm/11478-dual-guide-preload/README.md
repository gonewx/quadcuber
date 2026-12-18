# Original OEM planar jaw: independent V compensation, physical transverse guide audit

**HOLD, local evidence only.** This extends the approved no-wheel 11478 contact strip study. A 40490 thick moving root uses the native plain portions of two 55013 keys along V, U56/U88, W0. Two V stations at 68 and 84 use four proper thick 43857 holders tied to a split back wall (32523 at V100; two real 3706 V-ties at U48/U96 with 3713 spacers), not an elastic W centering beam. Genuine 6536 blocks at U64/U80 place the 9L OEM spring eye axis along U and at W8; the other eye is similarly mounted to the split rear seat. The silicon/coil stiffness is not inferred: only the pinned LEGO cylinder and rod shapes, and native extended/compressed eye dimensions, are used. Shaft and tie end retainers, stock availability and contact force remain unverified. No modifications to the old cube machine or fixture.

## What the two mechanical motions mean

- Pressure correction is V only, for the observed paired modeled mismatch (one side opens 0.399 mm, other side is nominally 0.427 mm too far in). Two separate pressure stages may each float in the sampled angular/static geometry; a shared EVA layer or thin beam twisting in W is not used. Transverse force first goes from hard contact strip to root pins and the long 40490 true bores, then through 55013 shaft walls into both 43857 guide stations and into the tied split root. This is a necessary geometric load path, not a stiffness/strength/captive-force result. Neither these static interfaces nor the relative contact areas prove equal load division.
- At the chosen native V108 rear eye and V48 front eye, stock 9L positions are 48–64 mm eye separation. Closure 60 mm and ±1 mm correction lie away from the 48/64 ends. Fully 12.5 mm opening via this same spring calls for 47.5 mm eye separation and is refused; mounting at the next V112 grid makes nominal close lie at the unloaded 64 mm endpoint and any inward compliance run beyond it. A pressure spring is not the opening actuator. If a future independent rigid opening stage carries the entire stator, rods and spring together, it alone supplies gross V motion; keep spring shortening near working values. The earlier opened-8-plus-axial-10 geometry likewise requires the **whole** module to move, including its guide/frame; 0.25 mm axial motion of the jaw alone already strictly hits four unchanged guide bores. Neither gross stage exists in this model or the original head.
- For stage comparison only, with this entire isolated subassembly moved as one rigid group, the cube-only geometric separated endpoints after 8+10 and after 12.5 match the previously audited +2.253 mm and +0.338 mm conservative empty-roll bounds. The 12.5 arithmetic remains a geometric endpoint, not evidence the current pressure stage can reach it. Do not infer full upward/downward passage or surround clearance: against all other arms, frame, wires, cube custody and load paths remain open.
- Original unsplit proof remains in the report: central joined guides allowed true links to strike the cylinder/rod and have been replaced by distinct holders. New split poses are collision-screened for rigid unfitted pairs only, with explicit intended fit interface masks. Tests do not certify continuous assembly, spring moving metal, press-fit elasticity, bottom-out shoulder timing, loaded no-bind sliding, optical readback, or sticker/ABS damage.
- A real normal-force/preload measurement, two-direction layer torque and slip, contact marking, shaft axial capture in both signs, and an actual housing/drive and positive empty-return release remain release gates.

## Staged assembly and limits

Each guide approaches along its true V line. In the +V coupon, 73 samples spanning the same 36 mm straight insertion showed no hard intersection versus the guide/jaw seats **before** fitting either V100 rear plate. Fitting the rear plate first creates strict head/counterbore crossing when still 7.5 mm from seating (14 sampled stations each; e.g. world [56.071756,102.700,−2.385731]). Once seated, a +V test at 0.8 mm is still clear and at 1.0 mm meets the rear plate; this is not a true measurement or two-sided axial retention. A complete rear-plate insertion and disassembly sequence was not verified. The −V shaft limit must still be captured.

Each true radial guide and both true stator stations have nominal non-crossing center and a triangle crossing when independently displaced by ±0.10 mm along W. This demonstrates the available ±W walls; it does not measure free play at less than 0.10 mm nor strain or force at a real loaded seat. Eight sampled compensation positions from −0.75 to +1.0 mm at 0.25 mm increments have zero unexpected moving-to-fixed rigid crossings. Coordinates and intended seat exclusions are in the audited source/result.

## Replay with pinned inputs

One original `dd9887f89cb694b91a218a5c93368be3f4a5aa34` checkout (input manifest), and the same-repository `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f` Git object (only three native LDraw asset archives, exact archive SHA in report) are required. Python 3 + NumPy, no downloads required. `flat.py` is the previous source reproduced verbatim to avoid arbitrary cross-package paths; its non-audit shells remain evidence, not a new drive. No external zip asset duplicated into this report.

```bash
# Run from this leaf in a checkout containing the two original Git objects.
REPO=$(git rev-parse --show-toplevel)
BASE=$(mktemp -d)
trap 'rm -rf -- "$BASE"' EXIT
set -o pipefail
git -C "$REPO" archive dd9887f89cb694b91a218a5c93368be3f4a5aa34 | tar -xf - -C "$BASE"
git -C "$REPO" cat-file -e 'c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f^{commit}'
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base "$BASE" \
  --stock "$REPO" | cmp - report.json
```
