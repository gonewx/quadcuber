# Separate 35-stock-part short axle and crown candidate

Independent CAD alternative, not an alteration of the original 3708 center-palm or the existing G2 parked fixture. This assembly pairs four short stock 55013 heads with four original 3713 crowns supported independently; it uses the modified virtual center for the 64179 strictly within this branch of the design. Nominal coordinates are relative to the frozen original right-handed palm origin.

The four molded shafts end at Y−28.2 rather than the Y−28 crown datum. In each nominal geometry the assigned upper/lower stock geometry gives local signed axial shoulder examples at +0.025 and −0.825 mm. The independent crown faces have a direct lower pressure demonstration at a −0.025 mm perturbation. This does not provide upper crown retention, a clamp, measured axis tolerances or hold pressure.

For the 35-piece native moving candidate versus the 23 isolated G2 stock parts, 193 modeled displacement stations from 0 through −24 mm in Y did not report additional strict crossing. The script purposely excludes the replaced older central stack **and does not include the independent exterior frame or all stationary wrist pieces**. This is evidence for the individual placement case, not an assembly order, a promise of actual whole-machine clearance or proof of a real central motor coupling. Other service paths remain distinct; do not assume arbitrary side insertion.

Use the exact original fixture files described by [the independent shoulder study](../palm-g2-dual-bore-and-short-shoulder/README.md). No meshes are copied or modified. This packet is a local digital experiment only:

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B box.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
