# Separable three-part stock drive-seat interface to the 35-part short-axis cage

Adds one original 32524 and two original 2780 parts to the separately named short-axle-box candidate. This describes a **mechanical attachment location only**. Nothing connects the cage to the old digital center-palm actuator or to any actual servo. The original crown safeguards are not solved by this joint.

The native compression test at a +0.025 mm virtual perturbation indicates the new cross-beam can meet the lower face of the corresponding candidate ring. Each added part was sampled over the candidate 0…24 mm downward stroke **only against the original G2 foot assembly**. No strict crossing was detected there. The old entire palm, lateral insertion through the entire physical wrist, spring elasticity and actual two-way hardware holding are outside the proof.

Use the same original c5835d input and exact stock cache as [the independent short-axle box](../palm-g2-short-axle-box/README.md). No third-party mesh is distributed:

    sha256sum -c SHA256SUMS
    OPENBLAS_NUM_THREADS=1 python3 -B seat.py /exact/c5835d /existing/palm-64781-slide-sweep/extract.cjs | cmp - witness.json
