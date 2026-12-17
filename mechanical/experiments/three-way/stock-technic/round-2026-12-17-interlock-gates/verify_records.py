#!/usr/bin/env python3
"""Check frozen numeric assertions; never claims a geometry re-run for these reports."""
import hashlib
import json
from pathlib import Path

PIN={"r-d-captured-interlock-record.json":"0fd39146e76e6f166ab3c25d30cd8a54e7169d115bfcad29ec645e1861a49569",
     "three-line-gates.json":"cb2a244f0446efa3b10f01158f1bff37e2167525858110bdb93a3bb701503aae"}

def check(predicate, msg):
    if not predicate:raise ValueError(msg)

def replay(p):
    data={}
    for n,h in PIN.items():
        b=(p/n).read_bytes()
        check(hashlib.sha256(b).hexdigest()==h,"changed original record: "+n)
        data[n]=json.loads(b)
    cap=data["r-d-captured-interlock-record.json"]
    mat=data["three-line-gates.json"]
    lanes=cap["native_W_tongue_low_and_return"]
    a,b,c=lanes
    check([x["tip_W_mm"] for x in lanes]==[-24.1,-24.,-23.9],"wrong tongue cases")
    check(not (a["low_insert_surface_events"] or a["D_full_rise_surface_events"]) and
        3.03330 < b["low_005_cap_contact_W_plane_area_mm2"] < 3.03331 and
        cap["cap_normal_dot_D_up"]==0 and len(b["D_full_rise_surface_events"])==4 and
        len(c["low_at_rest_strict"])==2 and
        round(c["low_insert_surface_events"][0]["first_exact_encounter"]["s_enter_mm"],5)==23.9,
        "wrong status of achieved vs unreachable vertical veto")
    phi=cap["key_insertion_roll_comparison"]
    check([x["world_R_roll_deg"] for x in phi]==[-90.,0.,90.],"different R phases")
    ev="withdrawn_then_insert_W_plus_48mm_surface_events"
    check(not phi[0][ev] and not phi[2][ev] and len(phi[1][ev])==1 and
          round(phi[1][ev][0]["first_exact_encounter"]["s_enter_mm"],5)==40.8,"false R-depth must not equal capture")
    check(mat["originalReportSHA256"]=="904f33c5f61d29a7fd545d3dadee2ef871b745ab1b959a2512f9d8ff1c41de2d", "missing original identity for portable matrix")
    keys=mat["fourArm"]
    check([x["nearestFBWholeSweepBBoxGapMm"] for x in keys["keyMotion"]]==[32.4]*4 and not keys["passiveExclusionOfWrongHandoffProved"],"wrong four-arm keys")
    check(not mat["turntable"]["bothSignsHaveBuildableHardStop"] and not mat["palm"]["independentSamePalmReturn"] and
          not mat["physicalReleaseAllowed"],"solver evidence does not supersede hardware hold")
    return dict(capturedRecord=dict(R_quarter_positions_same_false_depth=[-90.,90.],R_nominal_contact_at_mm=40.8,
          no_capture_horizontal_stop=True,transverse_tangential_end_is_not_rise_stop=True),
          threeLineRecord=dict(only_32054_geometry_has_repository_replay=True,true_steps_in_palm=mat["palm"]["recordedLayerMoves"]),
          full_external_geometry_recomputed=False,physicalReleaseAllowed=False)

if __name__=="__main__":
    print(json.dumps(replay(Path(__file__).resolve().parent),indent=2))
