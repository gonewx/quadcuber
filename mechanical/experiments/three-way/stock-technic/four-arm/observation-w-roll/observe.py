#!/usr/bin/env python3
"""Two projected observations for the in-place OEM four-arm source, not a camera capture."""
import argparse,hashlib,importlib.util,json,math,sys
from itertools import product
from pathlib import Path
import numpy as np

SHA="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
SRC="mechanical/experiments/three-way/four-arm/"
SV=("R","L")
CAMERA=(np.array([0.,-180.,-50.]),np.array([0.,-180.,50.]))
OFFAXIS=np.array([0.,-260.,220.])
LOOK=np.array([0.,-27.,0.])
PINS={"build.py":"3a694d83966e61914265a09652c120293c828bbc552818889a21f73a5c2a7ec0",
      "fixtures-validation.json":"4637fc728dabe76aba3c6dc9f9401c39083cc55491a72c0e366d5b8f8f5f470e",
      "r5-base.ldr":"9258497010a0e5e0cdb4535a9d08a05d789e4d2fed8303668de4d19f5e150f71"}
FORKS={"R":(147,146,1),"L":(313,314,-1)}

def need(c,m):
    if not c:raise ValueError(m)
def pretty(a):
    if np.ndim(a)==0:
        return 0. if abs(float(a))<.000000005 else round(float(a),8)
    return [pretty(k) for k in a]

INPUT_LOCK_SHA256 = "b7922a9a60372cc0ea0c9c9fcc2725a183fcb4c7cd2fb23f4db227c326567823"

def verify_inputs(root):
    lock=Path(__file__).resolve().with_name("native-inputs-sha256.json")
    data=lock.read_bytes()
    need(hashlib.sha256(data).hexdigest()==INPUT_LOCK_SHA256,"frozen input lock bytes changed")
    manifest=json.loads(data)
    need(manifest["frozenCommit"]==SHA and len(manifest["files"])==12,"unexpected input manifest")
    for name,h in manifest["files"].items():
        p=Path(name)
        need(not p.is_absolute() and ".." not in p.parts,"non-repository input path")
        native=root/p
        need(native.is_file() and not native.is_symlink() and native.resolve().is_relative_to(root),
             "missing or redirected frozen input: "+name)
        need(hashlib.sha256(native.read_bytes()).hexdigest()==h,"frozen input SHA-256 differs: "+name)
    want={name for name in manifest["files"] if name.startswith("mechanical/parts/")}
    have={p.relative_to(root).as_posix() for p in (root/"mechanical/parts").glob("*.dat")}
    need(have==want,"unexpected loose CAD .dat")
    return len(manifest["files"])

def load(repo):
    root=repo.resolve()
    verify_inputs(root)
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("frozen_arms_observation",root/SRC/"build.py")
    B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
    return B

def rx(deg):
    a=math.radians(deg); c=math.cos(a);s=math.sin(a)
    return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def mk(p,part,G,arm="",moving_head=False):
    return dict(id=p,part=part,g=G,lo=G.min((0,1)),hi=G.max((0,1)),arm=arm,head=moving_head)

def cube_centerbox(dw):
    points=np.array(list(product((-28.,28.),repeat=3)))+np.array([0.,0.,dw])
    face=np.asarray([(0,1,3),(0,3,2),(4,5,7),(4,7,6),(0,4,5),(0,5,1),(2,6,7),(2,7,3),(0,2,6),(0,6,4),(1,3,7),(1,7,5)])
    return mk("ideal56","mathematical-block",points[face])

def base(B):
    arm=B.C.state_parts(dict.fromkeys("RLFB",(0.,0.)))
    fixed=B.frame_parts()+B.pivot_parts()+B.lever(40.8)+[p for p in B.C.core_parts(40.8) if B.ROLE[p.note]!="lever"]
    stock={i:mk(f"arm-{i}",p.name,B.C.world(p),p.arm,bool(p.head)) for i,p in enumerate(arm,1)}
    support=[mk(f"stock-{i}:{p.note}",p.name,B.C.world(p)) for i,p in enumerate(fixed,1)]
    need(len(arm)==668 and len(stock)+len(support)==977,"unexpected base count excluding two retracted keys")
    # At D=40.8 these index keys are retracted along exterior W by 24 mm each, per original animation.
    support.extend(mk(k.note,k.name,B.C.world(k)+[0.,0.,24. if k.pos[0]>0 else -24.]) for k in B.index_parts())
    need(len(stock)+len(support)==979,"unexpected full scene")
    return stock,support

