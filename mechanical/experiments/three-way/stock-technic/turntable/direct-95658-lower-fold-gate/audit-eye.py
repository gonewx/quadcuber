#!/usr/bin/env python3
"""Unmask the circular-eye pairs from the exactly frozen 35-piece gate."""
import argparse,hashlib,json,math,sys
from pathlib import Path
P=argparse.ArgumentParser()
P.add_argument('--repo',type=Path,default=Path.cwd())
r=P.parse_args().repo.resolve()
src=Path(__file__).with_name('gate-frozen.json').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3c6be49070ed377a73c284fb4e39dd2ac9022d4d7c6895e8d2863a0d5ef8a223'
data=json.loads(src)
import repo_native as m
from repo_native import o,rot,apply,fast_test,np
m.load_repo(r)
items=data['closedLayoutSource']
def item(k):
 d=items[k]
 return apply((m.o if d['partId']=='15100' else o)(d['partId']),np.asarray(d['rotationMatrix']),d['xyzMm'])
sourceHole='1 16 0 -8 0 6 0 0 0 16 0 0 0 6 4-4cyli.dat'
assert sourceHole in m.PARTS['connhole.dat']
rows=[np.asarray(l.split()[2:],float).reshape(-1,3) for l in m.PARTS['4-4cyli.dat'] if l.startswith(('3 ','4 '))]
verts=np.vstack(rows)
angles=np.unique(np.round(np.mod(np.arctan2(verts[:,2],verts[:,0]),2*np.pi),4)%6.2832)
assert len(angles)==16
D={}
for side in (-1,1):
 U=np.array([side*32.,40.,0.]);A=item(f'axle:{side}')
 eyes={z:item(f'hinge:{side}:{z}') for z in (-8,8)}
 lips={z:item(f'door:{side}:{z}') for z in (-16,16)}
 D[str(side)]={}
 rel=A-U
 radius=np.linalg.norm(rel[:,:,:2],axis=2)
 spanning_eyes=(A[:,:,2].min(1)<-8)&(A[:,:,2].max(1)>8)
 assert abs(radius[spanning_eyes].max()-2.4)<1e-9
 for a in (-.25,-.1,-.001,0.,.001,.1,.25):
  T=apply(rel,rot('z',a),U)
  E={str(z):fast_test(T,H) for z,H in eyes.items()}
  K={str(z):fast_test(T,H) for z,H in lips.items()}
  D[str(side)][str(a)]={'stationaryEyes':E,'separatelyFixedKeyedDoorFlanks':K}
  if a==0:assert not any(E.values())
  if abs(a)>=.1:assert all(E.values()) and all(K.values())
n=2.4*math.cos(math.pi/len(angles))
print(json.dumps({'sourceGateSha256':hashlib.sha256(src).hexdigest(),'geometry':'No change to either 35-root pose',
 'reportedAnglesAreFiniteProbesNotTrueContactThreshold':True,
 'rigidTriangulatedWitnesses':D,
 'nativeComparison':{'bearingNominalCylinderRadiusMm':2.4,'localCrossAxleRadiusInsideEyeSpanMm':2.4,
     'nativeRegularFacetCount':len(angles),'polygonIdealApothemMm':round(n,8),
     'facetSagittaMmNotAMeasuredTolerance':round(2.4-n,8),'idealRoundNominalFitRadialSlackMm':0.},
 'status':'HOLD_NO_POSITIVE_BEARING_ROTATION_CLEARANCE_MODEL_ONLY; no physical interference claim'},indent=2))
