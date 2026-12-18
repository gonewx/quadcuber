# Common moving foot for the two split tray cassettes

**18 native parts; not a driven or load-released machine.** Keeps the proved 12-piece cassette geometry. Adds two 32316 crossbars and four 2780 pins. The bars are at U±8, V64, below the moving feet, and go down with the feet. They are not a stationary obstruction. Each cassette attaches at two real U±8 V-axis holes on its W±8 line (16 mm between pin axes); the pre-existing four plain U±16 axles remain in their original holes, untouched. One single bar and one pin for each tray does not furnish the second moment/shear line.

- Four modeled 32316 foot-to-crossbar planar compression interfaces at V60 are **14.69654 mm² each**. The true signed -V0.1 mm compression probe crosses each stationary foot in the local virtual test, while lifting away +V0.1 opens the faces. Taking downward load through the two joined feet is therefore a compression topology, not proof of hanging strength. The four pins have real molded lips of radius 2.60007 mm vs 2.4 mm nominal round entrance throat, and reproduce the expected snap mating in the actual native two beams; no unyielding axial shoulders or pull strength were established.
- With pins fitted in the moving crossbars, a nominal 16 mm seat from below gives 33 sampled steps free of **nonmating** hard crossings; the intended four factory snap fits are explicitly separate. No complete physical assembly, elastic insertion force or measured retention. The retraction pose translates exactly the same +V16 on all 18 native parts in the model; this is not proof of real synchrony if a part is bent, incompletely seated or loaded.
- Against the same **1152** OEM arm parts at fixed zero roll and q0, all-h0 and all-h13.25 separately, the full common stroke d0→40.8 has continuous sufficient AABB separating-coordinate lower bound **0.400 mm**. The closest witness remains 62462 vs 11478 from the original stage. For the six added pieces alone it is **16.000 / 9.200 mm** respectively. Bounds apply to the stated rigid V translation only; no simultaneous arm stroke, roll/turn, wire or fixed powered mechanism was cleared.
- Native visual comparison: open high with no cube, open high with a centered transparent ideal sharp 56 mm cube, open low d16 with no cube. The exact h0 and h13.25 raised poses also have no strict intersections against the separately modelled ideal cube. Contact at V28 is deliberately allowed and does not establish whether the real cube/arms transfer weight. No real unit observed, no physical maneuver requested.
- With the 6-piece addition the bottom reference is now V68 high and V84 at candidate d16. These are moving faces with real geometry, **not** fixed endpoint stops. The common frame, true high/low stop, guide, powered sort/rotation and capture to support the cube after power loss all remain unproven. Remain on the last independently verified support; do not use a single tray as a backup if the other is not carrying.

## Reproduce

Python 3 / NumPy, official LDraw part library for display. The files are generated solely from the same pinned dd9887f / c5835d5 native input snapshots, the complete common-case-datum package, and the companion split-center-support package. Both latter exact manifests and all included content are checked before reading either model. The MPD references original part IDs and a translucent *ideal* cube; no placeholder for missing machine support is supplied.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum --split ../qc-four-arm-11478-split-centre-support)
python -B audit.py "${args[@]}" | cmp - report.json
python -B audit.py "${args[@]}" --mpd | cmp - common-foot-preview.mpd
```
