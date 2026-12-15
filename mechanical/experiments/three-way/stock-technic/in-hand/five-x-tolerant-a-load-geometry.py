"""If pads simultaneously carry, compute only if an ideal weight projection lies in their hull."""
from __future__ import annotations
import argparse,importlib.util,json,math
from itertools import product
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("geo",H/"five-x-module-audit.py")
geo=importlib.util.module_from_spec(t);t.loader.exec_module(geo)
def ccw(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def hull(values):
    p=sorted(set(values))
    if len(p)<3:return p
    lower=[];upper=[]
    for x in p:
        while len(lower)>1 and ccw(*lower[-2:],x)<=0:lower.pop()
        lower.append(x)
    for x in reversed(p):
        while len(upper)>1 and ccw(*upper[-2:],x)<=0:upper.pop()
        upper.append(x)
    return lower[:-1]+upper[:-1]
def margin(vertices,xz):
    if len(vertices)<3:return None
    return min(ccw(a,b,xz)/math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(vertices,vertices[1:]+vertices[:1]))
def inspect(part,x,z):
    m=part["mesh"];h=m[:,:,1].max()
    top=m[np.all(abs(m[:,:,1]-h)<=1e-7,axis=1)]
    polygons=[]
    for tri in top:
        v=list(tri)
        for k,y in [(0,x),(2,z)]:
            v=geo.clipped(v,k,y-28,1)
            v=geo.clipped(v,k,y+28,-1)
        polygons+= [(float(p[0]),float(p[2])) for p in v]
    return polygons
def run(root):
    parts=[io.mk(p) for p in io.load("five-x-tolerant-a.cjs",root)["parts"] if p["id"].find("gravity-shoe")>=0]
    assert len(parts)==4
    rows=[]
    for x,z in product([-.5,0,.5],repeat=2):
        by_side={i:[v for p in parts if p["side"]==i for v in inspect(p,x,z)] for i in (-1,1)}
        projected_shells=[{"assumed_bearing_cups":case,"conditional_signed_support_hull_margin_mm":round(float(margin(hull([v for k in case for v in by_side[k]]),(x,z))),6)}
                          for case in [(-1,1),(-1,),(1,)]]
        assert projected_shells[0]["conditional_signed_support_hull_margin_mm"]>0
        assert all(v["conditional_signed_support_hull_margin_mm"]<0 for v in projected_shells[1:])
        rows.append({"ideal_CG_projection_xz_mm":[x,z],"projected_shells":projected_shells})
    return {"status":"HOLD","physical_support_ever_assumed":False,"y_mm":0,
            "scope":"Rigid ideal flat bottom; hypothetical mass center at cube geometric center, static gravity only; never claims toe loads exist, shoe retention, dynamic stability, friction or safe stand withdrawal.",
            "stand_release_approved":False,"cases":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base");p.add_argument("--output",type=Path,default=H/"five-x-tolerant-a-load-geometry.json");a=p.parse_args()
    x=a.output.with_suffix(".tmp");x.write_text(json.dumps(run(a.root),indent=2)+"\n");x.replace(a.output)
