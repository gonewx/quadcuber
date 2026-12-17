#!/usr/bin/env python3
"""Turn the validated R8 R-only 3706 fixture probe into original solid-keyed stations."""
import argparse, hashlib, json, sys, re
from pathlib import Path
import numpy as np

ROUTE="cd0aa6fc2fcfa7921e7eeeeb56d50d10759eecf6139a5395d25b597237c5b812"
SOURCE="ef3b96d082ec5427f6327116cad9ffd11a2fe893296e928c03cf30c6e40edc30"
CLOSED="cce6ad66c94d8c8d67ae983bab71c1733d3378caccb45aa1b741cb120d0fd402"
OFFSETS=(72.,40.,39.5,35.5,11.5,0.)
FOCUS=('paired-OEM-32056-folded-link-54','paired-OEM-32056-folded-link-50','dock-W-round-hole-7L-rail-P')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def type1(s):return [x for x in s.splitlines() if x.startswith('1 ')]
def go(repo,stock,r8,out):
 assert sha(r8/'twin_8184_r8_install_route.py')==SOURCE
 spec=r8/'evidence/twin-8184-r8-install-route.json'
 assert sha(spec)==ROUTE
 original=json.loads(spec.read_text())['critical_paths'][0]
 sys.path.insert(0,str(r8))
 import twin_8184_r8_install_route as q
 H,F,L,_=q.S.source(repo,stock)
 q.P.asset(H)
 b=(stock/Path(q.S.PATH).relative_to(q.S.STOCK)).read_bytes()
 blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
 assert blob==q.P.BLOB
 base,_=q.R5.shortened(H,q.S.pose(b,H))
 donor,feet=q.R8.adapt(base,q.R6.lower_brace(F,8.))
 # R5.read_assembly is also the original R8 single-through shaft export entry.
 model=q.R5.read_assembly(H,F,donor,feet,48.8)
 out.mkdir(parents=True,exist_ok=True)
 reference=out/'r8-r-all-closed-local-reference.mpd'
 H.mpd(model,reference)
 assert sha(reference)==CLOSED,('frozen single-R anchor differs',sha(reference))
 refs={n['id']:n for n in model}
 assert len(refs)==len(model)==456
 K=q.R8.OEM_NEW; FULL='R:'+K; omitted='actual-original-eye-half-bush-58'
 old={n[0]:n for n in q.S.direct(donor,H,104.,90.)}
 static=[p[:3] for p in F.fixture(48.8) if p[0] not in q.R4.REPLACED_ONLY]
 feet0={s['id']:q.P.pack(s,H) for s in feet}
 source_moving=old[K]
 stock_focus=[feet0[k] if k in feet0 else old[k][:3] for k in FOCUS]
 assert set(original['new_parts_added_after'])=={omitted} and original['component']==K
 actual_static=static+[p for k,p in feet0.items() if k!=omitted]+[p[:3] for k,p in old.items() if k!=K]
 assert len(actual_static)==454
 expect={i if i not in old else 'R:'+i:(j,t) for i,j,t in actual_static}
 guard={i:refs[i] for i in set(refs)-{FULL,omitted}}
 assert expect.keys()==guard.keys()
 for k,(pn,t) in expect.items():
  assert refs[k]['part']==pn and np.allclose(H.N.mesh(refs[k]),t,atol=1e-7,rtol=0),k
 assert np.allclose(H.N.mesh(refs[FULL]),source_moving[2],atol=1e-7,rtol=0)
 body=q.R8.verified_bores(H,L,old.values(),q.P.cross_all([source_moving[:3]],[p[:3] for k,p in old.items() if k!=K],H))
 allowed={r['body'] for r in body}|{'dock-side-cross-spacer-rear-P-lower','paired-OEM-32056-folded-link-50','paired-OEM-32056-folded-link-54'}
 ys=lambda t:list(map(float,(t[...,1].min(),t[...,1].max())))
 focus={x[0]:ys(x[2]) for x in stock_focus}
 assert list(focus.values())==[[52.,56.],[48.,52.],[20.,28.]]
 boxes=np.array([[t.min((0,1)),t.max((0,1))] for _,_,t in actual_static])
 points=[];poses=[];assetless=[]
 for y in np.linspace(72.,0.,145):
  situ=source_moving[2]+[0.,y,0.]
  low,hi=situ.min((0,1)),situ.max((0,1)); crossing=[];named=[]
  for j in np.flatnonzero(np.all(boxes[:,0]<hi,axis=1)&np.all(boxes[:,1]>low,axis=1)):
   peer=actual_static[j]
   w=H.first([(K,'3706.dat',situ)],[peer])
   if not w:continue
   p=np.array(w['point_native_mm'])
   if q.R4.type_pair(w) or (peer[0] in allowed and np.linalg.norm(p[[0,2]]-[96.,-24.])<=2.41):
    named.append(peer[0]);continue
   crossing.append(w)
  extent=ys(situ);dist={k:extent[0]-v[1] for k,v in focus.items()}
  row=dict(distanceFromSeatPositiveY_mm=float(y),movingSolidYBounds_mm=extent,clearEndpointPlaneSignedGap_mm=dist,
       observedNamedStrictStockCrossings=named,unmatchedStrict=crossing)
  points.append(row)
  if y not in OFFSETS:continue
  target=out/('r8-R-3706-feed-'+str(y).replace('.','p')+'.mpd')
  rows=[(dict(n,xyz_mm=(np.array(n['xyz_mm'])+[0.,y,0.]).tolist()) if n['id']==FULL else n) for n in model if n['id']!=omitted]
  assert len(rows)==455 and all(n['id']!=omitted for n in rows)
  H.mpd(rows,target)
  mpd=target.read_text()
  unchanged={n['id']:n for n in rows if n['id']!=FULL}
  assert unchanged==guard
  rooted=mpd.split('\n0 FILE ',maxsplit=1)[0]
  name='r8-r-3706-feed-'+str(y).replace('.','p')+'.ldr'
  assetless.append(rooted.replace('0 FILE axial-core.ldr','0 FILE '+name,1)+'\n0 NOFILE\n')
  poses.append(dict(**row,sourceMPD=target.name,rawNativeMPDSHA256=sha(target),
         identicalFixedInstances=454,instances=455,nativeSceneRoot='axial-core.ldr',referenceOnlyRoot=name))
 actual_blocked=[dict(offset_mm=p['distanceFromSeatPositiveY_mm'],new_strict=p['unmatchedStrict'])
                 for p in points if p['unmatchedStrict']]
 assert actual_blocked==original['blocked']==[]
 ref=reference.read_text()
 final=out/poses[-1]['sourceMPD']
 # At the true seat only the future Y58 half bush is absent; every other
 # audited top-level row is the frozen fully seated R-only reference.
 a=type1(ref.split('\n0 FILE ',1)[0]);z=type1(final.read_text().split('\n0 FILE ',1)[0])
 assert len(a)==456 and len(z)==455
 assert len([i for i in range(len(a)) if a[:i]+a[i+1:]==z])==1
 root_rows=[type1(x) for x in assetless]
 axis_i=next(i for i in range(455) if len({x[i] for x in root_rows})>1)
 assert all(root_rows[j][:axis_i]+root_rows[j][axis_i+1:]==root_rows[0][:axis_i]+root_rows[0][axis_i+1:] for j in range(6))
 result=dict(schema='quadcuber.R8-R.single-through-feed/v1',readOnlyCAD=True,fixtureOnlyR=True,
  sourceRouteSHA256=ROUTE,originalSourceSHA256=SOURCE,closedAnchorSHA256=CLOSED,
  exactAuditedSceneFixedStockParts=454,instanceCountPerFrame=455,doNotMixWithFourWing912PartNativeModel=True,
  originalDonorGitBlob=blob,frozenTrayDrop_mm=48.8,trueOEMMovingPart='3706.dat',trueMovingInstance=FULL,omittedFutureHalfBush=omitted,
  auditSampleCount=145,positiveYIsApproachSide=True,coordinatesNote='native LDraw-based mm with +Y down; remaining offset decreases toward seating',
  measuredForce=False,verifiedPhysicalPlacement=False,loaded=False,continuous=False,mechanicalCommands=False,noInstallingY58ContinuingClaim=True,
  auditedStockPartYExtents_mm=focus,allSamples=points,stationKeys=poses,rootAxisType1RowIndex=axis_i)
 (out/'r8-R-3706-6-assetless-references.mpd').write_text(''.join(assetless))
 (out/'r8-R-3706-six-stations.json').write_text(json.dumps(result,indent=2)+'\n')
 print('Original R-wing anchor byte-identical; 145 native samples rechecked; six selected geometry sources, 454 unchanged plus one shaft.')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('repo','stock','r8','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args()
 go(a.repo,a.stock,a.r8.resolve(),a.out)
