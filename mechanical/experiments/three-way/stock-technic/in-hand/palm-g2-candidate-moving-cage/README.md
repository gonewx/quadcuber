# Same-group moving cage candidate for G2, native CAD only

Do not mix this variant with the stationary fixed-U support beams. Original four 3713, four 3708 and four 32123a remain at their original initial positions. The original moving 64179 crossmember is reused **4 mm higher** (center Y −112, formerly −116). A second real 64179 (center Y −136), four 32316 columns, two 32524 lower seats and twelve 2780 joining pins are added. In this candidate the entire 32-piece group belongs to the same moving parent. This is a replacement design, not compatibility with the original fixed -116 location or an alteration to the original project branch.

- Genuine stock seats have first pressure probes against all four original axle ends at the 0.025 mm downward relative sample. That pressure topology does not capture the old axles in tension or laterally. In a virtual fault probe, both ±2.125 mm Z offsets of the four complete column subassemblies can lose two original support footprints without strict collision; each lost pair has 0.125 mm geometric separation.
- The redefined parent geometry was checked at 193 virtual positions, Y=0 through −24 travel, against the independent G2 local parts only. No strict mesh crossing was found. This does not validate fixed wrist enveloping, the prior static-U fixture, or the act of reaching this starting position in a physical machine.
- The check deliberately moves all candidates as one CAD group. It cannot prove that the four original axles move with a new cage when the motor turns, that two other supports already carry the cube, that the G2 plate is anchored and driven, or that the fourth actuator/wrist is physically rigid. Those are independent acceptance gates. No real removal, power or movement was performed.

Run against the same original MPD and exact local stock cache as [G2](../palm-g2-dual-stock-seats/README.md). Its enabled source configuration is hash-bound. Python 3/NumPy/SciPy and Node:

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B cage.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
