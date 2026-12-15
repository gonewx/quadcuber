from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("src",HERE/"five-ev3-medium-audit.py")
src=importlib.util.module_from_spec(sp);sp.loader.exec_module(src)
n=importlib.util.spec_from_file_location("n",HERE/"five-x-module-audit.py")
mesh=importlib.util.module_from_spec(n);n.loader.exec_module(mesh)
def prepare(p):
    p=src.mk(p);p["part"]=p["part"].removesuffix(".dat")+".dat";p["side"]=p.get("side",1)
    p["bbox"]=mesh.native.bb(p["mesh"]);return p
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=HERE/"five-x-cup-link-audit.json");a=p.parse_args()
    v2=src.load("five-x-module-v2.cjs",a.root);drv=src.load("five-x-direct-v3.cjs",a.root)
    data=src.load("five-x-cup-link.cjs",a.root)
    orig=[prepare(p) for p in v2["parts"]+drv["parts"]]
    new=[prepare(p) for p in data["parts"]]
    rows=[]
    for i,p1 in enumerate(new):
        for p2 in orig+new[i+1:]:
            if p1["side"]*p2["side"]<0:continue
            if w:=mesh.collides(p1,p2):
                rows.append(w)
    abs_boxes=[p["bbox"] for p in new]
    corners=[(x,y,z) for box in abs_boxes for x in box[:,0] for y in box[:,1] for z in box[:,2]]
    sweep_radius=max(np.linalg.norm([y,z]) for x,y,z in corners)
    moving_static=[]
    for x in (0,4,8,12,16,20,24,28,32,36,40):
        pairs=[w for p1 in new for p2 in orig if p2.get("group")=="fixed" if (w:=mesh.collides(p1,p2,x,0))]
        moving_static.append({"withdrawal_mm":x,"witnesses":pairs})
    result={"stage":"HOLD","no_stand_down":True,"added_stock":len(new),"added_axial_swept_radius_outer_bound_mm":float(sweep_radius),
            "local":rows,"new_parts_vs_palm_fixed":moving_static,
            "scope":"All new bridges checked against original stock parts, complete loaded action and each exact load joint remain bench evidence. No physical pass."}
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps(result,indent=2)+"\n");t.replace(a.output)
