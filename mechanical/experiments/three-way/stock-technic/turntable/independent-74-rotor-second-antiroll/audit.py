#!/usr/bin/env python3
"""Same 74: second real OEM anti-roll tie on exact prior outboard 74 root, with positive-only physical contacts."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorCrossRoot","aux43093","auxConfric4","auxAxleEnd20"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def read(path,sha):
    x=path.read_bytes();h=hashlib.sha256(x).hexdigest();assert h==sha,(path,h);return x
read(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(read(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(read(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(read(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
part=read(a.part11478,"61b24c21ff9f94a34efe16c178efc2c28b2d16b3d83c3e40c8010f1b987bd61e")
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
G=q.b; D=q.d
for fn,f,hh in (("43093.dat",a.aux43093,"6ff7c720e1492cf27e8a10a79ffb2eda93608ffea43dc3f40670f399141311b2"),("confric4.dat",a.auxConfric4,"038addd6f853b704739ee4c9d9432a9557b02e2e6ab8ba874abb35bd9c90a56a"),("axleend20.dat",a.auxAxleEnd20,"ab1e77729fa281549ece68f4ba918b7a673ab4b4678df930969ef1cd016f86c8")):
    G.ac.RAW[fn]=["0 FILE "+fn,*read(f,hh).decode().splitlines()]
G.ac.RAW["11478.dat"]=["0 FILE 11478.dat",*part.decode().splitlines()]
def mesh(n):return G.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
R={k:q.V[k]+[0.,-16.,0.] for k in q.R}
F={k:q.V[k]+[0.,-16.,0.] for k in q.F}
for k,*_ in r68["replacementOldNewExtentY"]:del R[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):R[k]=mesh(n)
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith(("Z/actual4L/","Z-sleeve/")):R[k]=mesh(n)
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    n=dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
       position=[s*32.,-38.,float(z)],quaternion=D.rot("x",90),includeInBom=True)
    R[k]=mesh(n)
assert len(R)==53 and len(F)==21
N={}
S={}
ShoeSrc=json.loads(read(a.priorShoe,"1c9870be9ea64b8a24bd938d02118cec9396b1cdc6c3e93fde8c2d59a0935c54"))
Lsrc=json.loads(read(a.priorLower,"a8e54c0906ba81f0fa9453bc2c9198a5c31b5d9b2ae9a1740edd929ed0864152"))
def put(k,id,xyz,Q=D.I):
    n=dict(id=k,partId=str(id),meshId=f"{id}.dat",color=14,parent="frame",
      position=list(xyz),quaternion=Q,includeInBom=True)
    N[k]=n;S[k]=mesh(n);return k
G0=put("fixed-bed-extension-40490",40490,[48.,-136.,56.],D.rot("z",90))
pins={k:put(f"fixed-bed-2780/{k}",2780,[44.,-136.,float(k)]) for k in (24,32)}
L=put("lower-plate-11478",11478,[8.,-42.,48.])
U=put("outboard-11478-upper-shoe",11478,[8.,-34.,54.])
moving=R["Z-sleeve/1"]
assert all(N[k]==node for k,node in ShoeSrc['candidateNodesNotAConnectedAssembly'].items())
assert Lsrc['candidateNodes'][L]==N[L]
def ray_axis(T,r,axis):
    ii=[j for j in (0,1,2) if j!=axis]
    t=T[:,:,[*ii,axis]].copy();t[:,:,:2]-=np.asarray(r)
    H=t[:,0,:2];U=t[:,1,:2]-H;V=t[:,2,:2]-H
    d=U[:,0]*V[:,1]-U[:,1]*V[:,0]
    e=np.where(abs(d)>1e-10,d,1.)
    a=(-H[:,0]*V[:,1]+H[:,1]*V[:,0])/e
    b=(-U[:,0]*H[:,1]+U[:,1]*H[:,0])/e
    p=(abs(d)>1e-10)&(a>1e-6)&(b>1e-6)&(a+b<1.-1e-6)
    z=t[:,0,2]+a*(t[:,1,2]-t[:,0,2])+b*(t[:,2,2]-t[:,0,2])
    return np.unique(np.round(z[p],8)).tolist()
def clip(P,i,v,sg):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sg>=0.
    for q in P:
        t=(q[i]-v)*sg>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def inside(T,x,z,ang=0.,y=0.):
    E=np.array([x,y,z]);W=(T-E)@Rotation.from_euler("y",ang,degrees=True).as_matrix()
    lo=np.array([-28.,-36.,-28.]);hi=np.array([28.,20.,28.])
    for t in W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]:
        v=list(t)
        for j in range(3):
            v=clip(clip(v,j,lo[j],+1),j,hi[j],-1)
            if not v:break
        if v:
            p=np.mean(v,0)
            if ((p>lo+1.e-7)&(p<hi-1.e-7)).all():
                return (p@Rotation.from_euler("y",ang,degrees=True).as_matrix().T+E).round(8).tolist()
    return None
TGT="Z-sleeve/1"; PAD="Z-upper-stop-pad/1"; SPINE="Z-stock-11L-spine"; AX="Z/actual4L/1"; E=np.array([0.,1.,0.]); Z=np.array([0.,0.,1.]);
ROOT={k:T for k,T in S.items() if k not in (L,U)}
BASE=F|{k:T for k,T in R.items() if k!=TGT}
PARKED_EXTENDED_SHOE=S[U]+40.*Z+4.*E
FASTENERS={k:R[k] for k in ("Z-pad-return/1/24","Z-pad-return/1/40")}

def rounded(v):return round(float(v),8)
def ext(T):return [list(map(rounded,x)) for x in bounds(T)]
def xcross(A,B,AB=None,BB=None):
    l,h=AB or bounds(A);m,n=BB or bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None

def hits(A,delta,objects,collect_first_only=False):
    out={}; AB=bounds(A);B={k:bounds(v) for k,v in objects.items()}
    for j,off in enumerate(delta):
        d=np.asarray(off);box=tuple(x+d for x in AB)
        for k,T in sorted(objects.items()):
            if k not in out and (pt:=xcross(A+d,T,box,B[k])) is not None:
                out[k]={'i':j,'deltaXYZmm':list(map(rounded,d)),'strictPointXYZmm':pt}
        if out and collect_first_only:break
    return out

def y(n0,n1,n):return np.linspace(n0,n1,n)[:,None]*E

def bnd_axis_profiles():
    offsets=[(.081,.123),(-.127,.091),(.213,.371)]; wall=[(math.cos(a)*2.85,math.sin(a)*2.85) for a in (.25,1.1,2.,3.,4.1,5.1,6.)]
    crosses=[(1.6,.3),(1.5,1.5),(2.5,.12),(.51,2.7)]
    return {k:{"nativeExtentXYZmm":ext(V),"threeCoreLinesAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in offsets],
        "radialControlsAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in [*wall,*crosses]]} for k,V in {
            PAD:R[PAD],TGT:moving,AX:R[AX],L:S[L],SPINE:R[SPINE]}.items()}

OLD_EYE='DK-cup-outboard-original-6536-1-1'; SILL='DK-rotor-true-X-axis-sill-1'; OLD_PIN='DK-rotor-true-X-3-stack-capture-1-1'
X=np.array([1.,0.,0.]); pinAxis=np.array([32.,-56.,0.]); newEye=np.array([40.,-56.,8.]); newShaft=np.array([40.,-44.,8.]);
newPort=put('new-6536-true-X-in-Y-out',6536,newEye,q.N[OLD_EYE]['quaternion'])
newPin=put('new-6558-transverse-bridge',6558,pinAxis,q.N[OLD_PIN]['quaternion'])
newKey=put('new-3705-Y-key-unretained',3705,newShaft,r74['Z_stockAlternatives'][AX]['quaternion'])
A,P,K=(S[k] for k in (newPort,newPin,newKey))
assert np.max(abs(K-(R[AX]+newShaft-np.array(r74["Z_stockAlternatives"][AX]["position"]))))<1e-8
V=F|R|ROOT|{L:S[L],U:PARKED_EXTENDED_SHOE}

priorRoot=json.loads(read(a.priorCrossRoot,'74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b'))
assert all(priorRoot['physicalNewStockNodesAsTrials'][m]==N[m] for m in (newPort,newPin,newKey))
BRACE=put('11478-short-tie-X8-to-X40',11478,[24.,-50.,8.],D.rot('y',90.))
SOCKET='Z-stock-11L-spine'; ROOTPIN=put('43093-second-independent-Z8-spine-pin',43093,[8.,-52.,8.],D.rot('z',90.))
T,P2=S[BRACE],S[ROOTPIN]
assert [b[1] for b in ext(P2)]==[-60.,-44.2], ext(P2)

# Geometry of round end/pin vs cross port; the centre rays only prove an open channel.
def port(T,loc,i):
    jj=[j for j in range(3) if j!=i];Q=np.asarray(loc)[jj]
    return {"axesXYZ":loc,"index":i,"centre3":[ray_axis(T,Q+[u,v],i) for u,v in ((.081,.123),(-.127,.091),(.213,.371))],
      "walls_and_Key_controls":[ray_axis(T,Q+[u,v],i) for u,v in ((2.85,.2),(0.,2.85),(2.5,.1),(1.5,1.5),(1.6,.30))]}
profiles={SOCKET:port(R[SOCKET],[8.,-52.,8.],1),'thinTieInnerKey':port(T,[8.,-50.,8.],1),'thinTieOuterKey':port(T,[40.,-50.,8.],1),ROOTPIN:port(P2,[8.,-52.,8.],1)}

def yseg(a,b,n):return np.linspace(a,b,n)[:,None]*E

def linear_translate(a,t):return [a[0]+t,a[1]+t,a[2]+t]

ci={k:v for k,v in V.items() if k!=SOCKET}
# Check if putting the original-stock bridge down from above can be done without input and clear later remains.
seqs={
 "innerPinDownFromPositiveY_BareAllOtherOldBodies":hits(P2,yseg(24.,0.,121),ci|{newPort:A,newPin:P},False),
 "innerPinDownFromPositiveY_OnlyIntendedSocket_contactOrRibs":hits(P2,yseg(24.,0.,121),{SOCKET:R[SOCKET]},False),
 "braceDownFromPositiveY_BothTrueKeysAlreadyThere":hits(T,yseg(32.,0.,161),V|{ROOTPIN:P2,newKey:K,newPort:A,newPin:P},False),
 "outerKeyWithdrawFromPositiveY_KeepBraceAndPin":hits(K,yseg(0.,40.,201),V|{ROOTPIN:P2,BRACE:T,newPort:A,newPin:P},False),
 "outerKeyWithdrawFromNegativeY_KeepBraceAndPin":hits(K,yseg(0.,-40.,201),V|{ROOTPIN:P2,BRACE:T,newPort:A,newPin:P},False),
 "braceUncommandedLift9WithBothKeysNotMoved":hits(T,yseg(0.,9.,181),V|{ROOTPIN:P2,newKey:K,newPort:A,newPin:P},False),
 "braceUpTo9AfterOuterKeyWithdrawn":hits(T,yseg(0.,9.,181),V|{ROOTPIN:P2,newPort:A,newPin:P},False),
 "braceLaterallyExitsFromRaised9AfterOuterKeyWithdrawn_plusX":hits(T+9.*E,np.linspace(0.,40.,201)[:,None]*X,V|{ROOTPIN:P2,newPort:A,newPin:P},False),
 "braceLaterallyExitsFromRaised9AfterOuterKeyWithdrawn_minusX":hits(T+9.*E,np.linspace(0.,-40.,201)[:,None]*X,V|{ROOTPIN:P2,newPort:A,newPin:P},False),
 "braceCannotLeaveStraightDownAtWorkPosition":hits(T,yseg(0.,-24.,121),V|{ROOTPIN:P2,newPort:A,newPin:P,newKey:K},True),
 "innerPinVerticalWithdrawalUpAfterBraceIsRemoved":hits(P2,yseg(0.,24.,121),ci|{newPort:A,newPin:P},False),
 "innerPinVerticalWithdrawalDownAfterBraceIsRemoved":hits(P2,yseg(0.,-24.,121),ci|{newPort:A,newPin:P},False),
 "whileKeyIsSeated_noDirectSidewaysXminus":hits(K,np.linspace(0.,-8.,161)[:,None]*X,{newPort:A,BRACE:T},True),
 "whileKeyIsSeated_noDirectSidewaysXplus":hits(K,np.linspace(0.,8.,161)[:,None]*X,{newPort:A,BRACE:T},True),
}

allDiff=V|{ROOTPIN:P2,newPin:P}

def xroll(a,deg):return (a-pinAxis)@Rotation.from_euler('x',deg,degrees=True).as_matrix().T+pinAxis
rds={}
for sg in (-1,1):
    cd={}
    for ki,deg in enumerate(np.linspace(0.,sg*8.,161)):
        for s,m in ((newPort,A),(newKey,K)):
            if s not in cd and (w:=xcross(xroll(m,deg),T)) is not None:cd[s]=[ki,rounded(deg),w]
        if len(cd)==2:break
    rds[str(sg)]=cd

# Remove no part: intentionally slide the keyed brace up far enough to lose its independent inboard key,
# maintaining the outer engagement and letting it rotate consistently with the unbraced receiver.
FAULT=9.
rollFailure={}
for sg in (-1,1):
    rr={}
    for i,deg in enumerate(np.linspace(0.,sg*4.,81)):
        for s,m in ((newPort,A),(newKey,K),(BRACE,T+FAULT*E)):
            C=xroll(m,deg)
            for k,v in allDiff.items():
                if s==newPort and k==newPin:continue
                key=s+' + '+k
                if key not in rr and (w:=xcross(C,v)) is not None:rr[key]=[i,rounded(deg),w]
            key=s+' + cube-centred'
            if key not in rr and (pt:=inside(C,0.,0.,0.,0.)) is not None:rr[key]=[i,rounded(deg),pt]
    rollFailure[str(sg)]={"samples":81,"firstForeign":rr}
# The same rigid ideal cube is an obstruction only if one tries to lift the brace straight off BOTH keys.
# Ordered disassembly is separate and requires no physical operation here.
wrongRaise={}
for i,d in enumerate(np.linspace(0.,24.,121)):
    if (w:=inside(T+d*E,0.,0.,0.,0.)) is not None:wrongRaise={'sample':i,'braceRise_mm':rounded(d),'XYZ_mm':w};break

assert not seqs["innerPinDownFromPositiveY_BareAllOtherOldBodies"] and not seqs["braceDownFromPositiveY_BothTrueKeysAlreadyThere"]
assert not seqs["braceUncommandedLift9WithBothKeysNotMoved"]
assert not seqs["outerKeyWithdrawFromPositiveY_KeepBraceAndPin"] and not seqs["outerKeyWithdrawFromNegativeY_KeepBraceAndPin"]
assert not seqs["braceLaterallyExitsFromRaised9AfterOuterKeyWithdrawn_plusX"] and not seqs["braceLaterallyExitsFromRaised9AfterOuterKeyWithdrawn_minusX"]
assert all(seqs[k] for k in ("braceCannotLeaveStraightDownAtWorkPosition","whileKeyIsSeated_noDirectSidewaysXminus","whileKeyIsSeated_noDirectSidewaysXplus"))
assert not seqs["innerPinVerticalWithdrawalUpAfterBraceIsRemoved"] and "DK-moved-18938" in seqs["innerPinVerticalWithdrawalDownAfterBraceIsRemoved"]
assert rds["-1"][newKey][1]==-.05 and rds["1"][newKey][1]==.05 and not rds["1"].get(newPort)
assert rollFailure["-1"]["firstForeign"]=={} and rollFailure["1"]["firstForeign"][BRACE+" + raised-7L/16"][1]==2.75
assert wrongRaise["braceRise_mm"]==12.2

def rmax(W):return max(np.linalg.norm(W[:,:,::2],axis=2).ravel())

report={"scope":"True 74 original plus the prior exact independent side root and a test 11478/43093 second root tie, not work permission. Does not provide retention of the 3705 or low +Z sleeve, no active mechanism. All intended press shapes are rigid digital comparisons, not elastic installation proof.",
 "physicalAcceptance":False,"motorRunOrPoweredRelease":False,"rawModelsNotBOM":{j:N[j] for j in (BRACE,ROOTPIN)},
 "originalFixedOldPieceCount":len(F),"originalRotorPieceCount":len(R),"priorSideRootWitnessSha256":"74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b",
 "trueSecondHoleAndBothThinTieEndHoleProfiles":profiles,
 "simpleShiftsOrthogonalSeparation":{"tieY_mm":[y[1] for y in ext(T)],"innerAxlePinY_mm":[y[1] for y in ext(P2)],
    "shaftY_mm":[y[1] for y in ext(K)],
    "positiveLStillFreeWithTie_Entire4mmDifferentY_mm":rounded(bounds(S[L])[0][1]-bounds(T)[1][1]),
    "positiveLOldComparedWithPin_4mmDifferentZ_mm":rounded(bounds(S[L])[0][2]-bounds(P2)[1][2]),
    "fixed21_vs_NewTieYGapForAllYaw_mm":rounded(bounds(T)[0][1]-max(bounds(t)[1][1] for t in F.values())),
    "fixed21_vs_NewPinYGapForAllYaw_mm":rounded(bounds(P2)[0][1]-max(bounds(t)[1][1] for t in F.values())),
    "newPartsRadiusOverview_mm":[rounded(rmax(t)) for t in (T,P2)]},
 "nativeAssemblyAndSeparatelyPrescribedRemovalPaths":seqs,
 "resistsRollIfBraceHeldOnly_NotForceOrKeeper":{"perDirection_FirstNativeHitOnHeldBridge":rds},
 "unretainedTieRiseNineAndRollFault":{"bridgeShiftPlusY_mm":FAULT,"bridgeYWhenDislodged_mm":[y[1]+FAULT for y in ext(T)],"byDirection":rollFailure},
 "wrongWholeBraceRemovalStraightUpBothKeysWithCubeStillHeld":wrongRaise,
 "remaining":"A stiff geometry witness when brace is held is not axial keeper. Positive restraint must retain the brace and shaft against escape without relying on adhesive, friction or operation phase. Real minimum force, play and full head are absent. Do not change prior rotor or attempt physical work from this."}
print(json.dumps(report,sort_keys=True,indent=2))
