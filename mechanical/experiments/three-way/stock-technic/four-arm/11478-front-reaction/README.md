# Independent front compression feet for the four-arm tray

**HOLD for loaded transfer and operation.** This fixture adds two front pressure patches and gives each its own direct compression path. It closes the *nominal signed reaction geometry* missing from the rear-only 89953 shoes. It does not prove newtons, actual simultaneous four-way sharing, seating during a moving cycle, or true keeper permission.

## Parts and original-frame links

Coordinates in mm, +V down. Both models are separate fixed layouts: h0 with d20; h13.25 with d32. Preserve the two rear short spring shoes, the original tray/32524 catches, open bed, both 24316/32316 keepers, the 1152 wing instances at zero roll/q0 and R5's four 39790. No new drive, sensor, print, alteration of original R5, or assumed inventory.

- New front feet: two 18654 ring pads **(U±16, V40+d, W+8)** supported by two real 43857 beams from W+8 to W+16, plus two 2780s. The original two 2780s at U±16/W+16 in the *prototype* landing assembly are exchanged, not stacked: two actual 6558 span 24 mm, crossing the 43857, cross16 and lower original 15100 eye. The short old fasteners only covered the last two. Press-fit and elastic retention are not measured.
- In a cantilever-only arrangement, the real front pad has W≤11.6 and the old cross16 bearing starts W12.4. Its compressive patches are separated by at least **0.80 mm**; it cannot balance front vertical loading by compression alone, and must not silently rely on the axle's pull-out capacity. Add separate real columns at **the same U±16 and W+8 as the fore feet**. The 43857s press directly on the top face of those coaxial originally shaped 62462 tubes. A new **32316** crossbeam at V120/W+8 sits on the prior two U±16 underlying datum beams; the bottom sole remains V140.
- H0 adds 2×62462 + 3713 + 32123a per side around 3707. H13.25 uses 2×62462 per side around 3706. The two arrangements do not swap height in-cycle. In h0, the longer **32524** lower crossbeam is a rejected branch: it intersects both original 40490 keeper towers. The 32316 reaches the true U±16 holes and its lateral bounds clear those towers. Neither bare column shaft is proof of bilateral axial retention or capacity.
- Measured mesh patch areas are **8.32736 mm² per front tray contact**, **10.46091 mm² per front bridge / direct column top**, **11.51195 mm² per new base / underlying R5 route**. The rear pads have **6.90193 mm² each**. Original catches remain independent and are not deleted to obtain these findings.

## Reaction direction and built-in ways to fail

The end-pose support region spans both signs of W. For an upward normal, the **front and rear torques about U are opposite**, not both rear-only. Actual patch centroids give W≈+8 (front), −10.50982 (rear). For a *normalized centred* vertical demand, the four-patch geometry permits positive force shares (front pair 0.56780, rear pair 0.43220). This is a statics existence example with symmetric offered contact areas, **not** an installed force ratio, stiffness, or guaranteed simultaneous seating. The front shoes cannot pull down and are not retention claws. For a rigid diagnostic tray pitched −0.10° around U the front pair strictly intersects and the rear pair does not; at +0.10° the opposite occurs. Both signed examples may also engage the old lower catches; these are geometric classification tests, not designed motion or physical elastic response.

A tray still held **0.40 mm high** continues to miss both new front pads despite possible shortening of both rear springs. The added geometry corrects the sign/stance problem, not the custody or load gate. Preserve the independent support, keep the old lower hard catches, and do not attempt a turn, release, or unsupported free descent.

## Access, limitations, and replay

At the tested 0→60° samples the parked keeper hardware does not cut the new front pieces; the pads/43857s alone have a **0.40 mm W separating bound** to the keepers' W=4 envelope, not a global margin for all moving pieces. With the empty tray, open keepers and keys parked, each new axial component was sampled in staged order: straight column key **40 mm** before its sleeves and toe, sleeves from above the installed lower sleeves, front stack pins through **24/16 mm** lines. Fourteen local staged moves at h0 and ten at h13.25, pitch/assembly increments documented in the JSON; no unpaired strict crossing at 0.5 mm stations. This doesn't establish hand/tool access, seating insertion force, structural tension or dynamic bearing binding. Use of original CAD is not a building instruction or run permission.

Python 3 + NumPy. Pin the sibling `qc-four-arm-11478-series-bearing-feet` and its existing nested inputs. There are **no additional asset downloads or CAD files** beyond this parent (dd9887f and c5835d5 Git inputs). Optional `--root`, `--base`, `--stock` can locate matching inputs. All large kinematics remain out of this package.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
