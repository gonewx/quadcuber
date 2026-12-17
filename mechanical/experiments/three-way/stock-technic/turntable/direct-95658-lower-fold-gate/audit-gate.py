#!/usr/bin/env python3
"""Nominal stock 35 gate: geometric clearance and bounded escape regressions, not assembly approval."""
import argparse,sys,itertools,math,json,hashlib
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--repo',type=Path,default=Path.cwd())
parser.add_argument('--ldr',choices=['closed','open'])
args=parser.parse_args()
import repo_native as m
from repo_native import o,rot,apply,bounds,fast_test as _narrow,local_stop_only,np
m.load_repo(args.repo.resolve())
LARGE_BODY=o('99550c01')
source=Path(__file__).with_name('base19-positions.json').read_bytes()
assert hashlib.sha256(source).hexdigest()=='77ad432068b49090ff76e94359b45319a8dda65ba14d2fb2f721ebd0347b0818'
b=json.loads(source)
old={n:apply(o(v['partId']),np.asarray(v['rotationMatrix']),v['xyzMm']) for n,v in b.items()}
J={}; pos={}; expected=set()
def pair(a,b):return tuple(sorted((a,b)))
def add(key,p,Q,c):
    J[key]=apply((m.o if p=='15100' else o)(p),Q,c)
    pos[key]={'partId':p,'xyzMm':c,'rotationMatrix':np.asarray(Q).round(9).tolist()}
P=np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
for z in (-8,8):
    beam=f'beam:{z}'
    add(beam,'40490',rot('y',90),[0,32,z])
    for x in (-16,16):
        pin=f'root:{x}:{z}'
        add(pin,'2780',rot('z',90),[x,36,z])
        expected.update((pair(pin,'topFrame'),pair(pin,beam)))
for s in (-1,1):
    x=32*s;a=f'axle:{s}'
    add(a,'55013',rot('y',-90),[x,40,0])
    for z in (-8,8):
        h=f'hinge:{s}:{z}'
        add(h,'15100',P,[x,40,z])
        expected.update((pair(h,f'beam:{z}'),pair(a,h)))
    for z in (-16,16):
        d=f'door:{s}:{z}'
        add(d,'60483',rot('x',-90),[x,40,z])
        expected.add(pair(a,d))
assert len(pos)==16 and len(b)==19

def poses(angle):
    R={k:v.copy() for k,v in {**b,**pos}.items()}
    for s in (-1,1):
        for k in (f'axle:{s}',f'door:{s}:-16',f'door:{s}:16'):
            Q=rot('z',-s*angle)@np.asarray(R[k]['rotationMatrix'])
            R[k]={**R[k],'rotationMatrix':Q.round(9).tolist()}
    return R

if args.ldr:
    print('0 Native 35 lower-layer outward gate: '+args.ldr+' / HOLD; no cube, physical release, assembly or motor approval.')
    for n,v in poses(0 if args.ldr=='closed' else 90).items():
        a=[*(np.asarray(v['xyzMm'])/.4),*np.asarray(v['rotationMatrix']).ravel()]
        print('0',n)
        print('1',('16' if n=='nativeMotor' else '4' if n.startswith('door') else '71'),
            *[format(x,'.8g') if abs(x)>1e-9 else '0' for x in a],v['partId']+'.dat')
    sys.exit(0)

all_parts={**old,**J}; unexpected={}; native_fit={}
def raw_bounds(t):return t.min((0,1)),t.max((0,1))
box={id(t):raw_bounds(t) for t in all_parts.values()}
def fast_test(A,B):
    L,H=box[id(A)] if id(A) in box else raw_bounds(A)
    l,h=box[id(B)] if id(B) in box else raw_bounds(B)
    if ((L-h)>=-1.e-7).any() or ((l-H)>=-1.e-7).any():return None
    return _narrow(A,B)
for a,b1 in itertools.combinations(all_parts,2):
    if (a not in J and b1 not in J):continue
    if (w:=fast_test(all_parts[a],all_parts[b1])) is not None:
        (native_fit if pair(a,b1) in expected else unexpected)['/'.join(pair(a,b1))]=w

