# Independent LEGO Technic 56 mm carrier, v2 (CAD only)

**51-part digitally tested subassembly, not an installable or powered machine.** Both prebuilt MPDs open directly in a compatible viewer and contain full native parts. Start with **carrier51-zero.mpd**; **carrier51-index90.mpd** shows the same seated rotating group advanced 90°. These are separate nominal poses, not a motion controller. No motor, drive gear, clamp, or artificial cube is included.

## Checked

- **51 original stock instances: 21 fixed, 30 rotating.** Genuine 18938/18939 bearing ring halves keep the actual X-aligned connhol3 ports: four per half, nominal absolute X=16 and Z=8, upper ports Y=−40, fixed ports Y=−56, outer mouths absolute X=20 (right-handed millimetres, +Y up; native LDraw files are Y-down, 2.5 LDU/mm). Upper X pins locate the connected 6536 elbows and rails; lower pins connect to the new independent legs and two sole beams. No 600 cup, bed or output instances are reused.
- Seated static native-mesh screen: **0 unexpected strict crossings**. Across **73** yaw samples every 5° from −180° to +180°, the only fixed/rotating strict pair is the native 18938/18939 bearing pair, kept explicit. This is not a continuous or tolerance proof.
- Complete rigid rotor lowered from +40 mm in **161** sampled poses (0.25 mm). The only strict pair is again the native ring, first sample at **+5.50 mm**, witness (11.7591, −46.4, −8.9851) mm. **Rigid top insertion does not pass.** Actual snapping/deformation, assembly and retention need separate verification. The result is not an instruction to force the ring.
- For the ideal centered 56 mm box at working bottom Y=−28, no tray stock enters the nominal box under the native mesh/vertex screen. Actual cube seams, retention, indexing, off-centering and loaded operation were not verified.
- An observable stock rotor pin is the virtual index at (24,−40,8), then (8,−40,−24), (−24,−40,−8), (−8,−40,24), and back to its starting point after a full turn. This is not a real HOME detector, detent, indexing accuracy or hold-torque result.

## Rejected 94-piece predecessor

The two **independent-dock-v2-… MPDs** are retained as diagnostic replays only. The 94-piece static screen had **54 unnamed strict crossings**. Exactly one unnamed strict pair involves a bearing ring: **18938 + primary 32269 (20T)**, witness (30.286, −50.1276, −3.573) mm. The reverse pair traversal in JSON reports a second valid point. **red-witness-default-20T-to-bearing.mpd** isolates both original parts at the same failing transforms; only the 20T display is recolored red. The lower staged 32269/32270 pair also intersects at the default phase: (50.1422, −73.2, 2.59) mm. No default phase, gearing, mount, assembly path or actuator passed. The 110-piece first prototype and intermediate two-stage variants were superseded, not included or offered.

The reference for a *separate* drive is David Gilday's [original MindCub3r instructions](https://www.mindcuber.com/mindcub3r/MindCub3r-v1p0.pdf) (PDF pp. 18, 21, 44–45), [original site](https://www.mindcuber.com/mindcub3r/mindcub3r.html) and the [LDraw 32498 definition](https://library.ldraw.org/parts/5794). One 32270 12T → 32498 36T and the two native round bores on the 36T motivate a separate concept, not a proved gear phase or two-way torque/retention result. The author gives ~57 mm for his own arrangement; this is an independent 56 mm module.

## Replay and attribution

Extract [the original-checksum evidence pack](carrier51-and-94-rejection.zip) first. Fast artifact audit, Python ≥3.9 stdlib, no network:

    sha256sum -c BOWL94-SHA256SUMS
    python -B check_bowl94_bundle.py

For a fresh native mesh replay use Python 3 + NumPy and unchanged Quadcuber archives. The archived helpers provide raw part definitions, transforms and mesh crossing, not reused complete 600 objects. Set these paths and run in the extracted package directory:

    export QC_FROZEN=/path/to/quadcuber-archive-at-dd9887f89cb694b91a218a5c93368be3f4a5aa34
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
    SRC=/path/to/quadcuber-archive-at-b02261da3c4a692feac8583e2d0aa5838958e2e1/mechanical/experiments/three-way/stock-technic/turntable/correction
    python -B verify_dock94_static.py "$SRC"
    python -B verify_bowl94.py "$SRC"
    python -B check_bowl94_bundle.py --make-witness
    python -B check_bowl94_bundle.py

MPDs keep the original authors and per-file CC BY 2.0 and/or 4.0 attribution headers. The outer assembly, transformations and checks are specific to this experiment. Definitions are embedded unmodified; only the outer witness instance colour is changed. [LDraw's original library and attribution guidance](https://library.ldraw.org/library/official/CAreadme.txt), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No affiliation, validation or endorsement by LEGO is claimed.
