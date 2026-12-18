# Original-part 11478 flat-jaw geometry coupon: not a built head

A ten-part, wheel-free local geometry study. Each side is two native 11478 (mixed cross/round-hole thin liftarms), one thick 32523 section, and two native 32054 stop-bush pins. Full-round-hole thin beams, additional 39790 frames, custom pieces and an optional coating are not part of this design. Pin axes are V at U40/U48 and W0; the flat distal 11478 overhang contains no W axle or wheel bracket. The round seats are true holes with nominal radial reactions; the inner stop collar and far molded pin lip are not rigid positive retention. Recorded rigid pin/seat crossings are NOT proof of a successful snap assembly. No adapters to the old motor, equalizer, preload, split sensor, or drive stroke are modeled. Counts are the coupon BOM, not evidence of the user's spare inventory.

## Relevant findings

- At the same signed digital R head errors (V+0.12 mm, W ±1.25 mm, roll ±2°, pitch −0.21°) and neighbor +10° the original 32449 strictly hits on both W sides; the new local hard jaw doesn't. The new coupon's sufficient adjacent-layer clearance lower bound over a full signed quarter/half turn and the complete ±V/±W/±roll/±pitch *modeled* box is 3.3541 mm. The old assembly's other parts were not attached to the new coupon.
- The part presents a true 30.303 mm² coplanar footprint at each ideal side of the active 56 mm layer at nominal close. Omitting the outermost 2 mm still leaves 21.821 mm²; this is a virtual edge exclusion, not measured rounding. Under the V/pitch-only pair ±0.12/∓0.21° one nominal jaw misses by 0.399 mm while the other enters the ideal hard face by 0.427 mm. A hard negative distance is a rejection, not allowable pad compression. A real independently compliant/equalized normal-force path would have to preserve verified surface contact on both sides before any turn.
- +/-45° empty return with both jaws only opened by 8 mm fails at the same original-stock 11478 triangle 465, a 2.328 mm minimum interior-depth witness. At the already reached park coordinates, opening 8 mm then translating the full head out 10 mm supplies +2.253 mm sufficient empty-roll bound; making both jaws open 12.5 mm instead supplies +0.338 mm. These are positions, not a claimed path/lift on existing drives, and bound only the coupon/cube. They do not verify sweep versus trays or other heads, load sharing/release, or assembly.
- The intended contact force couple is tangent to the face at nominal 28 mm from the layer axis. Friction must act in opposing directions; reverse the signs for the opposite turn. The equal pair can give at most 0.056 × min(µ₋N₋, µ₊N₊) N·m on that ideal plane. The head pin stations see opposing reactions; the two-point beam's scalar +/- estimates in JSON are not force capability. Torque, true layer angle/slip, both independent normal loads, pin seating/retention, wear and sticker/coating damage remain unmeasured. ABS-on-cube is not accepted as a grasp.
- R/L/F/B are local repetitions if eventually integrated; top and bottom **have no fifth or sixth arm**, so reorientation with real custody is mandatory. The six-face table gives proper coordinate maps and signed thrust direction, not six rotating assemblies. No motor is operated; no older design is modified.

## Replay

The sole frozen input is same-repository original mechanical checkout **dd9887f89cb694b91a218a5c93368be3f4a5aa34**. `SOURCE-SHA256SUMS` pins its native input files; use Python 3 + NumPy, no downloads to run. The MPD uses standard LDraw .dat references; load a normal parts library to render. It contains selectable local poses and translucent sharp-edged cube overlays, not manufacturing instructions. Outputs deterministic:

```bash
# Run from this leaf. Set REPO to the absolute path to this complete Git checkout.
# No checkout-switch is needed to obtain the frozen original input.
REPO=$(git rev-parse --show-toplevel)
BASE=$(mktemp -d)
trap 'rm -rf -- "$BASE"' EXIT
set -o pipefail
git -C "$REPO" archive dd9887f89cb694b91a218a5c93368be3f4a5aa34 | tar -xf - -C "$BASE"
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py --base "$BASE" | cmp - report.json
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py --base "$BASE" --mpd all | cmp - OEM-11478-jaw-local-poses.mpd
```
