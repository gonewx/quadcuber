#!/usr/bin/env python3
"""Stock external output slot fit, no hypothetical carriage or automatic hold."""
from pathlib import Path
import hashlib,sys
from zipfile import ZipFile
src=Path(__file__).resolve().parent.parent/"independent-61-M-right-angle"/"right_angle.py"
data=src.read_bytes();assert hashlib.sha256(data).hexdigest()=="cf859cd02cea610ee0fd6b5aeaed64c30e2e3e107e020117c3a82d540386d81e"
pref,sep,_=data.decode().partition("\ncentral=mesh(");assert sep
old=__file__;__file__=str(src);exec(compile(pref,str(src),"exec"));__file__=old
zip=stock/"mechanical/experiments/three-way/stock-technic/four-arm/sequence/ldraw/41665.zip"
assert hashlib.sha256(zip.read_bytes()).hexdigest()=="9aa2c4c1f839e9b1c11181144b82e47bb51a50f25998e282cac748560f7f96ba"
with ZipFile(zip) as z:
 for key in z.namelist():
  if not key.endswith(".dat"):continue
  k=key.split("/",1)[-1].lower();u.b.ac.RAW.setdefault(k,z.read(key).decode("utf-8-sig").splitlines())
report=[]
for item in rows:
    L=item["inputL"];x,z=item["outputXYPlaneHoleXZ"]
    rail=node("41665-slot",41665,[x,40,92],r("z",90))
    proper=node("lengthwise-stock-32062",32062,[x,36,z],r("z",90))
    long=node("contrary-2780",2780,[x,36,z],r("z",90))
    wrong=node("wrong-axis-X-fixed-pin",32062,[72,36,z],r("z",90))
    H=mesh(rail);P=mesh(proper)
    signs={}
    for s in (-1,1):
        S=S2=np.array([s,0.,0.])
        signs[s]={"offset0p1":strict(P+.1*S,H),"offset0p15":strict(P+.15*S,H),
          "strictPositiveOnset":pressure(P,H,.25*S)}
    report.append({"L":L,"stockSlot":rail,"properPin":proper,"nominalConflict":strict(P,H),
       "properPinOtherFixedCollisions":raw_overlap(P,W),"slotOtherFixedCollisions":raw_overlap(H,W),
       "longerPinConflict":strict(mesh(long),H),"wrongPivotAxisComparison":strict(mesh(wrong),H),
       "hypotheticallyFixedSlotPerturbation":signs})
print(json.dumps({"nativeSlotOnly":True,"muchLargerExternalGuideStillMissing":True,
 "fixedXCarriageNotAttached":True,"report":report,"physical":False},indent=2))
