# Stock four-arm equalizer routing: hold

Candidate links are not a build release. Native 2910 piston-eye pickup centers are [72, −48, −8] and [72, +48, +8] mm in U,V,W. Each pivots about U and takes a push/pull load along its own V guide. The nearby stator anchors at V −108/+108 are fixed; they are not drive pickups. The movable pickups are 96 mm apart along V and 16 mm offset along W. A stock 32523 with 16 mm end-pin spacing cannot span them directly.

For a possible U-axis, fixed-center, equal-arm reversing beam, real stock 32523 centered [112, 0, 0] with basis columns [V,U,W] has no strict native mesh intersection at −9.125°, 0°, +9.125°, in the single tested bilateral q=+1.41 mm geometry. The corresponding 4.8 mm square nominal rod proxy along V from 0 to ±48 at W=±8 has a clear bounding-box corridor at U112. Both corridors at U128 intersect V32 beam boxes. This is a stationary package sample, not a statement about all arm states or the guide or pivot manufacture.

A direct U112-to-U72 rod proxy at V=±44, ±48 and ±52, W=±8, crosses the native AABBs of piston hardware and the moving U80 6536. At V=±56 and ±60 the remaining AABB candidate is the 2910 piston. None of these dogleg checks certifies collision of actual proposed rods. A U-axis crossover must ultimately deliver V-oriented force at each eye rather than apply thrust along its pivot axis. A fixed center support/independent pushrod route remains open, as do loads and service travel.

Independently replayed local JSON SHA-256: `7be5ca77aee89f6b12c83d67a99cc296036ef7dfaea6ed1d8432f5de31aafa5d`. Geometry and dependent archives not redistributed.
