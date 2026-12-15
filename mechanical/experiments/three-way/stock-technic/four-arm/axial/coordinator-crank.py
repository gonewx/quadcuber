"""Planar slider/crank sizing for a possible stock-Technic axial carriage."""
import argparse
import json
import math


def pose(radius, rod, offset, angle):
    """Slider is at y=0; fixed crank center at y=offset; angle measured from +x."""
    theta = math.radians(angle)
    px = radius * math.cos(theta)
    py = offset + radius * math.sin(theta)
    leg = math.sqrt(rod * rod - py * py)
    speed = -radius * math.sin(theta) - py * radius * math.cos(theta) / leg
    return dict(angle_deg=angle, crank_pin_mm=[px, py], slider_x_mm=px+leg,
                slope_mm_per_rad=speed, abs_transverse_to_axial_link_force_ratio=abs(py)/leg,
                rod_angle_deg=math.degrees(math.atan2(-py,leg)))


def case(radius, rod, offset, start, stop):
    pose_list=[pose(radius,rod,offset,start+(stop-start)*i/2048) for i in range(2049)]
    slope=[p["slope_mm_per_rad"] for p in pose_list]
    return {
        "radius_mm":radius, "rod_centers_mm":rod, "pivot_offset_to_track_mm":offset,
        "angle_interval_deg":[start,stop], "first":pose_list[0], "last":pose_list[-1],
        "stroke_mm":abs(pose_list[0]["slider_x_mm"]-pose_list[-1]["slider_x_mm"]),
        "minimum_sampled_abs_slope_mm_per_rad":min(map(abs,slope)),
        "direction_consistent_at_all_samples":max(slope)<0 or min(slope)>0,
        "maximum_sampled_link_side_force_ratio":max(p["abs_transverse_to_axial_link_force_ratio"] for p in pose_list),
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target-travel-mm",type=float,default=20.)
    a=p.parse_args()
    if not math.isfinite(a.target_travel_mm) or a.target_travel_mm<=0:
        p.error("positive finite travel")
    rows=[case(16.,L,H,s,e) for L in [48.,64.] for H in [0.,-8.]
          for s,e in [(45.,135.),(30.,150.)]]
    assert all(math.isclose(x["stroke_mm"],2*x["radius_mm"]*math.cos(math.radians(x["angle_interval_deg"][0])),abs_tol=1e-9) if x["angle_interval_deg"][1]==180-x["angle_interval_deg"][0] else True for x in rows)
    print(json.dumps({"status":"PLANAR_DIMENSION_SCREEN_ONLY",
      "scope":"3L crank by its outside hole centers, 7L or 9L link by outside hole centers. Straight slider, no backlash or collision, frictionless pins. Force ratio is purely geometric. No actual servo torque, usable angle, compliance, retained grip or hardware acceptance.",
      "target_travel_mm":a.target_travel_mm,
      "cases":[dict(row, nominal_travel_exceeds_target=row["stroke_mm"]>=a.target_travel_mm) for row in rows]},indent=2))


if __name__=="__main__":
    main()
