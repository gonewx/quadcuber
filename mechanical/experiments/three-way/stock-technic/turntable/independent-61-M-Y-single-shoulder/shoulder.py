#!/usr/bin/env python3
"""One molded stock shoulder replaces a freely axially removable middle axle."""
from pathlib import Path
import hashlib
src=Path(__file__).resolve().parent.parent/"independent-61-M-right-angle"/"right_angle.py"
data=src.read_bytes();assert hashlib.sha256(data).hexdigest()=="cf859cd02cea610ee0fd6b5aeaed64c30e2e3e107e020117c3a82d540386d81e"
pref,sep,_=data.decode().partition("\ncentral=mesh(");assert sep
f0=__file__;__file__=str(src);exec(compile(pref,str(src),"exec"));__file__=f0
# Same genuine crank/high mount, independently replace the central rod and add a rigid spacer.
short_file=stock/'mechanical/experiments/three-way/stock-technic/in-hand/five-x-heel-short-stop-inspection.mpd'
short_bytes=short_file.read_bytes()
assert hashlib.sha256(short_bytes).hexdigest()=='604098bb72fb12dd7eba67f8a32d626a2ab62ee40b483d8dcbb9f2bd4d47ff91'
short_lib={k.lower():s.splitlines() for k,s in (x.split(chr(10),1) for x in short_bytes.decode().replace(chr(92),'/').split('0 FILE ')[1:])}
for k,v in short_lib.items():
    if k.endswith('.dat'):u.b.ac.RAW.setdefault(k,v)
spacer=node("3713-separation-spacer",3713,[72,24,80],r("x",-90))
A1=mesh(spacer);table={}
for rr in rows:
    L=rr["inputL"];theta=rr["nominalAngleDeg"]
    R=R_y(theta)
    axle=node("87083-mid",87083,[72,20.8,80],pin(R@Rz(90)))
    G=mesh(axle)
    h=mesh(rr["nativeJointPlacements"]["upper-output-crank"])
    root=W["front-7L"]
    H=G[(G[:,:,1].min(1)>=36-1e-7)]
    table[str(L)]={
      "negativeAxialContact": [strict(H-.025*Y,h),strict(h-.025*Y,A1),strict(A1-.025*Y,root)],
      "positiveAxialContact": [strict(H+.025*Y,h),strict(h+.025*Y,A1),strict(A1+.025*Y,root)],
      "rawAxleFixedFrameIntersections":raw_overlap(G,W),
      "nativeMoldedHeadPose":axle,
    }
print(json.dumps({"independentSpacer":spacer,"bothYSignsProven":False,"cases":table,
 "spacerStaticAgainstDiagonal":strict(A1,bridge["diagonal"]),
 "spacerIfInstalledAfterDiagonal":sweep_static(A1,24*Y,{"diagonal":bridge["diagonal"]}),
 "realLoadedLock":False,"hardware":False},indent=2))
