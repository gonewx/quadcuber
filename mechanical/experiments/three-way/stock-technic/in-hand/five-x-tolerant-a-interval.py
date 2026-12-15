"""Continuous cuboid-envelope exclusion for the rigid ideal cube, conditional on pure inward X."""
from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("geo",H/"five-x-module-audit.py")
geo=importlib.util.module_from_spec(t);t.loader.exec_module(geo)
def interior(mesh,lo,hi):
    l=np.asarray(lo)+1e-6;h=np.asarray(hi)-1e-6
    tests=mesh[np.all((mesh.max(1)>=l)&(mesh.min(1)<=h),axis=1)]
    for tri in tests:
        face=list(tri)
        for i in range(3):
            face=geo.clipped(face,i,l[i],1);face=geo.clipped(face,i,h[i],-1)
        if len(face)>=3:
            p=np.mean(face,axis=0)
            if np.all(p>l)&np.all(p<h):return p.round(7).tolist()
    return None
def run(root):
    r=io.load("five-x-tolerant-a.cjs",root);parts=[io.mk(x) for x in r["parts"]]
    # For a positive-side part whose mesh stays at X>0, outbound by d>=0 cannot
    # introduce a point into the union box if its closed pose misses the box:
    # Y/Z are invariant, X is only larger, and all X>0>=box.min.X. Mirror for L.
    minoverside=min((float(np.min(p["side"]*p["mesh"][:,:,0])),p["id"]) for p in parts if p["group"]=="sliding")
    assert minoverside[0]>0
    result=[]
    for a,b in [(0,0),(0,.25),(-.25,.25)]:
        lo=(-28.5,-28+a,-28.5);hi=(28.5,28+b,28.5)
        hits=[]
        for p in parts:
            w=interior(p["mesh"],lo,hi)
            if w is not None:hits.append({"id":p["id"],"point_mm":w})
        result.append({"ideal_cube_center_y_interval":[a,b],"lo":lo,"hi":hi,"closed_strict_surface_witnesses":hits,
                      "mesh_surface_no_intersection_through_pure_X_if_closed_clear":not hits})
    assert not result[0]["closed_strict_surface_witnesses"]
    assert not result[1]["closed_strict_surface_witnesses"]
    assert any(p["id"].startswith("center-cap-") for p in result[2]["closed_strict_surface_witnesses"])
    return {"status":"HOLD","fixed_center_stand_mm":0,"commits":0,
            "minimum_signed_distance_whole_sliding_mesh_to_midplane_mm":minoverside,
            "meaning":"Union of all possible perfect cube rectangular positions while moving only X, not a continuous clearance proof for one machine part vs another. No power, no stand release, no support measurement. Strict surface clipping excludes contact tangency.",
            "grip_or_support_force_unknown":True,"boxes":result}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-a-interval.json");a=p.parse_args()
    tmp=a.output.with_suffix(".tmp");tmp.write_text(json.dumps(run(a.root),indent=2)+"\n");tmp.replace(a.output)
