#!/usr/bin/env python3
"""Standalone direction/solid audit from three exact committed sources and frozen position rows."""
import argparse
from functools import lru_cache
import hashlib,json,math,subprocess
from pathlib import Path

import numpy as np

COMMIT='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
# Each tuple gives a committed path, Git object ID, plain-file SHA256, and merge policy.
# The second source deliberately takes priority for overlapping primitive names.
SOURCES=(
 ('mechanical/experiments/three-way/stock-technic/four-arm/compact/models/S1-4F-foundation-bare-review.mpd',
   'a0c0853d13b5787b9e970ba62ab22cdac508f050',
   'c78871ae77b758b19118ebc41e3e7884ef6d3cdfd19dea3cca7df534fc8be73a',True),
 ('generated/mechanical/models/support-raised.mpd',
   '2df8a60383ab355d5f1e6cfbd3e36cb1dc670424',
   '4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1',True),
 ('mechanical/experiments/three-way/stock-technic/native-viewer/input/heel428-neutral.mpd','2e19151e516e4538e17128908ecff8a1e82fca17','38803addf04db2ffef7c3a7a622e983e961eb8f7600be769c7f58e08b48165f8',False),
)

def key(v):
    return v.lower().replace(chr(92),'/')

def source_parts(repo):
    allp={}
    for path,git_blob,sha,overwrite in SOURCES:
        ref=f'{COMMIT}:{path}'
        raw=subprocess.run(['git','-C',str(repo),'show',ref],check=True,capture_output=True).stdout
        tagged=('blob '+str(len(raw))+chr(0)).encode()+raw
        if hashlib.sha1(tagged).hexdigest()!=git_blob or hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError(f'Wrong committed model: {ref}')
        p=None
        parts={}
        for line in raw.decode('utf-8-sig').splitlines():
            s=line.strip()
            if s.upper().startswith('0 FILE '):
                p=key(s[7:])
                if p in parts:raise ValueError('Ambiguous MPD name: '+p)
                parts[p]=[]
            elif s.upper()=='0 NOFILE':p=None
            elif p is not None:parts[p].append(s)
        for k,lines in parts.items():
            if overwrite or k not in allp:allp[k]=lines
    return allp

P=argparse.ArgumentParser()
P.add_argument('--repo',type=Path,default=Path.cwd(),help='local Git checkout with the pinned commit and blobs')
P.add_argument('--positions',type=Path,default=Path(__file__).with_name('checked-positions.json'))
args=P.parse_args()
data=args.positions.read_bytes()
if hashlib.sha256(data).hexdigest()!='746e85bf7a8b538f7843ccf435c3b37db2491d481662680c536311bb156cda7b':
    raise ValueError('Wrong frozen position table SHA256')
rows=json.loads(data)
partdata={}
for name,part,c,M in rows:
    if name in partdata:raise ValueError('Duplicate position: '+name)
    partdata[name]={'partId':part,'xyzMm':c,'rotationMatrix':np.asarray(M,dtype=float).reshape(3,3)}
if len(partdata)!=35:raise ValueError('Expected the 35 selected immutable positions')
parts=source_parts(args.repo)

