# An independent lower anti-roll bearing that leaves the moving front pins intact

**HOLD.** This is a new single-direction compression route attached to stationary structure. It reuses the valid upper follower from the immediately preceding gapped roof variant, **not** the rigidly binding earlier two-shaft variant.

## Real original pieces and direct load path

The OEM **6632** thin strip (axle ends, not all round holes) spans between genuine W16 and W32 stations at U±8. The prior **backup** W16 43093 axle-pin now connects two native 4 mm keyed strips; its one outer 32123a sleeve is replaced by the new top strip. The prior lower backup plane and fore-face gap are not raised: the new upper strip starts at W12.4 while the old tray foot ends at W11.6. Original moving front 2780, carriage pins, front pressure planes, old 1152 arm geometry and R5 remain. No modified parts, extra 39790 or unknown asset.

Through the true W32 outer eye, a separately located series of stock 62462/3713/32123a connects the 6632 in **compression** to 43857 at V128, then to the true 32523 floor bridge at V136 with a sole at V140. Two actual 2780s per side tie that local low pad to the floor structure and the existing grounded W40 crossbeam. This is not a software stop and carries no asserted tensile or stiffness rating. The first alternative W40 reach using the longer 32449 is rejected: its real stock pillar/pin collides with the frozen F wing and old guide.

Each actual reaction face against the moving transverse beam is **9.2798, 7.5860 and 11.5120 mm²** at W0/W4/W8, respectively. The thin strip-to-vertical stack interface is **9.82108 mm²**, floor-bearing junction **9.91966 mm²**. The retained moving front V2780 has at least **1.27960 mm U-direction separation** from the new lower rail at those centers. The lower strip receives a load, but that does not say the rest of the carriage has clearance under roll.

## Useful one-sign result, actual obstruction and a separate static relief variant

Downward roll probes at W0/4/8 show true new lower strip engagement by the 0.05° sample. With the original **stationary** fore-column axes and W16 crossbeam pins installed, that same first sample still has former nose-to-pin obstructions; it is not a parking release.

For a separate geometric comparison, move only the two fixed fore-column full axes 4.00 mm farther downward and replace each **fixed** W16 2780 (not either moving residual pin) by a native **32002**, with its 4 mm segment above and 8 mm segment down. The two quiet full scenes and nominal W travel are clear in this sampled comparison. At **W8** in this relief variant the first down-sign strict sample involves only the stationary old cross16 and the new low rail faces—no moving residual pin vs fixed pin. At **W4** the original moving pin still cuts the stationary cross16 throat/tube edge in the same sample, and the inner eye can also hit the original landpin. The remainder of the trajectory is **not** an approved two-direction limit. The shifted axis has no verified axial retention; the shorter upper pin bite and separation under load are unknown. Both rigid lower contacts nominally touch, so no tolerance margin is inferred. Existing fore working cam/keeper angles and retention are not changed by this check.

No measured force, automated parking permission, physical handoff, or rig operation. Do not replace a needed load or retention test with an interference witness.

## Frozen replay

Python 3 + NumPy. Immediate sibling `qc-four-arm-11478-relaxed-roll-roof` with its exact nested source histories. The only additional native part is c5835d5 Git `mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/parts/6632.dat`, SHA256 `a79de214f796e2cfcae6e2327e69ae0674f3a9727b64ab3d644203d18fde394a`. Optional `--root`, `--base`, `--stock` refer to the same sealed native source layout.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
