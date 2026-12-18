# Compact shallow tray: native rail capture and real two-height roots

**HOLD for any live sequence.** The measured quantities in this study are CAD geometry, not readings from an assembled machine. Same 8-part shallow body, same sharp 56 mm ideal cube, the same 1152 native four-wing instances at zero roll/q0 and the original untouched R5 frame (four existing 39790). No component is routed below the modeled V140 floor. Two distinct fixed fixture configurations, not a mechanism that changes heights while carrying a cube.

## First rail and body eye are not equivalent to whole tray support

- At fixed V68 and V80 the longer pair of authentic 55013 rail heads is captured between native 32523 counterbores: −W0.05 already crosses one true throat, +W0.80 sample does not, +W0.85 crosses the opposite throat. This is hard axial capture with nonzero play if both caps are attached, not a collar-friction inference. With the outside cap uninstalled the native −U rail must withdraw beyond +W35.8 mm to leave its closed eye; 36.0–37.0 mm are local released samples; the next 37.5 mm sample already hits existing F 2910. That is not reachable by unlimited external insertion and does not provide a second positive rail-parking catch.
- The shorter authentic 32209 leaves the same-size moving eye beyond 19.8 mm; 20.0 mm sample is free. In the first U±8 comparison its subsequent near left 42.5 mm sample hits the original F 2910. Genuine throat catches remain on both signs. Native short stops at W0 and +8 show 0→8 compatible sampled positions and hard interference at −0.1/+8.1.
- The moving OEM 15100 has no flat normal patch to the tray's true 32523 underside at V44+d. A body-only forced approach (pin excluded) is still clear at +0.4, and crosses at +0.8. That attachment cannot be passed off as a verified compression seat. The rooted closed/V68 U±8 structure can nominally fit; the as-drawn opened/V80 U±8 structure hits original 32123a and conflicts locally at the six tower tails. Its positive fixed-root faces do not turn the separate mobile eye into a bearing surface.

## Improved flat-foot case, two rooted U±16 reference fixtures

Two 6536 carriers provide genuine **8.32737 mm² per side** planar tray→carrier compression at V44+d. Each has a true W round eye at U±16, while its V stud/root stays U±8, with a real 32062 axle in the original center hole of a shallow 32523. The two round-eye shafts are genuine 32209 at W center 5.2. They use separate tower bores W−8/+16/+24, not simplified long axes without closures.

- Closed h0, d20, rail V68: six original 32524 towers → 15100 brackets → genuine 4 mm 32123a spacers → the fixed guide beams on the known R5 underbrace. Each chosen root stack has V120/V124 compression patches **8.32736 / 8.32737 mm²**.
- Open h13.25, d32, rail V80: six **shorter 32316** towers → 15100 brackets → genuine 8 mm 3713 spacers → the same root positions. The two corresponding original pressure patch sums are **8.32736 / 7.12987 mm²**. Each original 6558 engages a different three-part stack at the actual physical coordinate, not moved in software. The two rigid scenes both have zero detected nonmating crossings when seated.
- In each stationary setup the 32209 head witnesses remain hard on both axial signs; both tray return directions share the same W0→8 sampled path, with physical bounds witnessed at W−0.10 / W+8.10 against actual towers. The h0 and h13.25 fixture geometries are independent; a nominal positive sampled return is not a continuous tolerance/load or certified retention result.
- With both outer W+24 tower caps **not installed** and the shallow body already aligned, each shaft can feed/retract 0→24 mm across 49 measured CAD stations in the actual rooted context. This supports a staged pre-mount, not in-cycle undoing of the anchored caps, parking the loose shafts without a keeper, or safe live insertion. With either closed eye approached from above and its shaft in place, nominal native geometric penetration is already visible 5.0…0.1 mm above seat at tested positions. A true independent support and sequenced physical capture are required between that vertical stage and any horizontal stage.
- A bare 32062 cannot be called positively retained up or back; neither actual clip force nor real drive binding has been measured. If the whole fixture is assumed already seated, compact tray geometry at d20/d32 begins below the 56 mm ideal horizontal-rotation cylinder by **8.402 / 20.402 mm** respectively, which checks only loaded-workpiece spatial clearance. It does not authorize turning with unresolved body retention, hard vertical stops, custody, actuator sensing and mechanical permission.

## Replay and exact stock dependencies

Python 3 and NumPy. Same fixed native inputs dd9887f and c5835d5, the five pinned peer study manifests below, and three existing licensed LDraw source parts from the same project's separate D-low evidence (not the D mechanism). The extra stock source consists only of **32209.dat, axleho10.dat and axleho12.dat** in the supplied assets directory. Their exact SHAs are verified in the script. The missing standard axlehol3 primitive is fetched by exact Git object c5835d5 from that same repository, not approximated or taken from an arbitrary user machine. No network fetch at replay.

```bash
set -o pipefail
sha256sum -c SHA256SUMS
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d --common ../qc-four-arm-11478-common-case-datum --split ../qc-four-arm-11478-split-centre-support --cross ../qc-four-arm-11478-crosslinked-centre-support --ground ../qc-four-arm-11478-grounded-guide-duty --swing ../qc-four-arm-11478-outboard-short-swing --asset ../qc-600-D-low-stop/assets)
python -B audit.py "${args[@]}" | cmp - report.json
```
