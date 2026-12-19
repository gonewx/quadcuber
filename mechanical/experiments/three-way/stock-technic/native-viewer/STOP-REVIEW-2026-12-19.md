# Turntable and single-hand stock stop review

Status: **HOLD**. Finite mesh checks on frozen stock-part configurations. No physical testing, build release, or whole-cube solve is represented here.

## Single arm + turntable: high cup D

On the existing right support assembly with p1 omitted, OEM 32523 at [64, −80, 32] can be mounted on OEM 6558 at [56, −72, 32] in place of the old 2780 at that rail station. A +X 24 mm pin approach passes 481 samples when expected mates (the outpost, rail and stop) are excluded. Neither this nor the nominal rigid mesh certifies real force capacity, friction or pin grip.

The supported stop fails the noncommon restraint requirement. Rotating it about its pin axis to −15.25° while rotating the prior under-support group about its real X pivot to +15.25° gives 62 clear sampled relative stops. At that state the bar can still move −Y 8.05 mm and then +X 120 mm with both keys left in place, at 162 and 601 sampled stations. A single circular pin connection is therefore not an independent anti-roll solution. Next test a second, noncoaxial stationary seat instead of counting a lone pin as anti-roll. Recomputed local JSON SHA-256: `56062703c22fac91670525a8fca66b29d1edb79ae6d1f681d0728eda32146d3a`.

Low-variant provenance: the published 600 reference at `2ab1e370aaf993b19829c6c44450ec9c0934828c` does not contain 32209 in its historical MPD. Do not apply the zero axial space result at the 32209 flange from another CAD layout to that reference or to the unrecovered low61 variant.

## Single-hand: terminal stop at Z4/Z12

Both genuine 32523 placements have contact at X52.4 (overlap of face fragments 0.209807 mm²) with OEM shaft 4519. All six rear-side pin approaches (three at each stop height) pass 193 sampled positions; all six front-side pin paths are already obstructed 24 mm out. No existing material provides a straight X anchor on the six tested bore centerlines over X44.39…68.01. The seated 15100 root is on an offset Y axis, not a direct pin seat from behind the stop.

Either fixed stop intersects the shaft at the first sampled −X0.125 mm retreat. An independent rear bridge must be removable before the specified 4 mm shaft retreat. Neither a rear bridge nor loaded operation is verified. Recomputed local JSON SHA-256: `16f2ea9079246e86f933b7fcb6c54705bee2a432736ac2debcab1aaf189b3b84`.

Source geometry and dependent archives are not redistributed here.
