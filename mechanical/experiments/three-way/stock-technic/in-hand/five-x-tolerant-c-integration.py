"""Try the genuine preloaded shoe layout in the positive V5 cup; no changes to source fixture."""
from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("geo",H/"five-x-module-audit.py")
geo=importlib.util.module_from_spec(t);t.loader.exec_module(geo)
q=importlib.util.spec_from_file_location("toe",H/"five-x-tolerant-b-audit.py")
toe=importlib.util.module_from_spec(q);q.loader.exec_module(toe)
def mk(p):
    p=io.mk(p);p["part"]=p["part"].removesuffix(".dat")+".dat";p["bbox"]=geo.native.bb(p["mesh"]);return p
def moved(p,vec):
    return {**p,"bbox":p["bbox"]+vec,"mesh":p["mesh"]+vec}
def run(root):
    a=[mk(p) for p in io.load("five-x-tolerant-a.cjs",root)["parts"]]
    c=[mk(p) for p in io.load("five-x-tolerant-c.cjs",root)["parts"]]
    # Two positions of the real bench assembly; V5 sources on disk are not altered.
    remove={"x-p-v5-longer-5l-gravity-shoe-1","x-p-shelf-shoe-pin1"}
    rig=[p for p in a if p["id"] not in remove]
    allrows=[]
    for dz in [-4,0,4]:
        # Deleting a local coupon fixture is an unconnected fit probe, not an assembled solution.
        for on in [True,False]:
            subset=[p for p in c if on or not any(n in p["id"] for n in ("base","tie-retainer","sole","tie-stopper","tie-spacer"))]
            probes=[moved(p,np.array([0,0,dz])) for p in subset]
            arr=[v for p in probes for r in rig if (v:=geo.collides(p,r))]
            allrows.append({"coupon_z_offset_mm":dz,"coupon_base_retained":on,"same_cup_hits":arr,
                 "hard_marker_count":sum(p["a_interface"]==p["b_interface"]=="body" for p in arr),
                 "known_integration_connection_to_cup_frame":False})
    return {"status":"HOLD_INTEGRATION_PROBE_ONLY","never_lower_stand":True,"native_stock_coupon_count":len(c),
        "initial_geometry":"Unpowered actual C rigid shells in their native 40 mm neutral fitted position, no false coil deformation.",
        "output_unchanged":True,"results":allrows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-c-integration.json");a=p.parse_args()
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps(run(a.root),indent=2)+"\n");t.replace(a.output)
