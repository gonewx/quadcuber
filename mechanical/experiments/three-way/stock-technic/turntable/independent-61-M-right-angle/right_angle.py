#!/usr/bin/env python3
"""Nominal 90-degree stock output wheel, independent key retention not verified."""
from pathlib import Path
import hashlib
src=Path(__file__).resolve().parent.parent/"independent-61-M-short-output-bridge"/"bridge.py"
data=src.read_bytes(); assert hashlib.sha256(data).hexdigest()=="14bef61e1c653f553d16b7cdfaeacc640e6f09063ddb256946e684d5dedbc9cb"
prefix,sep,_=data.decode().partition("\nt=bridge[");assert sep
old=__file__;__file__=str(src);exec(compile(prefix,str(src),"exec"));__file__=old
# Longer local axle replaces the fixed trial gauge, not any motor or external spring.
W={**W,**{k:t for k,t in bridge.items() if k!="output-bearing-key"}}
e0=np.eye(3)
Rz=lambda a:Rotation.from_euler("z",a,degrees=True).as_matrix()
R_y=lambda a:Rotation.from_euler("y",a,degrees=True).as_matrix()
rows=[]
for L in np.linspace(39.5,40.5,21):
    theta=float(np.degrees(np.arcsin((40-L)/8)))
    delta=8-np.sqrt(64-(L-40)**2)
    rot=R_y(theta)
    axes={
        "local-exact-axle":node("local-exact-axle",3705,[72,20,80],pin(rot@Rz(90))),
        "input-crank":node("input-crank",60483,[72,8,80],pin(rot@br)),
        "upper-output-crank":node("upper-output-crank",60483,[72,32,80],pin(rot@R_y(-90)@br)),
        "input-pin":node("input-pin",2780,[80,4,40+L],r("z",90)),
        "output-gauge-only":node("output-gauge-only",2780,[112-L,36,88-delta],r("z",90)),
        "active-angle":node("active-angle",6536,[80,0,L+48],pin(cr)),
        "active-angle-X-pin":node("active-angle-X-pin",32062,[76,0,L+48],I),
    }
    risks={k:raw_overlap(mesh(s),W) for k,s in axes.items()}
    rows.append({"inputL":float(L),"nominalAngleDeg":theta,
     "outputXYPlaneHoleXZ":[float(112-L),float(88-delta)],
     "inputOffCenterX":float(delta),"nativeFixturesCrossing":risks,"nativeJointPlacements":axes})
central=mesh(node("central-actual-axle",3705,[72,20,80],r("z",90)))
actualMiddleBody={
   **W,
   "input-crank":mesh(rows[10]["nativeJointPlacements"]["input-crank"]),
   "upper-output-crank":mesh(rows[10]["nativeJointPlacements"]["upper-output-crank"]),
}
both={}
for s in (-1,1):
    both[s]={k:h for k,g in actualMiddleBody.items() if (h:=pressure(central,g,40*s*Y)) is not None }
print(json.dumps({"home":rows[10],"kinematicSamples":rows,"axisWithdrawalRawNativeCrossings":both,
"completeAxisRetention":False,"activeMClamp":False,"measuredValidMotorPhase":False,"physical":False},indent=2))
