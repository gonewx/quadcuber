#!/usr/bin/env python3
"""Verify independent upright left stock closures against a frozen right-side 61/20 assembly."""
from pathlib import Path
import hashlib
base=Path(__file__).resolve().parent.parent/"independent-61-right-axial-backstop"/"backstop.py"
data=base.read_bytes()
assert hashlib.sha256(data).hexdigest()=="e58a6851519565d2defe8276afc7d582e02024a900ab3228d14610e500cf8123"
definitions, separator, _=data.decode().partition("\nresult={\n")
assert separator
original_file=__file__; __file__=str(base)
exec(compile(definitions,str(base),"exec"))
__file__=original_file
from scipy.spatial.transform import Rotation
reflection=np.diag([-1.,1.,1.])
native_axes={**S,**add}
asymmetric={"brace","aux-pin","retainer-root"}
left={}
for k,n in native_axes.items():
    mat=reflection @ Rotation.from_quat(n["quaternion"]).as_matrix() @ reflection
    if k in asymmetric:mat=mat @ Rotation.from_euler("z",180,degrees=True).as_matrix()
    left[k]=node("L:"+k,n["partId"],reflection@n["position"],Rotation.from_matrix(mat).as_quat())
LM={k:mesh(n) for k,n in left.items()}
assert len(LM)==20 and len(W)==81
Lall=dict(W)
Lall.update({f"L:{k}":v for k,v in LM.items()})
def axis_span(t):
    l,h=bounds(t)
    xyz=t.reshape(-1,3)[:,[0,2]]
    # Use the full convex AABB to bound all triangle interiors, not the nearest radius of vertices.
    q=np.maximum(l[[0,2]],-h[[0,2]])
    return (float(l[1]),float(h[1]),float(np.linalg.norm(np.maximum(q,0))),
        float(np.linalg.norm(xyz,axis=1).max()))
def separation(a,b):
    u,v,r,s=a;j,k,l,m=b
    return max(u-k,j-v,r-m,l-s)
low=min((separation(axis_span(T),axis_span(A[v])),k,v) for k,T in LM.items() for v in u.R)
LH=cut(LM["aux-pin"],2,-1,28)
lost_stop={k:w for k,t in Lall.items() if k not in ("L:retainer-stop","L:retainer-side-pin") and
    (w:=pressure(LM["retainer-stop"],t,-8*X))}
after_stop={k:w for k,t in Lall.items() if k not in ("L:aux-pin","L:retainer-stop","L:retainer-side-pin") and
    (w:=pressure(LM["aux-pin"],t,-12*Z))}
proof={"physical":False,"nominalOpposedFortyOn61":True,"rightUnchanged":True,"noClampingTest":True,
       "stockPlacements":left,"leftVsMoving30ContinuousAxisAlone":low,
       "headShoulders":{"towardZ":pressure(LH,LM["Zrail/1"],Z),"awayFromZ":pressure(LH,LM["retainer-stop"],-Z)},
       "gateSlideWhenDedicatedPinRemoved":lost_stop,"auxRetreatWhenGateAndDedicatedPinRemoved":after_stop}
print(json.dumps(proof,indent=2))
