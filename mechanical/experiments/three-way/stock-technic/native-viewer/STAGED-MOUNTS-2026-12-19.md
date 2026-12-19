# OEM local mount and reverse assembly witnesses

Both candidates remain on HOLD. These are finite CAD measurements that include the named original surrounding parts. They do not prove tool or hand access, snap deformation, real loads, manufacturing tolerances, or clearance between samples.

## Four-arm round equalizer bracket

Replayed the candidate from ROUND-EQUALIZER-BRACKET-2026-12-19.md with the ten original jig stages: both inboard half-bushes, 6632 U126, 6632 U118, the two 3706s, both rear half-bushes from the opposite direction, 3673, and the moving 6632. Each piece has a local 22 mm approach at 0.25 mm spacing. All 10 and their reverse stages clear in the nominal scene with the explicit pin/snap or bushing/axle mates (one owning part each) excluded where necessary. This does not imply pieces can travel from outside the whole assembly or are self-supporting halfway through assembly.

Stock 32123a half bushes centered U146 and U158 give shoulders at U148/U156 against OEM 39793, but depend on friction on each smooth axially uniform cross shaft. The longer tried integral-stop 55013 has its shoulder at U178.7, 22.7 mm beyond the rear nominal face, so that position does not provide useful loss-of-axle travel limitation. Positive axial retention is still open.

The 1° 722-state two-bias pad-only scan found a maximum local jaw difference of 2.648996 mm; an additional 8 exact mesh states targeted the resulting peaks, including ±72° and ±108°. These match within bisection resolution (2.649000 mm) and did not intersect either ideal cubical slab at computed tangency. 62 exact independently adjusted static states total with the earlier notes, not coasting rolls or a measured hardware envelope. Stage JSON `daeab21159b30e91c07f37647c468504238b1e21ace76f05b49138e7bbf3c119`; additional clip states JSON `6024ff421e675a618b7a4230f413caca7272839b274df888ee4963d096384241`.

## High D cup side-stop bridge

Genuine OEM chain: two 32524 rails from the true outboard support, a 40490 downleg and the negative-Y 32523 stop. The four meshes and six unmoved-in-assembly 2780 pin geometries use unique instance IDs to prevent shadowing native parts. 481 samples per respective +X 24 mm assembly and reverse stage clear except intended mating. Install side stop, then the upper rails, then downleg, then pins; do not insert rails after the downleg. The unpowered extension remains a sampleable parallelogram; nominal witness to +8° corresponds to 5.57 mm approximate downleg motion. With a fixed p1 omission, two tested opposing saturated bridge paths hit the side stop at original support +5°. This is not topology-wide retention, not a validated strength solution. Mount/reverse JSON `e7944523a5011fdfd271bc26b3c7ccce438e47a8888922b449506feb31e3f37c`.

A separate relaxed two-body angle model admits a sampled bypass if the original support reverses before moving forward. At held nominal bar geometry the needed negative sweep already hits the real crossbar at −0.75°; bar displacement, remaining bodies, actual shaft rotation and continuous motion must be checked before interpreting this as a blocked or feasible complete escape. Do not conflate this model with an independently completed robot.
