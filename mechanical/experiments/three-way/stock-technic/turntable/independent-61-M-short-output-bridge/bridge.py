#!/usr/bin/env python3
"""Stock diagonal output bridge assembly with explicit service-order screen."""
from pathlib import Path
import hashlib
prior=Path(__file__).resolve().parent.parent/"independent-61-M-stock-shock-cross-root"/"M-cross-root.py"
input_src=prior.read_bytes();assert hashlib.sha256(input_src).hexdigest()=="59399c7bb1ed27427c88ded22bb1b10121801d9a9a8ab78650f12b15165a92f7"
prep,sep,_=input_src.decode().partition("\nbrakes={}\n");assert sep
prior_file=__file__;__file__=str(prior)
exec(compile(prep,str(prior),"exec"))
__file__=prior_file
S={}
def add(name,id,c,q):S[name]=node(name,id,c,q)
for x in (32,48):
    add(f"back-angle/{x}",15100,[x,0,48],r("y",90))
    add(f"main-slide/{x}",32316,[x,8,64],I)
    add(f"back-long-pin/{x}",6558,[x,8,48],r("z",90))
    add(f"front-pin/{x}",2780,[x,12,80],r("z",90))
add("rear-3L",32523,[40,16,48],r("y",90))
add("front-7L",32524,[56,16,80],r("y",90))
add("diagonal",32524,[54.4,24,67.2],[0,.3162277660,0,.9486832981])
add("diag-rear",2780,[40,20,48],r("z",90))
add("diag-front",2780,[64,20,80],r("z",90))
add("output-bearing-key",32062,[72,12,80],r("z",90))
assert len(S)==14
bridge={k:mesh(x) for k,x in S.items()}
W={**world,**anchor}
def raw_overlap(t,group):return {k:v for k,h in group.items() if (v:=strict(t,h)) is not None}
def sweep_static(t,vec,group):return {k:v for k,h in group.items() if (v:=pressure(t+vec,h,-vec)) is not None}
t=bridge["back-long-pin/48"]
early=sweep_static(t,24*Y,{"diagonal":bridge["diagonal"]})
by={}
for L in (39.5,40.,40.5):
    theta=float(np.degrees(np.arcsin((40-L)/8)))
    outOrient=pin(Rotation.from_euler("y",theta,degrees=True).as_matrix()@br)
    TT={
      'redirector':mesh(node('redirector',6536,[80,0,L+48],pin(cr))),
      'inputCross':mesh(node('inputCross',32062,[76,0,L+48],I)),
      'outputCrank':mesh(node('outputCrank',60483,[72,8,80],outOrient)),
      'inputPin':mesh(node('inputPin',2780,[80,4,L+40],r("z",90))),
      'actualPiston':spring_stock(4254,[72,0,48+L]),
    }
    by[L]={k:raw_overlap(g,{**W,**bridge}) for k,g in TT.items()}
fit={k:raw_overlap(y,W) for k,y in bridge.items()}
expected={k:{"bridge/0"} for k in ("back-angle/32","back-angle/48")}
other={k:{j:v for j,v in h.items() if j not in expected.get(k,set())} for k,h in fit.items()}
print(json.dumps({"newStockPlacements":S,
 "backLongPinIfDiagonalIsAlreadyFitted":early,
 "remainingNamedOldFixtureStaticFit":fit,
 "oldFixtureUnknownStaticFit":other,
 "nativeOutputScreensIncludingAllRawFits":by,
 "shortBridgeNominalOnly":True,"axisRetentionVerified":False,"trueXClampPressure":False,"sameMachineHardware":False},indent=2))
