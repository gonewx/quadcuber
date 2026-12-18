#!/usr/bin/env python3
"""Same lower 61 stock dual-point spring anchor; compare a still unsupported output."""
from pathlib import Path
import hashlib
u=Path(__file__).resolve().parent.parent/"independent-61-U-stock-shock-study"/"shock.py"
data=u.read_bytes();assert hashlib.sha256(data).hexdigest()=="ac4492b97d239760812fcbba97c65ea93f29132de8a6a347dcda7457f4bbaa4d"
prep,sep,_=data.decode().partition("\nspring={}\n");assert sep
old=__file__;__file__=str(u)
exec(compile(prep,str(u),"exec"))
__file__=old
from itertools import product
mr=np.array([[0,1,0],[0,0,-1],[-1,0,0]])
sr=np.array([[0,0,1],[-1,0,0],[0,-1,0]])
cr=np.array([[1,0,0],[0,0,-1],[0,1,0]])
br=np.array([[0,0,-1],[0,1,0],[1,0,0]])
def pin(m):return Rotation.from_matrix(m).as_quat()
M={}
def s(k,p,c,q):M[k]=node(k,p,c,q)
for x in (64,80):s(f"back-ear/{x}",15100,[x,0,48],pin(mr))
s("common-rod",3705,[72,0,48],[0,0,0,1])
anchor={k:mesh(h) for k,h in M.items()}
def spring_stock(p,pt):return shockraw(str(p)+".dat")*.4@axisflip@sr.T+pt
brakes={}
for ell in (39.5,40.,40.5,44.):
    if ell==44.:
        wires={"free assembly":spring_stock(89953,[72,0,48])}
    else:wires={"body":spring_stock(4255,[72,0,48]),"piston":spring_stock(4254,[72,0,48+ell])}
    brakes[ell]={k:hit(h,world) for k,h in wires.items()}
test_static={k:hit(v,world) for k,v in anchor.items()}
expected={"back-ear/64":{"bridge/0"},"back-ear/80":{"bridge/0"},"common-rod":set()}
unknown={k:{j:w for j,w in hits.items() if j not in expected[k]} for k,hits in test_static.items()}
crossing_fit={k:hit(v,{j:a for j,a in anchor.items() if j!=k}) for k,v in anchor.items()}
exit={}
for sign in (-1,1):
    move=np.array([48.*sign,0,0])
    A0=anchor["common-rod"]
    exit[sign]={k:w for k,g in {**world,**{f"ear/{x}":anchor[f"back-ear/{x}"] for x in (64,80)}}.items() if (w:=pressure(A0,g,move))}
nims=[]
for L in (39.5,40.,40.5):
    # True orthogonal connector moves with the far eye. Do not impose a false static reaction at the distant output axis.
    s(f"cross-angle/{L}",6536,[80,0,L+48],pin(cr));s(f"cross-32062/{L}",32062,[76,0,L+48],[0,0,0,1])
    theta=float(np.degrees(np.arcsin((40-L)/8)))
    qt=pin(Rotation.from_euler("y",theta,degrees=True).as_matrix() @ br)
    s(f"test-60483/{L}",60483,[72,8,80],qt);s(f"test-pin-Y/{L}",2780,[80,4,L+40],r("z",90))
    section=[f"{q}/{L}" for q in ("cross-angle","cross-32062","test-60483","test-pin-Y")]
    c={k:mesh(M[k]) for k in section}
    nims.append({"L":L,"fixedBaseInteractions":{k:hit(g,world) for k,g in c.items()},
       "kinematicTrialOnly":True})
print(json.dumps({"newPlacements":M,"allFixedOriginalCrossingOfNewAnchor":test_static,"unintendedFixedOriginalCrossingOfNewAnchor":unknown,
 "independentSoftBodyPoses":brakes,"intendedAnchorFitIntersections":crossing_fit,
 "rawRodBothDirectionServiceSweeps":exit,"orthogonalLooseOutputTrial":nims,
 "unbridgedAxialReachFromOldFrameMm":36,"completeMDrive":False,"measuredRetention":False,"physical":False},indent=2))
