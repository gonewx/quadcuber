#!/usr/bin/env python3
"""One-axis plate restraint on the candidate moving cage; no combined Z or Y lock."""
from pathlib import Path
import hashlib
cage=Path(__file__).resolve().parent.parent/"palm-g2-candidate-moving-cage"/"cage.py"
data=cage.read_bytes();assert hashlib.sha256(data).hexdigest()=="696b2d99d6b3742787a0c081027ad4f0506bd13219be7aa1e509b03e0fc48bfb"
pre,s,_=data.decode().partition("\ndef away_clip(");assert s
old=__file__;__file__=str(cage)
exec(compile(pre,str(cage),"exec"))
__file__=old
J={}
nodes={}
def place(id,part,pos,M):
    nodes[id]={"part":part,"centers":list(pos),"geometryTransform":M.tolist()}
    J[id]=k(part)@A@M + pos
for sign in (-1,1):
    S=sign*X
    place(f"wall/{sign}","11478",[10*sign,-120,0],np.array([-Y,X,Z]))
    for t in (-1,1):
        place(f"elbow/{sign}/{t}","15100",[16*sign,-120,8*t],np.array([Y,S,np.cross(Y,S)]))
        place(f"join/{sign}/{t}","32002",[12*sign,-120,8*t],np.array([-S,Y,np.cross(-S,Y)]))
M={k:v for k,v in center.items() if k!="center-crossmember"}
assert len(J)==10
pos={}
for e,name,lim in [(X,"X",1.),(Z,"Z",2.25)]:
    for direction in (-1,1):
        scan={}
        for travel in np.arange(0,lim+.00001,.125):
            for k,v in M.items():
                for i,h in J.items():
                    if (w:=cross(v+travel*direction*e,h)) is not None and (id:=f"{k} vs {i}") not in scan:
                        scan[id]=[float(travel),w]
        pos[f"{name}/{direction}"]=scan
print(json.dumps({"scope":"Radial X native geometry only; originally movable rings and unverified retention remain independent.",
 "nativeAdditions":nodes,"strictSamplesByIndependentAxis":pos,"positiveYRetained":False,
 "independentZRetained":False,"physical":False},indent=2))
