# Four stock heads: 50-frame HOLD replay

This is a CAD **trial-fit** playback. It is not an assembly release, proof of continuous geometry, end capture, loaded handoff, or Rubik's Cube solve. The world model retains the old frame (including outstanding known static clashes) to make those shortcomings visible. The tray stays raised. It demonstrates opening R/L with F/B fixed, then opening F/B with R/L fixed; these are engineering samples, **not approved actions**.

## Reproduce

Use the original `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f` archived mechanical source, and its JS assets. A separate archive of the original `four-arm/build.py` and adjacent `r5-base.ldr` can be supplied via `--build` when the remaining source and index are in another root. The current experiment Python scripts are in this directory. See `README.md` for historical-source boundaries.

```sh
python -B preview-stock-four-heads-hold.py "$HISTORICAL_TREE" \
  --build "$HISTORICAL_BUILD" --assets "$HISTORICAL_ASSETS" \
  --geometry "$STRICT_GEOMETRY_DIR" --ldraw "$ORIGINAL_LDRAW_ROOT" \
  --probe parallel-four-arm-fb-crossbar-hold.py > stock-four-heads-hold.html
```

`HISTORICAL_TREE/mechanical` must supply the verified `candidate.py`, `inputs/baseline_model.py`, `inputs/assembly-integrated-R1.json`, and `experiments/three-way/index.html`. The strict geometry and original LDraw data are not bundled. Requires NumPy/SciPy. No copied meshes are committed: the script regenerates the literal browser mesh data locally from the source data.

Verified playback bundle assets (SHA-256):
- `viewer/viewer.js`: `82380ac7f8ee50e5574dc8c516f17c5c6efd4b00c2b8862da09de64c3d26c00c`
- `viewer/meshes.js`: `26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063`
- `viewer/runtime.js`: `9b6a17dee97379a9c457d7db11b211c4f9e3c2f10e5dc86a03340728c8fd5290`
- `viewer/THREE-LICENSE`: `4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454`
- `viewer/LDRAW-NOTICES.txt`: `158ab0242c614a89b32c56f36f9189d851cd4bc0662884c4c75df30ab5892a1a`
- `index.html`: `88df6e30c6bbb9840de8c21b7c3d56360414233f8621b39162ba1bd2faa78fae`

The Python geometry/HTML trial generated a roughly 10 MB offline preview. Chromium was installed but Playwright could not launch because the read-only host did not permit its temporary directory. WebGL and interaction remain unverified. Start with orbit drag, zoom, and timeline scrub when using a writable browser environment; do not mistake a rendered view for a successful physical action.

Geometry state: after merging overlapping supports the stock 5L connecting shaft covers X60–100 mm. The old F/B mother beams still physically intersect at four mirrored locations; none is whitelisted. R/L opening from the alternate closed state is especially insufficient: at sampled step 4, each adjacent R/L→F/B pair shows 12 strict near-head intersections. No support-force/anti-torque assertions are made.
