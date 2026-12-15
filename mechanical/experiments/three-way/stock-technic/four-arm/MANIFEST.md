# Stock housing + loader reproducibility package (no Git write)

Copy relative to `mechanical/experiments/three-way/stock-technic/four-arm/`. Never copy the archived test checkout itself or any Git metadata. This package deliberately **does not contain** `axial/coordinator-vertical-infeed-audit.py`, so the independently repaired user-facing file stays unchanged.

## Integration order

1. Add only the three missing dependency scripts below under `checks/`: `two_infeed.py` (portable root path), `two_angle_window.py`, and `two_legal_roll.py`. They complete imports already made by the published original-native `two_oem_stop48.py` / `two_short_locator.py`; neither existing file is replaced. Published `sweep*.py`, `two_stock.py`, `two_fixture.py`, archived assets, and the existing `nose16/` are prerequisites.
2. Add `axial/coordinator_native_housing.py` (native loaded nose, local mesh/SAT, optional tray dependency, plus versioned output and immutable source seal) and the missing `axial/coordinator-loader-sequence.py` (moves the narrow B5.1 *virtual nose*, not an approved mount). The root-side loader continues to preserve hard host collision.
3. Update `axial/coordinator-{quarter-housing-screen,quarter-housing-export,vertical-motion-audit,true-module-mount,narrow-root,second-custody,whole-slide-screen,slider-body-screen,signed-module-gap,joint-feed-stress}.py` to the package. Housing-only analyses/export no longer import the virtual B5.1 loader. `true-module-mount` and the second-custody/old-carriage studies still deliberately consume native old machine trajectory references. The test default is X104, shaft phases –90/0/+90; X96 is a rejection/reference.
4. Copy data in `axial/narrow-root/` from package. The `housing-105` and `housing-129` subdirectories are intentionally distinct, each with its `SOURCE.json`. Keep legacy 105 source raw plus import-path-only shim. Preserve any published raw 105 data and X96 adverse witness; do not label 420-piece MPD files as 129×4. No mechanical branches other than the current isolated study.
5. Existing `axial/coordinator-equalizer*.py`, earlier axial docs and repaired standalone `coordinator-vertical-infeed-audit.py` remain untouched. If a later `nose16/nose24.py` revision happens to retain the same piece count but different SHA, the bundler uses a separate SHA-suffixed result directory or refuses overwriting.

## Exact input source identifiers

- Archived 105 docked / 103 retracted: original `nose24-source-original.py` SHA256 `60a5e18512497c434304b305d6c34de3f851e2cf09fad5356a2f7db3f1abb57e`. Archived executable shim alters only the two relative import paths: SHA256 `d88cc3cb0f3f67b8b9c3b4fcb5e25d72e3aaaedd258bca71b1ea7fad09e1ecd7`.
- Current published 129 docked / 127 retracted at verification: `nose16/nose24.py` SHA256 `8df38a8a7d7223d12d853620fb93e0b5f5d97ad6d1b426142ac0c9deacc7c741`. Same physical 16 mm stage, different side risers and shoulder pins/collars. Four docks yield 516 pieces rather than 420. A source copy is archived in `housing-129` but the current generator reads the actual `nose16/` code.
- Shared clean published `axial/axial_core.py` SHA256 `c7158b69134a4437a18456fd62166f3cafcd8ca2d32edb16686c7f10a3741360`; the legacy shim explicitly consumes this same core. The exact asset source lists are in existing nose/axial files. No generated 3D physical claim changes.
- Continuous signed ±1mm/±2° bare-module pair proof, X104 vertical placement: historical 105 adjacent ≥10.6556mm; actual published 129 adjacent ≥12.0331mm. These bounds concern housing pairs only, not foot/motor/jaw bridges or joint feed error. 129 continuous and 486 discrete pair cases with no strict crossings among genuine bare modules. New 129 output claims do not supersede pressure support or prove a solver cycle. Joint entry counterexample under compounded ideal station/cube error: 3708 enters standard sharp cube by a witnessed 0.62868mm at cube centre [1,−21,0]; measure actual build alignment. X96 vertical mount remains a genuine upper tie against feed-prism fail.

## Clean verification sequence

From `four-arm/axial` with Python, NumPy and SciPy. `QC_STOCK_BASE` can be explicitly provided; the portable helper discovers this clean repository otherwise.

```bash
python -B coordinator-quarter-housing-export.py
QC_HOUSING_REFERENCE=105 python -B coordinator-quarter-housing-export.py
python -B coordinator-signed-module-gap.py
QC_HOUSING_REFERENCE=105 python -B coordinator-signed-module-gap.py
python -B coordinator-vertical-motion-audit.py
QC_HOUSING_REFERENCE=105 python -B coordinator-vertical-motion-audit.py
python -B coordinator-joint-feed-stress.py
python -B coordinator-loader-sequence.py
python -B coordinator-second-custody.py
```

A private clean archived-tree test imported all ten related scripts with no original scratch path loaded, resolved 109 active tray/lever instances, reproduced the first loader state and both housing variants, and regenerated exports, signed static bounds and the compounded stress issue. Keep following the strict force/mounting gates; none of these commands changes a motor or permits powered operation.
