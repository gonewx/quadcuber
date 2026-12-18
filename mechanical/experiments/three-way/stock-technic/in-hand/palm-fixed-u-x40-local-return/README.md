# Right-side fixed-U X40 short response paths — local CAD only

One unmodified low 39790 at Y −56, referenced to the original 899 model. Two independent existing D/M 40490 return paths go through real 6536 joints and short legs to that **same local plate**. Neither the other side of the palm nor a static anchor for the plate is proved. The four original center supports remain in place. No new actuator, load transfer, cube-held spin, or physical release.

At the 48 mm side-cup parking source, this CAD has a **0.40 mm** minimum separating-coordinate bound from the side bodies. The original U rotation group and new lower parts are separated by **12.0 mm in Y**, independent of U angle. This does not authorize a 48→0 cup path. The 24 construction stages assume the original U service group first moves +8 mm; the same stage is not claimed in its closed state. The sampled joints explicitly exclude only the named intended fit. The original U service group must still settle after the lower build. No electrical or operator steps are prescribed.

At each healthy lower stop, the leg first crosses the 43093 keeper at the original 1.625 mm sample (step 0.125 mm); all 18 sampled lateral/vertical combinations did the same. Compare to the pre-keeper 7.8 mm projected engagement: 6.175 mm is a geometric projection left at this sampled point, **not** load-bearing fit or a physical requirement. Independent finer spot-check: 1.600 mm still clear, 1.601 mm first strict crossing at 0.001 mm sample spacing. The healthy stop limits the leg in the outward Z direction only, not all six degrees of freedom.

**Unresolved independent release paths:** the upper 43093 is not axially limited by the low keeper. The low keeper has only its local elastic retention: if loosened, a +8 mm shift in Y takes it out of the 32278 hole, while a −8 mm shift can still overlap that hole but no longer intercept the leg. Neither elastic retention nor the arm's own low foot is a hard fixed datum. Fix the plate to a real common frame, retain each upper/lower pin and each keeper independently, then validate actual tolerances and load directions. No new mount for the original medium EV3 was established.

## Reproduce

Run from the directory containing this README with an existing full experimental worktree and its native inputs; no assets are downloaded. Python 3 / NumPy, Node.js:

```bash
repo=/absolute/path/to/quadcuber
p=mechanical/experiments/three-way/stock-technic
sha256sum -c SHA256SUMS
set -o pipefail
OPENBLAS_NUM_THREADS=1 python3 -B x40-direct.py "$repo" \
  "$repo/$p/in-hand/palm-64781-slide-sweep/extract.cjs" | cmp - witness.txt
```

The 899 MPD and the extra 43093 original mesh are verified in the script, consumed in place, and not included as copied meshes.