def bbox(r,p,q):
    lo,hi=np.minimum(p,q),np.maximum(p,q)
    return bool(np.all(r["lo"]<=hi+1e-8) and np.all(r["hi"]>=lo-1e-8))

def hits(r,p,q):
    # Strict finite ray to the endpoint; includes triangles of the material under observation.
    g0=r["g"]
    if not bbox(r,p,q):return None
    lo,hi=np.minimum(p,q),np.maximum(p,q)
    mask=((g0.min(1)<=hi+1e-8)&(g0.max(1)>=lo-1e-8)).all(1)
    ids=np.flatnonzero(mask);g=g0[mask]; d=q-p
    if not len(g):return None
    a=g[:,1]-g[:,0]; b=g[:,2]-g[:,0]; u=np.cross(d,b)
    det=np.einsum("ij,ij->i",a,u)
    inv=np.divide(1,det,out=np.zeros_like(det),where=abs(det)>1e-10)
    t0=p-g[:,0]
    s=np.einsum("ij,ij->i",t0,u)*inv
    q0=np.cross(t0,a)
    v=(q0@d)*inv
    t=np.einsum("ij,ij->i",q0,b)*inv
    k=np.flatnonzero((abs(det)>1e-10)&(s>=-1e-8)&(v>=-1e-8)&(s+v<=1.+1e-8)&(t>1e-8)&(t<1.-1e-8))
    if not len(k):return None
    m=k[np.argmin(t[k])]
    return float(t[m]),int(ids[m])

def look(p,q,scene):
    blockers=[]
    for r in scene:
        j=hits(r,p,q)
        if j:blockers.append((j[0],r["id"],r["part"],j[1]))
    if not blockers:return dict(clearInNominalStaticMesh=True)
    t,name,part,tri=min(blockers)
    return dict(clearInNominalStaticMesh=False,occluder=name,part=part,triangle=tri,pointUVWmm=pretty(p+t*(q-p)))

