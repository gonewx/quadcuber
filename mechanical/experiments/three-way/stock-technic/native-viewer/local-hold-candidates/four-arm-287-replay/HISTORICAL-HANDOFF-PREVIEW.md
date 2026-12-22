# 四臂交接 · HOLD 可操作离线预览

This is a historical geometry action, not a solve, clamp proof, or controller. It uses the original nominal tyre and historical 3648b pinion. Nothing is substituted from the newer 287/narrow work or 32269 gear experiments. The cube stays at [0,140,0] for visual reference; after the tray descends, this is **not** a demonstrated force closure.

## Reproduction

1. Prepare a separate checkout of `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f`. Do not switch/modify the original working branch.
2. Use Python with NumPy and SciPy. The original viewer needs `mechanical/experiments/three-way/viewer/runtime.js` and `meshes.js`; they are generated resources, so a bare checkout may not have them. The frozen viewer has `viewer/build-assets.cjs` (embedded LDraw and Three, stock assets in the historical MPDs). Use the matching historical asset archive or restore/build those matching historical resources; do not load substitute meshes from a later mechanical revision.
3. Run from the experimental checkout:

```sh
python -B mechanical/experiments/three-way/stock-technic/native-viewer/local-hold-candidates/four-arm-287-replay/preview-historical-handoff.py /absolute/path/to/historical-checkout > four-arm-handoff-hold.html
```

Open the output in a WebGL-capable browser. Camera rotate/zoom, back/next, play and timeline are in the historical interface. Solver UI and all non-handoff actions are removed; there is no network dependency. With split archives add `--build /path/to/four-arm/build.py --assets /path/to/mechanical/experiments/three-way`; do not mix pose source versions.

Verified archive SHA-256:

| Resource | SHA-256 |
|---|---|
| viewer/runtime.js | 9b6a17dee97379a9c457d7db11b211c4f9e3c2f10e5dc86a03340728c8fd5290 |
| viewer/meshes.js | 26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063 |
| viewer/viewer.js | 82380ac7f8ee50e5574dc8c516f17c5c6efd4b00c2b8862da09de64c3d26c00c |
| viewer/THREE-LICENSE | 4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454 |
| viewer/LDRAW-NOTICES.txt | 158ab0242c614a89b32c56f36f9189d851cd4bc0662884c4c75df30ab5892a1a |
| index.html | 88df6e30c6bbb9840de8c21b7c3d56360414233f8621b39162ba1bd2faa78fae |

Generated and inspected: 6,985,611 bytes, 979 part placements, 33 keyframes, four valid JS scripts and zero missing mesh IDs. The view interpolates between discrete sampled poses; interpolation is **not** continuous collision verification. Runtime pointer/WebGL acceptance was not run because the installed Chromium wrapper could not find its browser binary. The single-file output embeds third-party geometry/runtime with notices; the branch stores only our generator and notes rather than duplicating those assets. This page is not public and does not replace the normal three-way viewer.
