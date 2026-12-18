#!/usr/bin/env python3
"""Independent 35-stock-part vertical sample, not assembled to a real palm."""
from pathlib import Path
import hashlib
src=Path(__file__).resolve().parent.parent/"palm-g2-dual-bore-and-short-shoulder"/"audit.py"
data=src.read_bytes();assert hashlib.sha256(data).hexdigest()=="ed3a5359d0794ec6077fca92b96d3202708f9043c561a5cfb632fd56b56d00ae"
pre,sep,_=data.decode().partition("\nfor x,z in product(");assert sep
old=__file__;__file__=str(src);exec(compile(pre,str(src),"exec"));__file__=old
parts={};orientation={}
def add(key,f,c,M,H=None):
    pos=np.asarray(c,float);mat=np.asarray(M)
    parts[key]=(k(f)@A if H is None else H)@mat +pos
    orientation[key]={"id":key,"stockPart":f,"worldCenterMm":pos.tolist(),"sourceLocalToWorldMatrix":mat.tolist()}
newtop=center["center-crossmember"]+[4,4,4]
parts["upper-ring"]=newtop
orientation["upper-ring"]={"id":"upper-ring","stockPart":"64179","originalSceneSource":"center-crossmember","relativePositionChangeMm":[4,4,4]}
for s0 in (-1,1):
    z=4*s0
    add(f"cap-support/{s0}","32523",[-4*s0,-40,z],T)
    add(f"rightleft-lower/{s0}","32524",[4,-96,z],T)
    add(f"rightleft-upper/{s0}","40490" if s0==1 else "32524",[-4 if s0==1 else 4,-88,z],T)
    add(f"upright/{s0}","32316",[20*s0,-64,-z],np.array([Z,X,Y]))
    add(f"upper-elbow/{s0}","15100",[12*s0,-48,-z],np.array([Y,s0*X,np.cross(Y,s0*X)]))
    add(f"top-joint/{s0}","2780",[16*s0,-48,-z],np.array([s0*X,Y,s0*Z]))
    xx=12 if s0==1 else -28
    add(f"lower-elbow/{s0}","15100",[xx,-80,-z],np.array([-Y,X,Z]))
    add(f"bottom-joint/{s0}","2780",[xx+4,-80,-z],E)
    for x in (-4,4):
        add(f"axis/{x}/{s0}","55013",[x,-60,z],np.array([-Y,X,Z]),Q)
        add(f"cap/{x}/{s0}","3713",[x,-32,z],np.array([X,-Z,Y]))
for x in (-12,20):
    add(f"base/{x}","32524",[x,-104,4],E)
    for z in (-4,4):add(f"long-joint/{x}/{z}","6558",[x,-96,z],J)
    for z in (-20,28):add(f"foot-joint/{x}/{z}","2780",[x,-108,z],J)
assert len(parts)==35
# G2 seats only; not the independent 28-piece outer support of other variants.
def first(t,s,others,controls):
    for v in controls:
        off=t+v*s
        r={j:w for j,H in others.items() if (w:=cross(off,H)) is not None}
        if r:return [float(v),r]
    return None
screen={}
for i,t in parts.items():
    a,b=bb(t)
    for j,h in B.items():
        c,d=bb(h)
        if np.maximum(a-24*Y-d,c-b).max()>=-1e-8:continue
        if hit:=first(t,-Y,{j:h},np.arange(0.,24.00001,.125)):screen[f"{i} / {j}"]=hit
clips={}
for sign in (-1,1):
    q0=4*sign
    for x0 in (-4,4):
        A2=parts[f"axis/{x0}/{sign}"]
        U2=parts[f"rightleft-upper/{sign}"]
        D2=parts[f"rightleft-lower/{sign}"]
        clips[f"{x0}/{q0}"]={
          "shortAxisNativeLimits":bb(A2)[0].tolist()+bb(A2)[1].tolist(),
          "onlyIsolatedSolidUpperStop":cross(A2+.025*Y,U2),
          "onlyIsolatedSolidLowerStop":cross(A2-.825*Y,D2),
          "separateCrownCompanionFace":cross(parts[f"cap/{x0}/{sign}"]-.025*Y,parts[f"cap-support/{sign}"])
        }
print(json.dumps({"authority":"independent virtual candidate",
 "placedStock":orientation,"sampledOnlyToG2FootParts0Through24":screen,"cadContacts":clips,
 "oldDynamicCenterIncluded":False,"independentOuter28PartsIncluded":False,
 "upperCrownRetention":False,"actualLiftConnected":False,"physical":False},indent=2))
