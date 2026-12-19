# Round equalizer bracket candidate: HOLD

This is an exact stock-part static packaging and an independent geometry sizing check, not a verified gear train, load support, or complete robot. No original design was modified.

## Updated jaw requirement

146 pad-only angle/bias states at 5° spacing through ±180° bracket both ideal guide offsets. Largest local jaw-travel difference 2.647156 mm: an 8 mm lever demands about 9.523° in this dataset. Because the dense scan is pad-only, the high-demand angles ±70°, ±75°, ±105°, ±110° were then rerun through the exact native ideal-cube clip tests for both signed biases. All 16 additional samples reject strict mesh penetration of the turning or stationary ideal slabs, with a matching peak 2.647149 mm after refined bisection. Cumulative 54 exact clip states including the two earlier notes; not continuous and not a measured load, interference clearance, or real tolerance. Local clip JSON SHA-256 `fb7c88faddda2cf6841b5a1a2e376858e6c74d2896f8dc7e0d4ab299d9bf3d8c`.

## Two keyed roots and a round center

Use two fixed-direction OEM 3706 axles centered [140, 0, ±8] directed along U through the two off-center keyed ports of native 39793. OEM thin 6632 stationary crosspieces center their middle holes at [118, 0, 0] and [126, 0, 0]. An OEM 3673 round pin at [115, 0, 0] is the candidate pivot for the rotating 6632 centered [112, 0, 0]. The stock keyed axles remain fixed and are not the pivot bearing. This moves both shaft noses behind the moving bar.

Five sampled positions −10°, −5°, 0°, +5°, +10° at each of bilateral q=0 and q=+1.41 mm, with the retained native scene, show no unrelated strict intersection; the only raw moving hits are within the intended pin/rocker joint and must be checked with snap compliance. Each of the five stationary added pieces is mesh-clean against the other four and the retained scene at those two stationary offsets. This supports moving-bar packaging only. Axial retention of the two 3706s, 3673 seating/release, root load path, real pushrod routing, local clock catches, full mechanical sequence, and whole-arm/cube turn all remain open. Local independent bracket JSON SHA-256 `fac7026d7b573b49320803197c39014b6d006221f8e5eeb96e09127da9c4b159`.

No dependent native geometry redistributed.
