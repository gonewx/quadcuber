#!/usr/bin/env python3
"""Two separate stock palm-axis fit screens, no combined or released support."""
from pathlib import Path
import hashlib
base=Path(__file__).resolve().parent.parent/"palm-g2-candidate-moving-cage"/"cage.py"
raw_bytes=base.read_bytes();assert hashlib.sha256(raw_bytes).hexdigest()=="696b2d99d6b3742787a0c081027ad4f0506bd13219be7aa1e509b03e0fc48bfb"
pref,cut,_=raw_bytes.decode().partition("\ndef away_clip(");assert cut
saved=__file__;__file__=str(base)
exec(compile(pref,str(base),"exec"))
__file__=saved

def poses(positions,v,obs):
    for d in positions:
        c={k:hit for k,h in obs.items() if (hit:=cross(v+d*Y,h)) is not None}
        if c:return (float(d),c)
    return None
B3=k("32523")@A@T
rows={s:B3+[4*s,-104,4*s] for s in (-1,1)}
capsandret={k:g for k,g in q.items() if k.startswith(("center-cap-","center-retainer-"))}
P=k("2780")@A@J
rr={}
for s,h in rows.items():
    rr[s]={
       "from_above":poses(np.arange(80.125,-.001,-.125),h,capsandret),
       "from_below":poses(-np.arange(24.125,-.001,-.125),h,capsandret),
       "nominal_joining_pin_vs_relocated_ring":cross(P+[12*s,-108,4*s],U),
    }
assert all(d["from_above"] and d["from_below"] for d in rr.values())
file=repo/"mechanical/experiments/three-way/stock-technic/four-arm/axial/narrow-root/four-stators-horizontal-both.mpd"
A0=file.read_bytes();assert hashlib.sha256(A0).hexdigest()=="6e1ecf56589b9263e2a631f41d43210eb1933497dd690cfb06f437af9e49ce2f"
native_short=A0.decode().replace(chr(92),'/')
blockshort={k.lower():s for k,s in (p.split(chr(10),1) for p in native_short.split('0 FILE ')[1:])}
blocks,oldblocks=blockshort,blocks;raw.cache_clear()
Q=k("55013")@A
blocks=oldblocks;raw.cache_clear()
AX=Q@np.array([-Y,X,Z]);out={}
upper=k("43857")@A@T;lower=k("32316")@A@T
for x,z in product((-4,4),repeat=2):
    a=AX+[x,-60.,z];b=upper+[0,-88,z];c=lower+[0,-96,z]
    v=f"{x}/{z}"
    out[v]={"shaft_bounds":[a.min((0,1)).tolist(),a.max((0,1)).tolist()],
          "upper_nominal":cross(a,b),"upward_0p025":cross(a+.025*Y,b),
          "lower_nominal":cross(a,c),"downward_0p025":cross(a-.025*Y,c),
          "snap_axis_end_to_y_minus28_shaft_against_upper":cross(a+.20*Y,b)}
print(json.dumps({"original_32523_no_mount":rr,"independent_replacement_55013_intersections":out,
"sameWholePalm":False,"dynamicAssembly":False,"physicalTest":False},indent=2))
