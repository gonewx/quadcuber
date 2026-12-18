#!/usr/bin/env python3
"""Three-stock-part drive seat interface only. No actuator attached or tested."""
from pathlib import Path
import hashlib
base=Path(__file__).resolve().parent.parent/"palm-g2-short-axle-box"/"box.py"
buf=base.read_bytes();assert hashlib.sha256(buf).hexdigest()=="6a088822eb323ca27c17c026bafc6ff27f5b1a0906e584df19f6185f323030c3"
prep,mark,_=buf.decode().partition("\n# G2 seats only;")
assert mark
old=__file__;__file__=str(base);exec(compile(prep,str(base),"exec"));__file__=old
attach={}
attach["drive-interface-beam"]=k("32524")@A@T+[4,-120,12]
for xx in (-12,20):attach[f"attach-pin/{xx}"]=k("2780")@A@J+[xx,-116,12]
surface=cross(attach["drive-interface-beam"]+.025*Y,parts["upper-ring"])
cl={}
for name,v in attach.items():
    h={}
    for j,g in B.items():
        a,b=bb(v);c,d=bb(g)
        if np.maximum(a-24*Y-d,c-b).max()>=-1e-8:continue
        for offset in np.arange(0,24.00001,.125):
            x=cross(v-offset*Y,g)
            if x:h[j]=[float(offset),x];break
    cl[name]=h
print(json.dumps(dict(actualActuatorConnected=False,cageHasPhysicalTorqueTest=False,
 positiveYInterfaceProbe=surface,threeNativeAdded=[["32524",4,-120,12],["2780",-12,-116,12],["2780",20,-116,12]],
 drivesOldOriginalPalm=False,checkedOnlyAddedTripletVersusOriginalG2FootAssembly=cl),indent=2))