def native_anchor(stock,i,w,is_far=False):
    shape=stock[i]; allv=shape["g"].reshape(-1,3)
    chosen=np.flatnonzero(np.isclose(allv[:,2],w,atol=1e-8)&((np.abs(allv[:,0])>38.) if is_far else True))
    ix=int(chosen[np.argmin(allv[chosen,1])])
    pos=allv[ix].copy()
    need(shape["part"]=="32449.dat","not the original near fork")
    return pos,dict(part="32449.dat",instanceOneBased=i,triangle0Based=ix//3,vertex0Based=ix%3)

def pts(stock,side):
    lo,hi,sign=FORKS[side]
    out={}
    for label,i,w,far in (("nearWminus",lo,-8,False),("nearWplus",hi,8,False),("secondStationWplus",hi,8,True)):
        p,n=native_anchor(stock,i,w,far)
        out[label]=(p,n,True)
    for u in (12.,18.):
        for w in (-1,1):
            out[f"idealTopSeamReferenceAtU{int(u)}W{w:+}"]=(np.array([sign*u,-28.,w*56./6.]),None,False)
    return out

def norm(x):return x/np.linalg.norm(x)
def view_axes(c):
    k=norm(LOOK-c); u=norm(np.cross(k,[0.,-1.,0.])); v=np.cross(u,k)
    return np.stack((u,v,k))
def project(p,c):
    q=view_axes(c)@(p-c)
    return 900.*q[:2]/q[2]
def direction(x,c):
    return norm(view_axes(c).T@np.r_[np.asarray(x)/900.,1.])
def triang(p):
    a,b=CAMERA
    u,v=[direction(project(p,c),c) for c in CAMERA]
    q=np.linalg.lstsq(np.column_stack((u,-v)),b-a,rcond=None)[0]
    return (a+q[0]*u+b+q[1]*v)/2.,math.degrees(math.acos(np.clip(u@v,-1,1)))

def measured(positions):
    A=positions["nearWminus"];B=positions["nearWplus"]
    d=B-A
    C=np.mean([v for k,v in positions.items() if k.startswith("idealTop")],axis=0)
    delta=math.atan2(-d[1],d[2])
    # Pivot under pure W/U model has V=0/W=0. Use the original fork upper-pair average V from authentic native mesh.
    return delta,C,(A+B)/2.

def nominal_scene(B,stock,still,d,phi):
    R=rx(phi)
    arms=[mk(s["id"],s["part"],s["g"]@R.T,s["arm"],s["head"]) if
                (s["arm"] in SV and s["head"] and phi!=0) else s for s in stock.values()]
    return still+arms+[cube_centerbox(d)]

def report(repo):
    B=load(repo)
    stock,still=base(B)
    oldpts={x:pts(stock,x) for x in SV}
    allout=[]
    # Two static signed probes; not mechanical loads, tolerance standards, reachable motions or a full visibility sweep.
    for drift,stretch in ((0.,0.),(.8,1.),(-.8,-1.),(-.8,1.)):
        G=nominal_scene(B,stock,still,drift,stretch);aout={}
        for ar in SV:
            rays={}
            pred={}
            triangAngles=[]
            for k,(p,n,lah) in oldpts[ar].items():
                q=rx(stretch)@p if lah else p+[0.,0.,drift]
                pred[k],angle=triang(q);triangAngles.append(angle)
                need(np.linalg.norm(pred[k]-q)<1e-8,"camera algebra failed in synthetic noiseless scene")
                rays[k]=dict(nominalTargetUVWmm=pretty(q),actualStockVertex=n,
                    viewBoth=[look(eye,q,G) for eye in CAMERA])
            roll,midSeams,upperCenter=measured(pred)
            vUP=oldpts[ar]["nearWplus"][0][1]
            raw=float(upperCenter[2]-midSeams[2])
            fixed=raw-vUP*math.sin(roll)
            need(abs(fixed+drift)<1e-8 and abs(math.degrees(roll)-stretch)<1e-8,"geometry separation failure")
            p=pred["nearWminus"];q=pred["nearWplus"];r=pred["secondStationWplus"]
            third=float(np.linalg.norm(np.cross(q-p,r-p)))
            need(third>1,"second station collinear with outer forks")
            aout[ar]=dict(rays=rays,minConvergenceDeg=pretty(min(triangAngles)),
                allBothViewClear=all(v["clearInNominalStaticMesh"] for k,x in rays.items() for v in x["viewBoth"]),
                geometryOnlyRollDeg=pretty(math.degrees(roll)),rawUpperPairMidWMinusSeamCenterMm=pretty(raw),
                rawMidpointContributionFromRollMm=pretty(vUP*math.sin(roll)),
                separatedRelativeHeadWmm=pretty(fixed),thirdPointAreaTwiceMm2=pretty(third))
        allout.append(dict(idealCubeShiftWmm=drift,headMeshWorldRollAboutUdeg=stretch,
                          idealUsesFrozenNoiselessSyntheticCameraOnly=True,arms=aout))
    G=nominal_scene(B,stock,still,0.,0.)
    tray={}
    for ar,sig in (("R",1),("L",-1)):
        p=np.array([sig*80.,108.4,-sig*8.])
        tray[ar]=[look(eye,p,G) for eye in CAMERA]
    closeBranch={}
    for ar in SV:
        targets=oldpts[ar]
        closeBranch[ar]={k:look(OFFAXIS,p,G) for k,(p,_,ishead) in targets.items() if not ishead}
    need(all(allout[0]["arms"][x]["allBothViewClear"] for x in SV),"reference simultaneous view not proven")
    need(all(not u["clearInNominalStaticMesh"] for arms in tray.values() for u in arms),
         "comparison tray actual stops may need new description")
    return dict(status="HOLD_REAL_OPTICAL_HARDWARE_AND_METROLOGY_NOT_AVAILABLE",
        originalSHA=SHA,sourceFilesSHA256=PINS,axes="U along right arm, V downward, W side-to-side transverse, mm",
        mode="D nominal low 40.8 mm, both upper tray keys retracted per original, arms all closed 0 except the declared static R/L roll hypotheses",
        eyeWorldUVWmm=[pretty(eye) for eye in CAMERA],focalPxOnlySynthetic=900,lookAtUVWmm=pretty(LOOK),
        realSeamNote="only ideal top layer-side surface proxies here; real grooves, lighting and identity unverified",
        observations=allout,originalTrayDirectStopRaysSeparateRecord=tray,offAxisCounterexampleAtNominal=closeBranch,
        realCameraAndActualInstrumentAvailable=False,realFixtureOperated=False,forcesOrMechanicalReleaseProven=False)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True,help="authorized local dd9887f worktree or Git archive; no connection needed")
    p.add_argument("--check-inputs-only",action="store_true")
    a=p.parse_args()
    if a.check_inputs_only:
        print(f"{verify_inputs(a.repo.resolve())} exact existing Git input files validated ({SHA}).")
    else:
        print(json.dumps(report(a.repo),indent=2))
