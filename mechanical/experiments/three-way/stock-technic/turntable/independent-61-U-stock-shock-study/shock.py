#!/usr/bin/env python3
"""Separate native U-level radial compliance candidate from axial pin retention."""
from pathlib import Path
import hashlib, sys
stock=Path(sys.argv[4])
parent=Path(__file__).resolve().parent.parent/"independent-61-right-split-drive-seat"/"split.py"
data=parent.read_bytes();assert hashlib.sha256(data).hexdigest()=="893ebaf7e0bb4cfac5d6cde3044edc16c3a3c3a2c8def2a0235261d009c8eb2e"
definitions,sep,_=data.decode().partition("\nsc={}\n");assert sep
old=__file__;__file__=str(parent)
exec(compile(definitions,str(parent),"exec"))
__file__=old
from zipfile import ZipFile
asset=stock/"mechanical/experiments/three-way/stock-technic/in-hand/five-89953-soft-shock-source.zip"
assert hashlib.sha256(asset.read_bytes()).hexdigest()=="0096b9018805a26555380f1a3564a1b4c026262cc78f245826478ee6a3d4ba19"
pack={}
with ZipFile(asset) as f:
    for n in f.namelist():
        if n.endswith(".dat"):pack[n.split("/",1)[1].lower()]=f.read(n).decode("utf-8-sig").splitlines()
@functools.lru_cache(None)
def shockraw(part):
    t=[]
    for s in pack[part]:
        x=s.split()
        if not x:continue
        if x[0]=="1":t.extend(shockraw(" ".join(x[14:]).lower().replace(chr(92),"/"))@np.asarray(x[5:14],float).reshape(3,3).T+np.asarray(x[2:5],float))
        if x[0] in ("3","4"):
            g=np.asarray(x[2:],float).reshape(-1,3)
            t.append(g[[0,1,2]])
            if x[0]=="4":t.append(g[[0,2,3]])
    return np.asarray(t).reshape(-1,3,3)
axisflip=np.diag([1.,-1.,-1.])
rot=Rotation.from_euler("z",-90,degrees=True).as_matrix()
def real(p,position):return shockraw(f"{p}.dat")*.4@axisflip@rot.T+position
world={**Lall,**V}
def bbox(a):return [x.tolist() for x in bounds(a)]
def hit(t,obs):return {k:w for k,v in obs.items() if (w:=strict(t,v)) is not None}
spring={}
for y in (-16,8):
    k=str(y)
    spring[k]={"freeAssembly":hit(real(89953,[72,y,24]),world)}
    for delta in (-.5,0,.5):
        body=real(4255,[72,y,24]); stem=real(4254,[32+delta,y,24])
        spring[k][str(delta)]={"cylinder":hit(body,world),"piston":hit(stem,world)}
U=real(4255,[72,8,24])
outer=world["outer-upright"]
p=nativePin=mesh(node("u-32054",32054,[72,8,32],r("y",90)))
def aabb_range(t):return [float(x) for x in [t[:,:,2].min(),t[:,:,2].max()]]
axial={}
for u0 in (0,8.4,24):
    g=p+[0,0,u0]
    axial[str(u0)]={"pin_range":aabb_range(g),"cylinder":strict(g,U),"outer_upright":strict(g,outer),
          "others":hit(g,{k:v for k,v in world.items() if k!="outer-upright"})}
finger=p[(p[:,:,2].min(1)>=36.-1e-6)&(np.linalg.norm(p[:,:,:2]-[72,8],axis=2).max(1)>3.)]
print(json.dumps({"sameRightBaseOnly":True,"free44mmSpring":True,"noSpringForceAssumed":True,
    "poses":spring,"selectedRightU":axial,
    "stockHeadTowardsNegZ":strict(finger-.10*np.array([0.,0.,1.]),outer),
    "stockHeadTowardsPosZ":strict(finger+.10*np.array([0.,0.,1.]),outer),
    "noActuation":True,"actualRetainedAcrossBothEndStops":False,"physicalRelease":False},indent=2))
