# Fixed upper stock noses: mounting reference only, not a clamp

Same lowered 61 bearing frame and the same two side 20-piece reference assemblies. Eight unmodified 32140 noses and their sixteen original 2780 pins are separate candidate parts. Cube height is fixed by the shifted carrier: ideal center **Y −16**, bottom −44, top +12; D/M divide at −25⅓ and M/U at −6⅔. Do not substitute the original or another turntable's unshifted cube datum.

- All eight original nose surfaces are 0.400 mm away from an ideal centered 56 mm cube. A purely translated X ±0.5 mm ideal cube at zero yaw only meets the closest side, and leaves the other side farther away. The centered ideal square's analytic yaw to first projected contact is 0.82447° each sign; check witnesses at ±1° against the actual nominal layers.
- Ideal fixed-width contradiction: an unbiased aperture that accepts an off-center X ±0.5 without nudging the cube needs a half-width of at least 28.5 mm. Contact on both sides of a centered 56 mm cube requires a half-width no greater than 28.0 mm. To avoid relying on a movable cup or guaranteed self-centering, each side independently needs at least **1.0 mm** working-face travel from the opening at 28.5 to the far-side point at 27.5; add actual negative tolerance and preload. No actuator is installed or specified by those numbers.
- In the 27 combinations of center shifts X/Y/Z in −0.5, 0, +0.5 mm, native triangle boxes against the conservative yaw cylinder for the D layer give a 1.256 mm sufficient minimum of vertical/radial separation. That claim is only for the added fixed nose and pin set, not continuous center pose uncertainty, different part fittings, measured torque or D operation.

The upper mount is a useful interface; this one rigid symmetric opening cannot be the working clamp. This scope has no complete upper assembly/actuator, deflection, physical operation, or release.

Reproduce with the same donor path as [opposed stock base](../independent-61-opposed-stock-base/README.md):

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B fixed_nose.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py | cmp - witness.json
