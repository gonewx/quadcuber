#!/usr/bin/env python3
"""Same 74: observe real +Z sleeve upper/lower from outside the retracted shoe, not a release signal."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe"):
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
TGT='Z-sleeve/1'; DATUM='Z-upper-stop-pad/1'; E=np.array([0.,1.,0.]); Z=np.array([0.,0.,1.]);
stator=F|{k:T for k,T in S.items() if k not in (L,U)}
rotor={k:T for k,T in R.items() if k!=TGT}|{L:S[L]}
lowX=[6.8,7.4,8.,8.6,9.2]; lowY=[-39.65,-39.45,-39.25]; highY=[-32.75,-32.55,-32.35]
datumY=[-49.0,-48.5,-48.0]
ray_groups={label:np.array([(x,y,36.) for x,y in itertools.product(lowX,ys)]) for label,ys in (
 ('down',lowY),('raised',highY),('datum',datumY))}
VIEWS={"oblique":[24.,-34.,120.],"straight_from_+Z":[8.,-34.,120.]}

def rnd(x):return [round(float(t),8) for t in x]
def cube(x=0.,z=0.,ang=0.):
    C=np.array(list(itertools.product((-28.,28.),(-36.,20.),(-28.,28.))))
    Q=np.asarray([[C[u] for u in inds] for v in ((0,1,3,2),(0,1,5,4),(0,2,6,4),(4,5,7,6),(2,3,7,6),(1,3,7,5)) for inds in ([v[0],v[1],v[2]],[v[0],v[2],v[3]])])
    return Q@Rotation.from_euler('y',ang,degrees=True).as_matrix().T+[x,0.,z]

def cast(origin,target,items):
    v=target-origin; best_t=1.2; best=None
    # 1.2 projection retains all approaching surfaces to >19 mm in Z, just behind the selected targets.
    for tag,T,lo,hi in items:
        end=origin+best_t*v
        if np.any(np.maximum(lo-np.maximum(origin,end),np.minimum(origin,end)-hi)>1.e-8):continue
        e1=T[:,1]-T[:,0];e2=T[:,2]-T[:,0]
        P=np.cross(v,e2);det=np.einsum('ij,ij->i',e1,P);ok=np.abs(det)>1.e-9
        bdet=np.where(ok,det,1.)
        d=origin-T[:,0];u=np.einsum('ij,ij->i',d,P)/bdet
        W=np.cross(d,e1);w=(W@v)/bdet;t=np.einsum('ij,ij->i',e2,W)/bdet
        ok&=(u>=-1.e-9)&(w>=-1.e-9)&(u+w<1.+1.e-9)&(t>1.e-6)&(t<best_t-1.e-9)
        if np.any(ok):
            best_t=float(t[ok].min());best={"owner":tag,"XYZmm":rnd(origin+best_t*v)}
    return best

def objects(shoeY,sleeveY,cubeT,cubeMesh=True,rotorYaw=0.):
    M=Rotation.from_euler('y',rotorYaw,degrees=True).as_matrix().T
    r=stator|{k:T@M for k,T in rotor.items()}|{U:S[U]+40*Z+shoeY*E}
    if sleeveY is not None:r[TGT]=(moving+sleeveY*E)@M
    if cubeMesh:r['ideal56-opaque']=cube(*cubeT)@M
    return [(k,T,*bounds(T)) for k,T in sorted(r.items())]

def check(o,shoeY=4.,sleeveY=0.,cubeT=(0.,0.,0.),cubeMesh=True,rotorYaw=0.):
    items=objects(shoeY,sleeveY,cubeT,cubeMesh,rotorYaw)
    data={}
    for k,arr in ray_groups.items():
        rays=[cast(np.asarray(o),t,items) for t in arr]
        count={}
        for f in rays:
            owner=f['owner'] if f else 'none_before_Z19.2'
            count[owner]=count.get(owner,0)+1
        data[k]={"counts":count,"center":rays[len(rays)//2]}
    dn=data['down']['counts'].get(TGT,0);up=data['raised']['counts'].get(TGT,0);ref=data['datum']['counts'].get(DATUM,0)
    # Diagnostic bin only. Requires positive recognition of material from real sleeve; no sleeve => UNKNOWN.
    tag='UNRECOGNIZED'
    if ref==len(ray_groups['datum']):
        if dn==len(ray_groups['down']) and not up:tag='LOW_PATTERN_ONLY'
        if up==len(ray_groups['raised']) and not dn:tag='HIGH_PATTERN_ONLY'
    return {'pattern_NotPermission':tag,'raySummary':data}

positions={}
for cam,O in VIEWS.items():
    positions[cam]={}
    for shoeY,sleeveY in itertools.product((0.,4.),(0.,2.,4.,None)):
        positions[cam][f"shoe{shoeY}_sleeve{sleeveY}"]=check(O,shoeY,sleeveY)
misread={str(d):check(VIEWS['oblique'],4.,d) for d in np.arange(0.,4.01,.25)}
fullBoxes={}
for SLY in (0.,4.):
    for cx,cz,yaw in itertools.product((-.50,0.,.50),(-.50,0.,.50),(-1.,0.,1.)):
        key=f'sleeve{SLY}_cx{cx}_cz{cz}_yaw{yaw}'
        Q=check(VIEWS['oblique'],4.,SLY,(cx,cz,yaw))
        fullBoxes[key]=Q['pattern_NotPermission']
eyeError={}
for sy in (0.,4.):
    for ex,ey,ez in itertools.product((-1.,0.,1.),repeat=3):
        O=np.asarray(VIEWS['oblique'])+[ex,ey,ez]
        eyeError[f'{sy}/{ex}/{ey}/{ez}']=check(O,4.,sy)['pattern_NotPermission']
laterStation={}
for rYaw,sv in itertools.product((-5.,-2.,-1.,-.5,0.,.5,1.,2.,5.),(0.,4.)):
    laterStation[f'{rYaw}/{sv}']=check(VIEWS['oblique'],4.,sv,rotorYaw=rYaw)['pattern_NotPermission']
# Re-project one and the same observed material point under the exact 4-mm CAD translation.
O=np.asarray(VIEWS['oblique']);Q=np.asarray(positions['oblique']['shoe4.0_sleeve0.0']['raySummary']['down']['center']['XYZmm'])
matched={}
for shift in (0.,4.):
    target=Q+shift*E; P=O+(target-O)*(O[2]-36.)/(O[2]-target[2])
    nativeFirst=cast(O,P,objects(4.,shift,(0.,0.,0.)))
    assert nativeFirst['owner']==TGT and max(abs(np.asarray(nativeFirst['XYZmm'])-target))<1e-6
    matched[str(shift)]={'sameNativeMaterialPointXYZ_mm':rnd(target),'perspectiveProjectionZ36_xyz_mm':rnd(P),'visibleFirstNativeHit':nativeFirst}
assert [positions['oblique'][f'shoe4.0_sleeve{sv}']['pattern_NotPermission'] for sv in (0.,4.)]==['LOW_PATTERN_ONLY','HIGH_PATTERN_ONLY']
assert set(fullBoxes.values())=={'LOW_PATTERN_ONLY','HIGH_PATTERN_ONLY'}
assert positions['oblique']['shoe4.0_sleeveNone']['pattern_NotPermission']=='UNRECOGNIZED'
assert (laterStation['0.5/0.0'],laterStation['0.5/4.0'])==('UNRECOGNIZED','UNRECOGNIZED')
assert (laterStation['-5.0/0.0'],laterStation['-5.0/4.0'])==('LOW_PATTERN_ONLY','HIGH_PATTERN_ONLY')
assert misread['0.25']['pattern_NotPermission']=='LOW_PATTERN_ONLY' and misread['3.75']['pattern_NotPermission']=='HIGH_PATTERN_ONLY'
assert all(misread[str(v)]['pattern_NotPermission']=='UNRECOGNIZED' for v in np.arange(.5,3.51,.25))
req=dict(scope='Single real 32123a; B fixed at exact CAD HOME only, shoe Z54 retreated +40, lower plate at park, root still not linked to actuator. The projected grid is a comparison witness, not actual camera, sensor, tolerance, automatic permission, human test request or proof of all six sleeves.',
  physicalAcceptance=False,poweredRelease=False,independentPhysicalDatumPart=DATUM,viewpoints_mm=VIEWS,
  projectedTargetPlaneZ_mm=36.,ray_groups_mm={k:v.tolist() for k,v in ray_groups.items()},
  actualTrueSleeveLocalYBounds_mm=rnd(np.array(bounds(moving))[:,1]),actualRaisedSleeveLocalYBounds_mm=rnd(np.array(bounds(moving+4*E))[:,1]),
  maximumIdealCubeZ_for_27_joint_poses_mm=round(max(np.amax(cube(cx,cz,a)[:,:,2]) for cx,cz,a in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.))),8),
  visibilityAtKnownShoePoses=positions,blindPreReleaseAndMidStrokeCases=misread,
  repeat_nominal_eyes_for_27_ideal_cubeposes_each_extreme=fullBoxes,
  assumed_virtual_eye_plus_minus1mm_independent_extreme_checks=eyeError,
  mismatched_whole_rotor_plus_minus_angles_not_control= laterStation,
  noSensor_assumed_matching_of_same_surface_point=matched,
  samePoint_nominal_projectedVerticalDifference_mm=round(matched['4.0']['perspectiveProjectionZ36_xyz_mm'][1]-matched['0.0']['perspectiveProjectionZ36_xyz_mm'][1],8),
  observerOffsetFromPreviouslyVerifiedFarShoeEyeWhenHighRetracted_mm=rnd(O-[8.,-30.,110.]))
print(json.dumps(req,sort_keys=True,indent=2))
