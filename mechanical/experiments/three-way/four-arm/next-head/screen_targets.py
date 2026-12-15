"""Reproducible screening numbers, not the part CAD or a release gate."""
import json
import math

def half_extent(halfwidth, lever, roll_max):
    a = math.radians(abs(roll_max))
    b = min(a, math.atan2(lever, halfwidth))
    return halfwidth * math.cos(b) + lever * math.sin(b)

def run():
    # ±1 mm and ±2 degrees and 0.5 mm are deliberately chosen design loads,
    # not certified Technic tolerances. The candidate geometry team must verify
    # the max coordinate; this model only makes the dependency visible.
    d, roll, L, reserve = 1.0, 2.0, 39.5979797464, 0.5
    def case(w): return 56/6 - d - half_extent(w/2, L, roll)
    return {"scope":"illustrative upper bound using assumed longitudinal lever; not actual CAD",
            "positive_means":"axial screen only; other collision/force constraints still apply",
            "shift_abs_mm":d,"roll_abs_deg":roll,"lever_mm":L,"design_minimum_mm":reserve,
            "hard_7mm_residual_mm":case(7.),"hard_16mm_residual_mm":case(16.),
            "pad_5mm_residual_mm":case(5.),"status":"HOLD_PHYSICAL"}
if __name__ == "__main__":
    r=run();assert r["hard_7mm_residual_mm"]>r["design_minimum_mm"]>0>r["hard_16mm_residual_mm"]
    print(json.dumps(r,ensure_ascii=False,indent=2))
