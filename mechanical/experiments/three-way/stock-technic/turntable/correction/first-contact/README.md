# 600 stock only: independent first-touch and paired-rail rejection

**No hardware release, no N−1 catcher, no drop test.** This is a freeze of two independent, actual native-geometry results, not a change to the candidate assemblies. The underlying 600 is immutable `2ab1e370aaf993b19829c6c44450ec9c0934828c`; the separate N4 input adds 65 stock pieces without pretending to be installed on the base. Original native assets, B1 and mechanical history are unchanged.

- `n4-plus-cup-continuous-first-contact.json`: at eight example Z shifts and 61 frozen linkage poses per shift (488), solve the entire 0–105 mm linear vertical contact interval analytically via SAT on actual mesh triangles and a 56 mm box. N4, native existing cup and other stationary hardware have distinct result categories. Digital centered drop: original cup first-contact at all 61, N4 shares exactly the two end-pose zero-distance tangent contacts, and is never earlier. With +Z1/+Z3/+Z8 mm N4 is earlier at 10/17/27 poses respectively, plus two coincident endpoint contacts in each; with −Z0.02/1/3/8 mm it is never earlier. This is compatible with the N4-only `59/61` check, which excludes tangency and only reports a strict surface crossing. Centered maximum first contact travel is 27.42362208 mm. Relative orientation, clamp flex or failure motion, rebounding, support polygon, load, friction, impact, and sensors are not inferred.
- `600-two-rail-yaw-rejection.json`: two unmounted pairs of authentic OEM32524 (Z±32; both Y−28 or one at Y−32) rejected against all 600 native instances with the original seated full yaw sampled every 15°. Both first strike the native seat `seat-8` at 15°, witness `[-0.0855,-28.0142,-28.4] mm`. Same-level gives 16 unique actual hard intersections, staggered gives 18. A single real hard intersection is enough to reject permanently fixed rails before adding mounts or claiming the other stages. The old 434 catcher results remain separate.

## Reproduce

This directory is intended as a distinct sibling of the N4 artifacts under `.../turntable/correction/`. The N4 sub-run uses the adjacent **full** `correction/` checkout containing `build_600_front_release_cradle.py`, `screen_600_detachable_bench_catch.py`, `rank_600_side_release_routes.py`, corresponding `geekservo-fit` original assets and their normal imports. Name the directory holding those source files, *not* the MPD output folder. The paired rails use the same inputs minus N4, independently verified from the frozen 600 `correction/` archive. If using two different paths, supply each explicitly. `source-inputs-sha256.tsv` records the direct build entries and frozen MPD references. Read actual LDraw source transforms; blindly renaming a `.dat` is not allowed.

`QC_FROZEN` must point to a read-only checkout of `dd9887f89cb694b91a218a5c93368be3f4a5aa34` with issued Git objects for cdd8e07 and the unchanged original `mechanism.js`, meshes and Python entry points. Requires local Python3/NumPy/SciPy/Node, not a network/signed-in window. From this directory:

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_vertical_sat
QC_FROZEN=/repos/quadcuber-frozen OPENBLAS_NUM_THREADS=1 python -B screen_600_two_rail_yaw_rejection.py ../ 600-two-rail-yaw-rejection.json
QC_FROZEN=/repos/quadcuber-frozen OPENBLAS_NUM_THREADS=1 python -B screen_600_n4_continuous_first_contact.py ../ n4-plus-cup-continuous-first-contact.json
sha256sum -c SHA256SUMS
```

仓库把 958KB 原始输出放在 [连续首触全量 JSON](raw-continuous-contact.zip)；先在本目录副本解压。若核验原样 8 项 SHA，把本目录的 `README.frozen-original.md` 当作原 `README.md`（这段说明不计入证据）。
