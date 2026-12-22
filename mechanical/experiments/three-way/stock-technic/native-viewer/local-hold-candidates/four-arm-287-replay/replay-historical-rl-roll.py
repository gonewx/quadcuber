"""Offline historical R/L and tray audit. Run only with the exact c5835d input tree and the historical strict geometry module."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
import numpy as np

def digest_blob(p):
    data=p.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--historical",type=Path,required=True)
    p.add_argument("--strict-module",type=Path,required=True)
    a=p.parse_args()
    mech=a.historical.resolve()/"mechanical"
    build=mech/"experiments/three-way/four-arm/build.py"
    for f,expected in [(build,"3830bf3074ca83852f7b887df1d5a4e57342d5f0"),
                       (mech/"candidate.py","8d8afb59e15e700b29d38a89e32537cba37298ad"),
                       (mech/"inputs/baseline_model.py","aae1f20d27b32b565268c822996623e05d6a838f"),
                       (mech/"inputs/assembly-integrated-R1.json","a938ed2b40f1baabbe95a090f34df71fbeb98ead")]:
        if digest_blob(f)!=expected: raise ValueError(f)
    sys.path.insert(0,str(mech))
    import candidate as C
    strict=runpy.run_path(str(a.strict_module))["strict"]
    N=runpy.run_path(str(build))
    D=np.diag([1.,-1.,-1.]);off=np.array([0.,140.,0.])
    def make(name,p,T=D,dy=0):
        t=C.world(p)@T.T+off+[0,dy,0]
        return name,t,t.min((0,1)),t.max((0,1))
    def arm(side,index,angle):
        return [(p.head,make(f"{side}:{i}:{p.name}",p,D@C.m.ARM_ROT[side]))
                for i,p in enumerate(C.module(C.m.OPEN_S*index/12,angle))]
    def scan(A,B):
        hits=[]
        for k,a,lo,hi in A:
            for j,b,l,h in B:
                if np.any(np.minimum(hi,h)-np.maximum(lo,l)<=1e-7):continue
                q=strict(a,b)
                if q: hits.append([k,j,q["world_mm"]])
        return hits
    fb=[p for armid in "FB" for _,p in arm(armid,0,0)]
    core=[p for p in C.core_parts() if N["ROLE"][p.note]!="lever"]
    fixed=[make(p.note,p)for p in core if N["ROLE"][p.note]!="moving"]
    fixed.extend(make("frame:"+str(i),p) for i,p in enumerate(N["frame_parts"]()+N["pivot_parts"]()+N["index_parts"]()))
    tray=[p for p in core if N["ROLE"][p.note]=="moving"]
    result={"status":"HOLD","scope":"No full continuous sweep, live lever or material load; nominal historical tyres; external geometry.py is a prerequisite", "roll":[],"drop":[]}
    for angle in range(50,91,5):
        r,l=[arm(side,12,angle)for side in "RL"]
        rh,lh=[[p for h,p in x if h]for x in (r,l)]
        s=[p for h,p in r+l if not h]
        result["roll"].append({"angle":angle,"fixed":scan(rh+lh,fixed+s),"betweenRL":scan(rh,lh)})
    all_arms=fb+[p for side in "RL" for _,p in arm(side,0,90)]
    for drop in np.linspace(0,40.8,13):
        result["drop"].append({"yMovement":float(drop),"trayVsArms":scan([make(p.note,p,dy=-drop)for p in tray],all_arms)})
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