def roots(side):
    shifts={'hinge':[0,28,0],'beam':[0,16,0]}
    out={}
    for k in [f'hinge:{side}:-8',f'hinge:{side}:8']+[f'beam:{z}' for z in (-8,8)]:
        step=shifts[k.split(':')[0]]
        # Remove all future gate parts. For each true mounted root, exclude only its intended snap mate(s).
        other={**old,**({n:t for n,t in J.items() if n.startswith('beam:')} if k.startswith('hinge:') else {})}
        first={}
        for i in range(65):
            d=np.asarray(step)*(64-i)/64
            for n,p in other.items():
                if n in first or pair(k,n) in expected:continue
                if (w:=fast_test(J[k]+d,p)) is not None:
                    first[n]={'remainingDelta':d.round(8).tolist(),'xyzMm':w}
        out[k]={'upwardEntrySampleCount':65,'excludesOwnSnapMate':True,'unintendedHard':first}
    return out

opening={};pull={}; doors={k:q for k,q in J.items() if k.startswith('door:')};maxR=0.
for s in (-1,1):
    u=np.asarray([s*32.,40.,0.]);a=f'axle:{s}'
    D={k:q for k,q in doors.items() if k.startswith(f'door:{s}:')}; M={**D,a:J[a]}
    first={}; fixed={k:q for k,q in all_parts.items() if k not in M}
    rr=max(np.max(np.linalg.norm((q-u)[:,:,:2],axis=2)) for q in D.values());maxR=max(maxR,rr)
    xmin=100.
    for j in range(361):
        ang=-s*j*.25
        Q=rot('z',ang)
        for k,q in M.items():
            v=apply(q-u,Q,u)
            if k in D:xmin=min(xmin,float((s*v[:,:,0]).min()))
            for n,p in fixed.items():
                label='/'.join(pair(k,n))
                if label in first or pair(k,n) in expected:continue
                if (w:=fast_test(v,p)) is not None:first[label]={'firstStepSignedDeg':ang,'xyzMm':w}
    opening[str(s)]={'signedActualOpeningEndDeg':-s*90,'sampleCount':361,'newNonmatingPairFirst':first,
      'sideMinSampledAbsXmm':round(xmin,8),
      'sideMinConservativeHalfStepAbsXmm':round(xmin-rr*math.radians(.125),8),
      'maxGateVertexRadiusAboutHingeMm':round(rr,8)}
    A=J[a]
    shoulder=apply(local_stop_only(o('55013')),rot('y',-90),u)
    local_f={k:q for k,q in fixed.items() if not k.startswith(f'door:{s}:')}
    # Opposite-end loading and removal: rigid crosses and actual shoulder against actual gate/eyes.
    # Keep gates and their mounts in closed position to disprove retention even before release is required.
    pull[str(s)]={}
    for dsign in (-1,1):
        has={}; hshoulder={}
        for j in range(257):
            d=dsign*j*.25
            off=np.array([0,0,d])
            for k,q in {**local_f,**D}.items():
                if k not in has and (h:=fast_test(A+off,q)) is not None:
                    has[k]={'travelMm':d,'xyzMm':h}
                if k not in hshoulder and (h:=fast_test(shoulder+off,q)) is not None:
                    hshoulder[k]={'travelMm':d,'xyzMm':h}
        pull[str(s)][str(dsign)]={'sampleCount':257,'fullAxleFirstPairs':has,'nativeRadialShoulderFirstPairs':hshoulder,
           'tailClearsEntireNearbyLinkageByEndPlus64':bool(dsign==1 and A[:,:,2].min()+64>max(q[:,:,2].max() for q in {**D,**{k:q for k,q in local_f.items() if k.startswith(f'hinge:{s}:')}}.values()))}

def inner(msh,low,high,DX=0,DZ=0,angle=0):
    # Clipping a *triangle* into an axis-aligned prism in ideal cube coordinates gives a narrow-phase witness.
    # Returns a non-boundary material point; strict collision without a clipped polygon can still be missed
    # by the overall mesh nature (no real cubie geometry, no exact arithmetic).
    Q=rot('y',angle)
    T=(msh-[DX,0,DZ])@Q
    lo=np.asarray([-28.,low,-28.])+1e-6; hi=np.asarray([28.,high,28.])-1e-6
    pick=((T.max(1)>lo)&(T.min(1)<hi)).all(1)
    for tri in T[pick]:
        poly=list(tri)
        for ax in range(3):
            for sg,L in ((1,lo[ax]),(-1,hi[ax])):
                if not len(poly):break
                out=[]
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    da=sg*(a[ax]-L); db=sg*(b[ax]-L)
                    if da>=0:out.append(a)
                    if (da>=0)!=(db>=0):out.append(a+(b-a)*da/(da-db))
                poly=out
        if len(poly)>=3:
            return (np.mean(poly,axis=0)@Q.T+[DX,0,DZ]).round(8).tolist()
    return None

