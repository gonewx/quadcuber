"""Stock horizontal-clearance trial with native signed offsets and unchanged fixed stand."""
from __future__ import annotations
import argparse, importlib.util,json
from itertools import product
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("native",H/"five-x-module-audit.py")
geo=importlib.util.module_from_spec(t);t.loader.exec_module(geo)

def run(root):
    data=io.load("five-x-tolerant-a.cjs",root)
    changed={r["id"] for r in data["changed"]}
    parts=data.pop("parts")
    for p in parts:
        p["part"]=p["part"].removesuffix(".dat")+".dat";p["mesh"]=np.array(p.pop("positions")).reshape(-1,3,3)
        p["bbox"]=geo.native.bb(p["mesh"])
    pair=[]
    for i,p in enumerate(parts):
        for q in parts[i+1:]:
            if p["id"] not in changed and q["id"] not in changed:continue
            if hit:=geo.collides(p,q):pair.append(hit)
    offsets=list(product([-.5,0,.5],[-.25,0,.25],[-.5,0,.5]))
    checks=[]
    for o in offsets:
        xyz=np.array(o)
        box=np.stack((xyz-28,xyz+28))
        signed=[{"p":p["id"],"xyz":w} for p in parts if geo.native.pairgap(p["bbox"],box)<=1e-7
             if (w:=geo.cube_intrusion(p["mesh"],xyz,56)) is not None]
        shoes=[geo.signed_seat(p,xyz,56) for p in parts if 'gravity-shoe' in p["id"] or p["id"].startswith("center-cap-")]
        checks.append({"offset_mm":o,"strict":signed,"signed_shoes":shoes})
    return {**data,"stand_fixed":True,"assembly":"HOLD_PROBE","changed_pairs":pair,"signed_cube":checks}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-a-audit.json");a=p.parse_args()
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps(run(a.root),indent=2)+"\n");t.replace(a.output)
