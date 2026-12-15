"""Size a hypothetical catcher opening; NOT a fixture or a proof of capture."""
import argparse
import json
import math


def size(edge=56.0, lateral_drift=5.0, edge_reserve=3.0, drop=40.8):
    if not all(math.isfinite(v) and v > 0 for v in (edge, drop)):
        raise ValueError("edge and drop must be positive")
    if not all(math.isfinite(v) and v >= 0 for v in (lateral_drift, edge_reserve)):
        raise ValueError("drift and edge reserve must be nonnegative")
    # Two commanded axes are horizontal with a square cross section. Any
    # orientation following an unplanned slip requires the full body diagonal.
    def opening(k):
        return edge * k + 2 * (lateral_drift + edge_reserve)
    return {"known_horizontal_axis":opening(math.sqrt(2)),
            "uncontrolled_tumble":opening(math.sqrt(3)),
            "potential_freefall_speed_m_s_initial_rest":math.sqrt(2*9.80665*drop/1000),
            "inputs":{"cube_edge_mm":edge,"lateral_drift_mm":lateral_drift,
                      "edge_reserve_each_mm":edge_reserve,"vertical_fall_mm":drop},
            "qualifiers":["Initial velocity, slide friction, bounced objects, support load, chute geometry and catch placement must be assessed separately.",
                          "No evidence of installed hardware or retention."],"status":"HOLD_UNVERIFIED_CATCH"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--edge",type=float,default=56)
    p.add_argument("--lateral-drift",type=float,default=5)
    p.add_argument("--edge-reserve",type=float,default=3)
    p.add_argument("--drop",type=float,default=40.8)
    a=p.parse_args()
    print(json.dumps(size(a.edge,a.lateral_drift,a.edge_reserve,a.drop),indent=2))