D0=44.+56/3
touch={}
for sign in (-1,1):
    first={}
    for j in range(1001):
        psi=sign*j*.02
        for k,q in doors.items():
            if k not in first and (w:=inner(q,44.,D0,angle=psi)) is not None:
                s=int(k.split(':')[1]);lever=w[1]-40
                first[k]={'firstSampleDeg':round(psi,8),'clippedWorldXYZmm':w,
                  'normalLeverArmMmAboutItsZAxis':round(lever,8),'outwardLoadMomentPer1N_Nmm':round(-s*lever,8),
                  'openingAngleSign':-s}
        if len(first)==len(doors):break
    touch[str(sign)]=first

xclear={k:v for k,v in {**old,**J}.items() if v[:,:,1].max()>44+1e-8}
wander={}
for z in (-64.,-28.,0.,28.,64.):
    wander[str(z)]={k:w for k,v in xclear.items() if (w:=inner(v,44.,100.,DZ=z))}
assert not any(wander.values()) # Point along free longitudinal slide, no claim to continued vertical support.

# If the fixed A link were pinned at the protruding +Z shaft tip, B changes the *same keyed point*.
# This is a lower-level compatibility observation, not a simulation of a fitted A such link.
x,z=32.,32.; pstar=np.asarray([x,40.,z])
A={str(ang):round(float(np.linalg.norm(pstar@rot('y',ang).T-pstar)),8) for ang in (-180,-90,0,90,180)}
motor=b['nativeMotor']
fixed_upper=max(float(apply(LARGE_BODY,np.asarray(motor['rotationMatrix']),motor['xyzMm'])[:,:,1].max()),
                *[float(old[k][:,:,1].max()) for k in old if k.startswith('ear:') or k=='statorSill'])
lower_added=min(float(v[:,:,1].min()) for v in J.values())
result={
 'status':'HOLD_OPENS_OUTWARD_NOMINALLY_BUT_AXLES_ESCAPE_AND_TURN_REACTION_OPENS_THE_DOORS',
 'inputs':'native 19 only + 16 exactly; no 33/45/600; no physical releases or modifications',
 'placedNativeRoots':len(all_parts),'closedLayoutSource':poses(0),
 'strictUnintendedClosedPairFirst':unexpected,'namedRigidMatingPairsWithCrossingsNotSnapEvidence':native_fit,
 'mountApproachIndependentBeforeAxle':{**roots(-1),**{k:v for k,v in roots(1).items() if k.startswith('hinge:')}},
 'hingeActuationSweep':opening,'closedUnretainedAxleSlide':pull,
 'lowestGatePartYmm':min(float(q[:,:,1].min()) for q in doors.values()),
 'closedHighestGatePartYmm':max(float(q[:,:,1].max()) for q in doors.values()),
 'wholeOutwardSweepHighestGateBoundFromTrueVerticesMm':round(40.+maxR,8),
 'idealDLayerBottomAndDMSeamYmm':[44.,D0],
 'analyticGateVerticalGapToNominalDMSeamWholeStrokeMm':round(D0-(40.+maxR),8),
 'addedAllPartsMinYAndOldFixedMaxY_GapOnlyForNewPartsMm':[lower_added,fixed_upper,lower_added-fixed_upper],
 'idealDNominalRelativeYawFirstFlankSamples_NoLoadCapacity':touch,
 'idealCubeZTranslationSampleWitnessNoShapeStopAndNotSupport':wander,
 'zeroYawLongitudinalEscapeReason':'Any material above cup support slab lies beyond X=28 mm at seated centered pose; rotating phase lock in X is not Z custody.',
 'nonRotatingAIfPermanentlyAttachedToExamplePointRotatingWithB':{'worldPointAtIndex0mm':pstar.tolist(),'tipMovesByBSelectionMm':A,'actualADriveOrDetentNotPresent':True},
 'gatesNeverReplaceTheContinuousOriginalY44Floor': True,
 'physicalRuntimeAndPoweredSetupApproved':False}
assert all(not s['newNonmatingPairFirst'] for s in opening.values())
assert all(not p['1']['fullAxleFirstPairs'] and p['1']['tailClearsEntireNearbyLinkageByEndPlus64'] for p in pull.values())
assert all(p['-1']['nativeRadialShoulderFirstPairs'] for p in pull.values())
assert all(not r or all(v['outwardLoadMomentPer1N_Nmm']*v['openingAngleSign']>0 for v in r.values()) for r in touch.values())
print(json.dumps(result,indent=2))
