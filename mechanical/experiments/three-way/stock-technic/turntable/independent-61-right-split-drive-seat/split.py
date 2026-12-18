#!/usr/bin/env python3
"""Two equivalent stock drive-cut carrier layouts; no actual motor is claimed."""
from pathlib import Path
import hashlib
stock=Path(__import__("sys").argv[4])
__import__("sys").argv.pop(4)
base=Path(__file__).resolve().parent.parent/"independent-61-upper-hard-nose"/"fixed_nose.py"
data=base.read_bytes()
assert hashlib.sha256(data).hexdigest()=="10c217fbdb686d727480004398d40245857944d6c0d37f30519958849d3a6c73"
definitions, sep, _ = data.decode().partition("\ndef xrot(")
assert sep
old=__file__;__file__=str(base)
exec(compile(definitions,str(base),"exec"))
__file__=old
import functools
P=stock/"generated/mechanical/models/FB0-held.mpd"
buffer=P.read_bytes();assert hashlib.sha256(buffer).hexdigest()=="ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e"
records={x.lower():y for x,y in (p.split(chr(10),1) for p in buffer.decode().replace(chr(92),"/").split('0 FILE ')[1:])}
@functools.lru_cache(None)
def tri(k):
    res=[]
    for line in records[k].splitlines():
        x=line.split()
        if not x:continue
        if x[0]=='1':
            m=np.asarray(x[5:14],float).reshape(3,3)
            res.extend(tri(" ".join(x[14:]).lower())@m.T+np.asarray(x[2:5],float))
        if x[0] in ('3','4'):
            P=np.asarray(x[2:],float).reshape(-1,3)
            res.append(P[[0,1,2]])
            if x[0]=='4':res.append(P[[0,2,3]])
    return np.asarray(res).reshape(-1,3,3)
orient=[.5,.5,.5,.5]
seat={}
def add_mesh(k,id,c,q):
    seat[k]=node(k,id,c,q)
add_mesh("outer-upright",32524,[72,-16,32],r("x",90))
for y in (-40,0):add_mesh(f"bridge/{y}",32524,[56,y,40],orient)
for x,y in product((36,76),(-24,-16)):add_mesh(f"ear/{x}/{y}",43857,[x,y,40],orient)
for x,y in product((40,72),(-40,-24,-16,0)):add_mesh(f"pin/{x}/{y}",2780,[x,y,36],r("y",-90))
rot_center=np.asarray([60.,-20.,40.])
G=tri("60483.dat")*.4
# Original catalog rotation -> world rotation uses the same LDraw sign convention as the dock author.
v=node("output-60483",60483,list(rot_center),orient)
lever=mesh(v)
V={k:mesh(h) for k,h in seat.items()}
def gap(g,h):
    a,b=bounds(g);c,d=bounds(h);return float(np.maximum(a-d,c-b).max())
sc={}
for deg in range(-180,181,5):
    test=Rotation.from_euler('z',deg,degrees=True).as_matrix()
    l=(lever-rot_center)@test.T+rot_center
    original={y:mesh(node("initial",32524,[56,y,40],orient)) for y in (-24,-16)}
    sc[deg]={k:w for k,h in original.items() if (w:=strict(l,h))}
rot=[]; nearfixed=dict(V)
assert len(V)==15
k1=list(nearfixed.items())
k2=list(Lall.items())+k1
radii=np.linalg.norm((lever-rot_center)[...,:2],axis=-1)
for angle in np.arange(-45,45.0001,2.5):
    R=Rotation.from_euler('z',angle,degrees=True).as_matrix()
    a=(lever-rot_center)@R.T+rot_center
    near=min((gap(a,h),name) for name,h in k2)
    rot.append((float(angle),near))
shortest=min((g,k,theta) for theta,(g,k) in rot)
chord=2*radii.max()*np.sin(np.deg2rad(.625))
print(json.dumps({"geometryInputs":{"OEM60483TriangleCount":len(G),"atLeastParts":len(V),"factoryShaftModelIncluded":False},
  "fixedSeat":seat,"centralBarsRejectedSamples":sc,"shortestSampledOuterSeparation":shortest,
  "sampleHalfAngleMovementBoundMm":float(chord),"continuousConservativeLowerBoundMm":float(shortest[0]-chord),"samples":rot,
  "powered":False,"actualServoMount":False,"inwardCapture":False,"physical":False},indent=2))
