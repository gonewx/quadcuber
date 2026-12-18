# Independent hard catches below the front/rear load plane

**HOLD.** This changes exactly two prototype backup beams, not the working foot, tray, arm spacing, original R5 or floor datum. It prevents the already-proved **coplanar old-catch force bypass** in the tested working poses and retains a real lower compression catch. It does not prove physical force, an installed service retract, or safe uncontrolled descent.

## Actual original Technic parts and stack

At both independently built parked setups (h0/d20 or h13.25/d32), leave the grounded crossbeams at the same V planes. Replace the two upper 8 mm 32524 backup rails by legal **11478** axle-ended thin beams of the exact 4 mm thickness. These use the same two true W±16 end stations per rail. Replace four local 2780s with real **43093** pin/axle parts (round downwards, keyed up), and cap with four **32123a** outside the tray footprint. The round segment seats in the original support crossbeam. There is no round-hole-only thin beam, new 39790, drilled piece or offset shim.

- The original tray-foot lowers are V64/76. The new catch tops are V68/80, so both have **4.00 mm nominal working gap**. At the tested interface each catch provides the same **46.88823 mm²** nominal load footprint to its real tray foot, transferring directly down to the unchanged crossbeam patches (10.87213 mm² at each end), then R5. The cap rims start at |W|12.4 while the foot reaches |W|11.6, so they have **0.80 mm** nominal horizontal separation and do not silently become new co-height supports.
- The 81 sampled combinations per setup of *relative* U/V/W in {−0.4,0,+0.4} mm and pitch about U in {−0.4,0,+0.4}° record no strict new catch or protruding-part contact in the working zone. The minimum V-only bound from a tray foot to the catch plane is 3.51921 mm in those samples. This is an injected relative box, not an inventory tolerance, material-load test, or all-space guarantee. It does not establish that either actual active bearing is in contact at an arbitrary member of that box.
- Pin and plate order separates two actual mating shapes. Feed the round part into the open lower crossbeam **before** lowering the keyed thin beam over the clear exposed cross shafts. Add outside collars last. An attempted insertion of the round part through a preinstalled thin cross hole supplies its own strict negative witness 3.5 mm before seating. Local insertion only is checked; true collar retainer strength, tool access and worn-part fit are unknown.

## A real catch, but no built working release

In a diagnostic absence of the working rear shoes and both new **front pads plus their two protruding V pins**, the actual tray was screened straight down against the complete unchanged wings, original frame and remaining fixtures. Nominal contact at +4.00 is visible; **+4.05 mm** is the first strict 0.05 mm sample, on both separate backup rails. In the more relevant partial failure case (just the front pads are gone, the pins remain) the genuine front **2780**s cut into the tray crossbeam already at **+0.85 mm**. The second diagnostic is therefore not an available cycle motion or a safe result of breaking a pad; do not remove the pins or drop a tray to reproduce it.

The current front pads aren't a withdrawing mechanism. Rotating the actual 18654 around its V axis maintains 7.84284 mm² or more overlap at the five tested positions. For a diagnostic removal of an axially detached pad, the fitted tray/bridge still obstruct the straight up/down directions. A real moving module must remove its own proud V hardware from the sweep while independent support remains; retain the new passive catch. Checks of a raised tray with explicitly parked and open hardware are staged geometry only; no support reversal or force limit is inferred.

## What's different from the coplanar case

The original 'touching but carrying no force' explanation from the rigid backup still exists for other contacts, but the **old backup cannot provide a parallel compressive reaction across a verified positive gap**. If *only* the intended active fore/rear normal patches are carrying a centered tray and all other support paths/singular moments really are absent, then the signed W supports require an aggregate positive front reaction. Even then, true cropped patch centroids admit a nonnegative solution with **one front at zero**, the other front about 0.441525 and rear pair about 0.500003/0.058473 of a normalized center weight. This is a counterexample with unknown actual stiffness, not a suggested load split. Both front reactions still need separate series/load proof, and actual alternate custody remains necessary. A single rear spring flag, fixed bed height or closed keeper is insufficient.

## Verification inputs

Python 3 + NumPy; uses the immediately preceding sealed `qc-four-arm-11478-front-load-bypass` and through it the same native c5835d5/dd9887f source chain. The new 43093 and required primitives are existing c5835d5 Git native blobs; paths and checksums are included in the report. No unknown CAD download or remote write. Optional `--root`, `--base`, `--stock` when pointing to identical frozen sources.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
