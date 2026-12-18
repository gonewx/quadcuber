# Fixed-U support and original 24 mm pillar withdrawal are separate gates

The original center group includes its original four 3708 axles, four bushings, four upper 3713 caps **and** the original 64179 open crossmember. Both reference supports are genuine unmodified 32278 parts at Y −128, centered at Z0 and Z+8. Original q48 frozen native geometry is used throughout. Neither this report nor the right-side X40 module is the complete single-hand robot.

- Keeping the support beams where their Y−124 faces support the original axles obstructs the first 0.025 mm center-group downward probe. A fixed-U load path is not a complete unload transfer.
- Shifting both isolated supports +16 mm in Z first clears the four axles/bushes, but not the original 64179 that moves with them. Its first strict crossing in the 0.125 mm downward sample set occurs at **4.125 mm**, far before 24 mm.
- The original crossmember's Z interval is [−28, +28]. To prove complete separation by the Z axis alone, the two beam bounding envelopes must shift more than +31.6 mm or −39.6 mm. This is a sufficient axis-separation screen, not a necessary no-collision threshold for every possible native pose. At +32 mm the two *floating* support beams show no strict crossings against only the center group over the sampled downward stroke, with just **0.40 mm** Z clearance. This is not a path for getting the beams there, does not clear the fixed palm, and does not verify an actual two-sided pickup, a stop, or return to home.

Preserve real support before any transfer; the present source doesn't authorize, simulate, or prove any physical operation. No parts, sensors, or motor commands are supplied.

Run on the same native snapshot and exact stock cache as the [sibling X40 witness](../palm-fixed-u-x40-local-return/README.md):

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B clearance.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
