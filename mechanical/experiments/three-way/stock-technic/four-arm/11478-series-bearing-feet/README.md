# Two actual bearing shoes and an independent hard tray catch

**HOLD.** Two original 89953 shock bodies can be placed in the true end-station fixture with separate local pressure patches and a compression return to R5. The old grounded tray feet remain independent hard backups. No mechanism has been installed, powered, loaded or permitted to rotate. This does not complete the dual latch/interlock.

## Actual topology, no invented force or anchors

Units mm, (+)V downward. Each zero-roll/q0 model is a **separate assembly**: (h=0,d=20) or (h=13.25,d=32). Same 1152 arm pieces, original tray and original 120-part R5, no additional 39790. Each side uses:
- rear primary 43857 shoe centred (U=\pm16,W=-12,V=d+39.6+q); its forward-most W is −4.4, outside the old keeper's nominal W±4. Genuine 2780 at (U=\pm20,W=-8) connects shoe to the upper native 4255 eye, while 4254 lower eye sits at (U=\pm24,V=d+80,W=-8). These are the two moving rigid components of the stock **89953** soft coil shock, not distorted CAD. Its native eye separation at free opening is 44.0 mm. The audit does not simulate compressed coil mesh or friction.
- Lower 2780 at (U=\pm28,W=-8) connects the true piston eye to a fixed 43857 at (U=\pm32), which is a real two-hole row with 8 mm pitch. A native 15100 changes to the V hole at (U=\pm40). Then load is carried in compression through 4 mm 32123a (h0) or 8 mm 3713 (h13.25) and a stock 32525 backbone (V120,W-8), via existing underframe (U\pm16) to R5/V140. Pinned joins and true planar overlaps are checked. The 4 mm stack uses 6558; the 8 mm stack uses 3705 without a proven hard antipull stop. The two compression paths have the same grounded base but are not borrowed from the backup 32524 land rails.
- Genuine planar rear patches on the same tray crossbeam are **6.90193 mm² per side**. Each fixed eye/axial spacer patch is about **8.32736 mm²**; spacer/backbone **8.32736/7.12987 mm²** by height; at each of the two backbone/old-underframe planes the patch is **14.69654 mm²**. These are nominal geometry, not measured strength or simultaneous sharing. Each spring is independently connected; both shoes are behind the tray centre plane and provide **no forward contact**. An individual circular U pin can still pitch (true ±2° sample escapes checked without tray): the rear-only feet cannot by themselves carry or steady the cube/tray. The wider actual **32316** span gives front and rear contact at its aligned stop but physically intersects the old keeper in held extended states, so its pressure arrangement is rejected, not used as a spare passing case.

## What the geometric load inference does and does not say

At the nominal shoe contact position the eye spacing is **40.4 mm**, i.e. **3.6 mm shorter than authentic free CAD**. The same old 0.40 mm hovered tray (both old rigid feet open) can still bear on each separate shoe in this new architecture, but it corresponds to **3.2 mm nominal elastic shortening**, not an input lever giving authorization from a shared height. At 3.6 mm above the original seats each contact can just touch with **zero nominal shortening**; at 3.7 mm both patches have opened. A shortened intact coil, with moving eyes aligned, transmit axes not bottomed or jammed, and no other parallel load path supporting the eye, would generate a compressive reaction. Geometry supplies neither a lower bound in newtons nor proof of an actual in-service spring/carrier; overload, hysteresis, lost motion, force direction under pitch and damaged lips remain unmeasured. Positive reaction at each foot also would not measure the weight fraction or prove that alternate custody of the cube can be released.

Real geometric bypass rejection: forcibly hold just one of those genuine shoes at its authentic free position while the other is placed at its nominal compressed geometry. Vertical lowering from above clears that shoe 3.7 mm above the seats and touches at 3.6 mm. At **3.55 mm** the actual tray crossbeam strictly cuts the frozen left or right shoe. Thus the nominal tray-position path cannot get past an unyielding primary foot by setting just the other foot. This is tested pure vertical and not an assertion against arbitrary tilting or a broken spring. Neither this condition nor the spring position is mechanically connected to either bolt yet.

## Independent safety backup and signed upset

The unchanged two grounded seated 32524 rails below the original 32523 feet make a hard normal-direction catch. If the left, right, or **both** primaries are removed, the nominal original tray can still sit at both hard planes V64 or V76. At **+0.02 mm** forced downward continuation both real feet already cut their own 32524s. This does not require a shock, moving shoe, slider, sensor, command or latch to exist. Modelled no-free-drop outcome is only for a correctly registered tray already at the seats; if floating it has a real gap and must remain independently supported through approach rather than dropped. Same signed hypothesized plan shifts (U,W=\pm1) mm and roll about W (0,\pm0.75°) still hit an original hard catch on each tested straight lower path. With roll, the first hard sample can already be at −0.150 or −0.125 mm and occur on only one side, sometimes via a peg with no useful pressure patch. Hence no tolerance certification, two-side support, or full 3D capture follows.

Remaining minimum gates: an actual anti-pitch keyed guide, verified installation / lower axial capture and usable coil overtravel with units, return branch and physical link from each independently loaded foot to each corresponding original latch, evidence that an external pusher can't defeat them, and retained focal support during any handoff. No calibration change, purchase, electrical feedback or hardware operation.

## Replay

Python 3 + NumPy. Same exact 7f099c2 nested open-bed inputs and the frozen `qc-four-arm-11478-independent-bed-gates` parent package. The only additional source is known c5835d5 Git object `mechanical/experiments/three-way/stock-technic/in-hand/five-89953-soft-shock-source.zip` (SHA256 `0096b9018805a26555380f1a3564a1b4c026262cc78f245826478ee6a3d4ba19`; no unavailable mesh). Original dd9887f base used. Optional `--root`, `--base`, `--stock` to resolve the frozen source layout without any download.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
