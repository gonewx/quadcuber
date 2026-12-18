#!/usr/bin/env python3
"""Trace one independent 32140 brace after the original right high pin is absent."""
from pathlib import Path
import hashlib
source=Path(__file__).resolve().parent.parent / "independent-61-right-stock-return" / "audit.py"
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=="c69397e1fe7eb113aeddc23da8af47770518b27b2bfd9edc37699f4a0ba61cf6"
definitions, separator, _ = data.decode().partition("\noldnew={}\n")
assert separator
exec(compile(definitions, str(source), "exec"))
S=right(14)
W={**A,**{n:mesh(x) for n,x in S.items()}}
add={
 "triangle_bent_32140":node("triangle_bent_32140",32140,[32,-96,40],r("x",90)),
 "triangle_return_6558":node("triangle_return_6558",6558,[32,-80,32],r("y",-90)),
 "triangle_side_2780":node("triangle_side_2780",2780,[40,-72,36],r("y",-90)),
}
AV={k:mesh(n) for k,n in add.items()}
M={k:[] for k in AV}
assert len(W)==75
for k,g in AV.items():
 v=24*Z if k=="triangle_bent_32140" else 40*Z
 for j,h in W.items():
  if w:=pressure(g+v,h,-v):M[k].append([j,w])
 W[k]=g
o=np.array([40,-104,32]);side=W["Zrail/1"]
c=np.array([32,-80,32]);point=np.array([40,-72,32]);length=float(np.linalg.norm(point-c))
angles={}
for angle in (-1.,-.05,0,.05,1.):
 n=pitch(point,angle,o)
 pos=pitch(side,angle,o)
 angles[str(angle)]={"requiredChangeMm":float(np.linalg.norm(n-c)-length),
     "swingAgainstAuxiliaryPin":strict(pos,AV["triangle_side_2780"])}
assert length>0
frozen_without_old_hl_and_aux={k:v for k,v in W.items() if k not in ("Hpin/1","Dpin/1","Zrail/1","triangle_side_2780")}
repair={}
for mode in ("triangle-remains","triangle-completely-removed"):
 a={k:g for k,g in frozen_without_old_hl_and_aux.items() if mode=="triangle-remains" or not k.startswith("triangle")}
 repair[mode]={k:w for k,g in a.items() if (w:=pressure(side,g,24*Z))}
print(json.dumps({"physicalRelease":False,"localRigidCandidateOnly":True,
  "right14OnLow61":S,"addition":add,"continuousSequentialEntryEvidence":M,
  "lostOldHighPinRigidCircleSensitivity":angles,"sideBeamMaintenanceIndependentOfRemovedPin":repair},indent=2))
