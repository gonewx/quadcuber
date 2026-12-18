# Three-way contact overlap: independent force readout or real fallback capture

A loaded cube can lie in a configuration with four old supports and two nominally coplanar replacement groups, yet both replacement groups have zero reaction. The modeled support polygon after the old supports are gone does not prove they can be removed safely. Independent position marks, a closed latch, and summing the overall weight cannot prove sharing.

With **validated elastic elements** (not present in this revision), a local readout on each side can be bounded. If local compression is c, its error is e, and calibrated stiffness is between k_low and k_high, a conservative force interval is:

    [ k_low * max(0,c-e), k_high * max(0,c+e) ]

Require both lower bounds to exceed their specified minimum, old residual lower force to remain positive while that condition is first established, and measured tail travel, alignment and stiffness uncertainty not to exhaust the transition. For a common observed downward displacement u, each actual face could be late by g_high. The earliest accepted u is at least max(g_high + F_required/k_low). The upper threshold is the earliest of unused compliant stroke, old retention after stopping travel, or the combined upper force bound consuming the old required reserve.

Synthetic unit check only (not a G2 tolerance): with unit cube weight, left gap [.035,.045], right [.095,.105] mm, stiffness bounds [4,4.4] and [6,6.4] per mm, and each new side required to exceed 0.15 weight, the late-side lower threshold is 0.130 mm. At 0.140 mm the sides bound respectively 0.380–0.462 and 0.210–0.288 and the old support has at least 0.250 left. At 0.110 mm the right does not meet its bound. With an independent old reserve of 0.01, the combined-force upper threshold is about 0.16222 mm, assuming no other limit reaches first. These arbitrary gaps and stiffnesses are **not measured or purchase specifications**.

Without certified stiffness, two-side positive reaction can only be inferred in a well-defined static case with individually verified old-support clearances, correctly bounded weight and center, no third contact route, and a demonstrably fixed D plate. That inference cannot be used to justify first letting go. Any interval of indeterminate custody must have its own independent physical capture. Actual side force, torque, slip, phase faults and active power require separate evidence.