@lru_cache(None)
def native(name):
    out=[]
    for line in parts[key(name)]:
        q=line.split()
        if not q:continue
        if q[0]=='1':
            p=np.asarray(q[2:5],float);Q=np.asarray(q[5:14],float).reshape(3,3)
            out.extend(native(' '.join(q[14:]))@Q.T+p)
        elif q[0] in ('3','4'):
            x=np.asarray(q[2:],float).reshape(-1,3)
            out.append(x[:3])
            if len(x)==4:out.append(x[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)

def o(part):return .4*native(part+'.dat')
T={k:o(d['partId'])@d['rotationMatrix'].T+np.asarray(d['xyzMm']) for k,d in partdata.items()}

near=((.081,.123),(-.127,.091),(.213,.371))
solid=((2.1,.19),(-2.1,.19),(.19,2.1),(.19,-2.1),(1.55,1.55),(-1.41,1.46),(1.47,-1.52),(-1.56,-1.37))
def along_x(A,y,z):
 v=A[:,:,1:]-[y,z];a=v[:,1]-v[:,0];b=v[:,2]-v[:,0];d=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 den=np.where(abs(d)<1.e-10,1.,d)
 u=(-v[:,0,0]*b[:,1]+v[:,0,1]*b[:,0])/den;w=(-a[:,0]*v[:,0,1]+a[:,1]*v[:,0,0])/den
 keep=(abs(d)>1.e-10)&(u>1.e-6)&(w>1.e-6)&(u+w<1-1.e-6)
 return np.unique(np.round(A[keep,0,0]+u[keep]*(A[keep,1,0]-A[keep,0,0])+w[keep]*(A[keep,2,0]-A[keep,0,0]),7))
def signed_axis(Q):
 s=list(np.asarray(Q).round(7))
 return ['x','y','z'][int(np.argmax(np.abs(s)))]

def audit(male,receiver):
    d=partdata[male];Q=np.array(d['rotationMatrix']);c=np.asarray(d['xyzMm'])
    pin=(T[male]-c)@Q
    socket=(T[receiver]-c)@Q
    p0,p1=pin[:,:,0].min(),pin[:,:,0].max()
    local_near={}
    for yz in near:
      ray=along_x(socket,*yz)
      local_near[str(yz)]=[float(x) for x in ray if p0+.05<x<p1-.05]
    thick=[]
    for ij in solid:
      a=along_x(pin,*ij);b=along_x(socket,*ij)
      if d['partId']=='87083' and len(a)==3 and tuple(a[-2:])==(15.2,16.):
          # The distinct OEM disc closes the cross body before the stop flange;
          # restrict this special case to the continuous shank, not the flange.
          a=a[:2]
      if len(a)%2 or len(b)%2:continue
      for a0,a1 in zip(a[::2],a[1::2]):
       for b0,b1 in zip(b[::2],b[1::2]):
        x,y=max(a0,b0),min(a1,b1)
        if y-x>.15:
            thick.append({'offAxisOffsetsMm':list(ij),'connectorAndReceiverInteriorIntervalMm':[float(x),float(y)],
                'overlapLengthMm':round(float(y-x),7),'midPointWorldXYZmm':(np.asarray([(x+y)*.5,*ij])@Q.T+c).round(7).tolist()})
    thick.sort(key=lambda q:-q['overlapLengthMm'])
    receiver_data=partdata[receiver];Q2=np.asarray(receiver_data['rotationMatrix'])
    targetCentreInReceiver=(c-np.asarray(receiver_data['xyzMm']))@Q2
    return {'connectorPart':d['partId'],'receiverPart':receiver_data['partId'],'attemptedWorldAxis':signed_axis(Q[:,0]),
         'nearAxisMaterialInsideIntendedPinEngagementMm':local_near,
         'blockingSolidOverlapLongestLine':thick[0] if thick else None,
         'receiverNativeConnectorDesignCentreMm':np.round(targetCentreInReceiver,7).tolist()}

result={};falses=set();good=set()
def add(k,j,shouldBlock,reason):
    name=k+'/'+j
    p=audit(k,j)
    p['nativeDirectionInterpretation']=reason
    result[name]=p
    if shouldBlock:
      assert all(p['nearAxisMaterialInsideIntendedPinEngagementMm'].values()) and p['blockingSolidOverlapLongestLine'],name
      falses.add(name)
    else:
      assert not any(p['nearAxisMaterialInsideIntendedPinEngagementMm'].values()) and p['blockingSolidOverlapLongestLine'] is None,name
      good.add(name)

for s in (-1,1):
    upperDock=f'dock:{s}:88';lowerDock=f'dock:{s}:72'
    add(f'dock-pin:{s}:56',upperDock,False,'64179 actual vertical corner bore')
    add(f'dock-pin:{s}:64',upperDock,True,'64179 front straight segment bore is world Z, not Y')
    add(f'dock-pin:{s}:64',f'rail:{s}',False,'40490 rail active vertical hole confirmed; fixed outer frame is the actual blocker')
    for d0 in (upperDock,lowerDock):
        add(f'dock-gap-pin:{s}:56',d0,False,'64179 true vertical corner bore')
        add(f'dock-gap-pin:{s}:80',d0,True,'64179 outer rim near corner has a Z-directed bore, not through Y')
    for hole in (8,40):
        add(f'tower-foot:{s}:{hole}',f'foot:{s}',True,'64179 mounted on edge: the local central side hole rotates to world Y, not X')
    for hole in (40,72):
        add(f'foot-brace:{s}:{hole}',f'foot:{s}',True,'64179 mounted on edge: the longitudinal alternating port is directed along Y, not X')
    for h in (72,88):
        add(f'tower-top:{s}:{h}',f'dock:{s}:{h}',False,'64179 central horizontal port genuinely along world X')
    for d0 in (upperDock,lowerDock):
        add(f'roof-stem-study:{s}',d0,True,'64179 upright plate alternating side port is world X, not Y')
for f in (-24,-16):
    k=f'bed-sill:{f}'
    add(k,'statorSill',False,'40490 rail has genuine Y bore')
    add(k,f'bed-cross:{f}',False,'32278 rear cross beam has genuine Y bore')
assert len(falses)==18 and len(good)==16
# Same part in standard orientation, explicitly test near-axis passage over the complete body for
# the advertised perimeter positions. A point inside a large open window cannot be mistaken for a bore.
M=o('64179')
grid={}
for x,z in [*( (x,z) for x in (-16,16) for z in (-24,-16,-8,0,8,16,24) ),*( (x,z) for x in (-8,0,8) for z in (-24,24) )]:
    A=M[:, :, [1,0,2]]
    near_l=[along_x(A,x+a,z+b).tolist() for a,b in near]
    outer_l=[along_x(A,x+2.7*math.cos(t),z+2.7*math.sin(t)).tolist() for t in (.221,.81,1.65,2.27,3.37,5.03)]
    bore=(not any(near_l)) and all(outer_l)
    grid[str((x,z))]={'nearCentreYSurfacesMm':near_l,'outerWallControl':outer_l,'nativeVerticalThroughHoleAir':bore}
assert sum(v['nativeVerticalThroughHoleAir'] for v in grid.values())==8
pos={'status':'HOLD_WRONG_64179_BORE_AXES_INVALIDATE_PHYSICAL_DOCK_AND_BED_FORCE_CLAIMS',
 'sameFrozenSourcesUntouched':True,'blockedCrossingsCount':len(falses),'positiveDirectionControlsCount':len(good),
 'checkedBlockAndAirResults':result,'stock64179PerimeterTrueYRoundHoles':grid,
 'limitations':'Line overlap is not penetration depth, dry fit, safety, or stock manufacturing tolerance. Positive controls mean only correct native bore directions at those connections. Negative cases contain substantial interior overlap away from mere coincident triangles and are additional to known A, B, custody, grounding and fit problems.',
 'retained':'Old numerical snapshots, ideal centered-cube volume math and independent true-path local joints. No aggregate real force path, access/release, dynamic/loaded validation, or physical assembly.',
 'sameFrameIdeasUnverified':'Upper frame corners at +/-56 and +/-88 on Z+/-32 and Z+/-80 are the true Y directions. Swapping the moving 40490 cross rail for a suitable longer original beam might put its second lock under X88 rather than X64; moving both feet cannot be repaired by only changing a pin because the perpendicular native axis is wrong and current tower stations would have to attach through a different geometry.',
 'noHardwareChangeNoRemoteNoContinuedDesign':True}
print(json.dumps(pos,indent=2))
