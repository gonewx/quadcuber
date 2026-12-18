# Front shoe and residual V pin retract **together**

**HOLD.** Both OEM front shoe cartridges have a short sampled side path at the existing four-arm bench fixture. The actual retaining 2780 is present in every normal model state and is carried sideways with its shoe. Neither the parked pose nor the fixed fallback is authorization to operate the machine.

## Frozen common setup and new parts

Both original held trials (h0/d20 or h13.25/d32), old R5 and its four existing 39790, all 1152 wings at zero roll/q0, two 4 mm lowered 11478 fallback rails and the original tray are unchanged. Each working front pad still has **8.32736 mm²** native contact to the tray; 43857 to the same direct front column retains **10.46091 mm²**. Neither number measures force.

Per-side moving group: **original 18654 front pad, original V-direction 2780 and original 43857 beam**, plus a stock U-direction 43857, 15100 sliding eye, and 2780. The W16 fixed vertical root is switched back from experimental 6558 to the true previous short 2780, keeping its lower two mating layers on unchanged geometric holes. The old long pin prevents the slide: its existing working seat is not a sliding joint, and the separated rigid front V pin intersects the long mounting pin as the slide advances. No pin is cut or taken out of the machine envelope to produce the new park.

The W axis is high and outboard at U±24, V32+d, away from the original front pin. A real 32140 upper bridge, 32523 lower bridge and 32523 tie attach to the already fixed outer key tower at its actual V40+d / V48+d W holes (2780s), rather than sharing the old 24316 axis. The long alternative 32526 upright hits the existing F wing axle/tie and is rejected. Each guide uses the stock 3705 shaft, 3713 park shoulder and outer 32123a. The true eye engages 4 mm of shaft at the working endpoint. Its own single round shaft does not prove anti-roll or positive axial retention. The 3705 guide can nominally feed axially from outer +W, independently at each side with the tray absent; there are **65** nominal positions over 32 mm without unpaired hard crossings (pin/ring fits explicit). Attempting the same from the inner direction strikes the actual old hinge 2780. Finger/tool access and a tested assembly under structural load are not claimed.

## Controlled geometric stages, and disallowed shortcuts

Keep the other support present and verified before reversing the outgoing one. For the modeled transition only, the tray is independently held **0.40 mm above** the front faces, both original keepers open 60°, shafts parked, and the rear springs not assumed a substitute for custody. Each complete front assembly was translated individually 0→8 mm in the **+W** direction, at .1 mm stations, with the other side at a held working or park position. Those paths have no detected nonmating hard crossing, not a continuous certification or an automatic interlock. At W0 the true moving 15100 eye cannot advance a further −0.05 mm into the unchanged keeper tower; at W8 a +0.05 mm attempt hits the genuine 3713, which has about **7.12987 mm²** of axial compression back to the 32140 guide. The two hard shoulders limit stroke along W in those nominal configurations; they do not prove held loads, real latch/pin capture or calibrated position.

At settled +W8 the true foremost pad and original residual V-pin are still in the scene, with front tray W gaps **0.800** and **1.19979 mm** respectively. Conditional results for isolated downward geometry, with no force inferred from height and rear compressed hardware excluded from this falling-body counterfactual:

| Truth state | First strict downward sample below working plane |
| --- | --- |
| Both complete cartridges truly +W8 | **4.05 mm** at both previously frozen lower 11478 catches |
| Both short of park at W7.0 | **0.05 mm** at the original two fore pads |
| Only one parked; the other intact at W0 | **0.05 mm** at the unparked fore pad |
| Only one parked; other pad lost with its residual V-pin still at W0 | **0.85 mm**, specifically the retained original V-direction 2780 on that side |

The one-side/drop counterexamples are failures, not sensors. Until a real mechanism limits roll, holds the guide shaft/parking shoulder axially, independently proves two released endpoints and preserves actual alternate support, none of these tests permits any unassisted motion, turn, release, or drop. No measured fore/rear load, no assumption about servo strength or a different 39790 count, no new hardware operation.

## Replay

Python 3 + NumPy. Sibling `qc-four-arm-11478-positive-backup-gap` and its pinned native chain (no added untracked CAD assets, exact object hashes in JSON). `--root`, `--base`, `--stock` optional. Remains an isolated review package.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
