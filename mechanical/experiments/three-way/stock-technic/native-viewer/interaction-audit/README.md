# Three-way evidence inspection (HOLD)

This is a reusable inspection gate, not a motor controller, not a WebGL acceptance result, and not a solved-cube demonstration.

## Run

- `node evidence-inspection-gate.test.cjs` exercises the real state machine with deliberately wrong and missing evidence.
- `node historical-inspection-fixture.cjs /path/to/QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html` exercises the old table fixture, whose previously observed SHA256 is `542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c`. Supply the original authorized local artifact; no geometry payload is redistributed here and no browser is opened.

## Adapter contract

The gate is usable as a CommonJS import or as a classic browser script (`QuadEvidenceInspection.createInspection`). The same contract accepts `table`, `four-arm`, or `in-hand`:

1. Build a pose manifest **from actual model sources**. Use the exact revision (64 hexadecimal SHA256; wrap the real source manifest hash, not an unrelated abbreviated commit), each pose's LDraw root and true pose content SHA256, and OEM `.dat` names taken from this exact model. No proxy shape or default part key counts as proof.
2. Define a transition only when the same-revision action has been independently evaluated. Supply its exact evidence ID and SHA256, and explicit required observations; absence of the OEM model, trace or grip/seat/angle evidence means no transition. Do not use an old static pose as a new powered mode.
3. Select a static pose. The renderer adapter loads the exact root and independently hashes its actual source; after actual rendering it provides the matching revision, pose, root, SHA256 and positive triangle count. The gate cannot authenticate a caller that fabricates these values, so its output remains HOLD.
4. Camera drag changes yaw/pitch, zoom changes distance, reset changes camera only. Bind the actual renderer controls separately; none of these operations changes the selected pose or mechanically resets a robot. Part lookup returns references only for the selected pose.
5. A next-step request may only follow the exact declared evidence edge, with the current pose renderer provenance and all required geometry inspection evidence. It clears renderer readiness after selecting the next pose. User selection of arbitrary poses is an explicit static inspection, not a mechanical jump.
6. A red fault must be selected explicitly, locks inspection progression, and can be acknowledged only back to the previous normal inspection. No physical reset is commanded.

All output is HOLD, with `mayMove=false`, `maySolve=false`, `physicalAccepted=false`. No physical measurements are authenticated by this JavaScript. The application must not promote synthetic geometry evidence into physical acceptance. Separate bench procedures must establish grip/retention, shaft/encoder sign, load/no-fall, exact sticker deltas, complete solve and actual browser/drag behavior before any release.

## Current use

The included historical fixture verifies original table model SHA/pose hashes, 50 raw OEM references per pose, independent camera state and fault recovery. It deliberately has **zero admitted transitions** and zero rendered meshes: it is an older static reference, not the current table 610/rebuilt cup. No current full three-way assembled model is available here. Add native manifests only once a same-version full action source is real; this gate must not generate missing motion.
