"""Discrete empty-coupon sweep only. Fixed central stand is never commanded to lower."""
from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("m",H/"five-ev3-medium-audit.py")
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def read(name,root):return [m.mk(p) for p in m.load(name,root)["parts"]]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-cup-link-empty-audit.json");a=p.parse_args()
    new=[p for p in read("five-x-cup-link.cjs",a.root) if p["side"]==1]
    base=read("five-x-module-v2.cjs",a.root)
    # Only stationary parts outside the isolated ring coupon. Explicitly not
    # the rest of the palm/phantom cube, so this is never a loaded authorization.
    fixed=[p for p in base if p["id"].startswith("x-p-") and any(k in p["id"] for k in
        ("-turntable-base","-real-ring-bearer","-real-ring-native-pin","-moving-drop-","-moving-eye"))]
    fixed.extend(p for p in read("five-x-direct-v3.cjs",a.root) if not any(k in p["id"] for k in
        ("axial-shaft-retainer","stock-key-l-link","receiver-crossmember-pin","positive-1to1-drive-axle","actual-ev3-medium-moving-hub")))
    cases=[]
    for angle in np.arange(-90,90.0001,2.5):
        todo=[{**p,"mesh":m.xrot(p["mesh"],angle,np.zeros(3))} for p in new]
        hits=[w for p in todo for f in fixed if (w:=m.witness(p,f))]
        cases.append({"angle_deg":float(angle),"witnesses":hits})
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps({"scope":"Isolated empty cup link vs stationary right-cassette parts only. No cube, no user commands, no full arm–arm or center sweep clearance.",
        "physical_gate":"HOLD","samples":cases},indent=2)+"\n");t.replace(a.output)
