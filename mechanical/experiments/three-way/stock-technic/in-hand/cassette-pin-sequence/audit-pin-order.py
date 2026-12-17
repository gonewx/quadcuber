#!/usr/bin/env python3
"""Audit a concrete same-Palm four-pin order, plus all order permutations via actual pair exclusions."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,sys,tempfile

H=Path(__file__).resolve().parent
FIRST_SHA='26d2bb1c4449f8ace6dba345ac7b84cb5d2240e5990553fe43f8bc2c81b4c74a'
FIRST_NUMBERS='1c1adbde82eef4a1f7836d3c72bc8e199e4d00690672c39dd630a512bc0d0fcb'
IDS=('carrier/lower lock -1','carrier/lower lock 1','carrier/upper lock -1','carrier/upper lock 1')
OBSERVE=r'''
 import itertools
 bank={p['id']:p for p in carrier}
 order=['carrier/lower lock -1','carrier/lower lock 1','carrier/upper lock -1','carrier/upper lock 1']
 assert set(bank)==set(order) and len(bank)==4 and len(pool)==222
 planned=[]
 pair_bounds=[]
 for key,p in bank.items():
  side=int(np.sign(p['bbox'].mean(0)[0]));far=A.translated(p,[20.*side,0.,0.])['bbox']
  sweep=np.array([np.minimum(p['bbox'][0],far[0]),np.maximum(p['bbox'][1],far[1])])
  for seen,prior_pin in bank.items():
   if seen==key:continue
   bb=prior_pin['bbox']
   sd=np.maximum(sweep[0]-bb[1],bb[0]-sweep[1])
   a=int(np.argmax(sd))
   assert sd[a]>1.e-8
   pair_bounds.append(dict(feedingID=key,stationaryOtherPinID=seen,bestSeparationAxis="XYZ"[a],
                           separationBound_mm=round(float(sd[a]),7),sweptPinBoundsWorld_mm=A.coords(sweep),
                           otherPinSeatedBoundsWorld_mm=A.coords(bb)))
 assert len(pair_bounds)==12
 seat=[]
 for i,key in enumerate(order):
  pin=bank[key]
  s=int(np.sign(pin['bbox'].mean(0)[0]));last_added=[bank[k] for k in seat]
  # No simulator-produced frame is exported. Physically honest predecessor
  # is distinct from this strict fixed-pose nominal material check.
  obstacles=pool+last_added
  assert len({x['id'] for x in obstacles})==222+i
  r0=next(v['axial_install_samples'] for v in insert if v['id']==key)
  offsets=sorted(set(np.linspace(0.,20.,81).tolist()+[x['extra_outboard_X_mm'] for x in r0]),reverse=True)
  rows=[]
  for delta in offsets:
   trial=A.translated(pin,[s*delta,0.,0.])
   q=query(trial,obstacles)
   strictlyPrior=[x for x in q['named_molded_socket_fit_only']+q['new_strict_native_crossings'] if x['b'] in seat]
   assert not strictlyPrior
   rows.append(dict(extraOutboardX_mm=float(delta),**q))
  identified={r['extraOutboardX_mm']:r for r in rows}
  equals=all(identified[r['extra_outboard_X_mm']]==dict(extraOutboardX_mm=r['extra_outboard_X_mm'],
      **{k:v for k,v in r.items() if k!='extra_outboard_X_mm'}) for r in r0)
  assert equals and not any(q['new_strict_native_crossings'] for q in rows)
  center=np.array(rpose(pin)['position_mm'])
  planned.append(dict(oneBasedStep=i+1,actingPinID=key,stockPartID=pin['part'],signedXApproachSide=s,
      sourceCenterAtEntry_mm=A.coords(center+[20.*s,0.,0.]),originalSeatCenter_mm=A.coords(center),
      originalSeatMatrix=rpose(pin)['matrix'],originalCADFixedObjects=222,nativePoseAwareOfAlreadyInstalledPins=len(seat),
      originalClosedReferenceNotUsedAsStartingState=True,nativeObstaclesAtStep=len(obstacles),
      visibleInstanceCountBefore=35+i,visibleInstanceCountAfter=36+i,
      actuallyHeldFixedAtOriginalPositionsPriorPinIDs=list(seat),sameAsOriginalNineAnchorsWhenOtherThreePresent=equals,
      finalTrueNominalMates=[q['b'] for q in rows[-1]['named_molded_socket_fit_only']],
      axialProbeCount=len(rows),meshSamples=rows,viewPoseKey=None))
  seat.append(key)
 assert [r['nativeObstaclesAtStep'] for r in planned]==[222,223,224,225]
 assert [r['visibleInstanceCountBefore'] for r in planned]==[35,36,37,38]
 assert [r['nativePoseAwareOfAlreadyInstalledPins'] for r in planned]==[0,1,2,3]
 subset_cases=[]
 for perm in itertools.permutations(sorted(bank)):
  steps=[]
  for j,key in enumerate(perm):
   earlier=list(perm[:j])
   same_geometry=all(any(q['feedingID']==key and q['stationaryOtherPinID']==b and q['separationBound_mm']>0
                           for q in pair_bounds) for b in earlier)
   assert same_geometry
   steps.append(dict(key=key,priorSeatedPinIDs=earlier,unrelatedPinPairsContinuouslyExcluded=same_geometry,
     reuseNumericalBasePath=True,strictInsertionRealWorldVerified=False))
  subset_cases.append(dict(order=list(perm),perStep=steps,classification='same fixed-geometry nominal mesh diagnostics only'))
 assert len(subset_cases)==24
 # Deliberate wrong-route controls; do not whitelist an off-axis overlap just
 # because two parts have a legitimate mating pair in the exact aligned pose.
 k=bank[order[0]]
 wrong_side=[]
 for delta in [20.,16.,12.,8.,4.,1.,0.]:
  probe=A.translated(k,[delta,0.,0.]) # opposite of correct sign on the left
  r=query(probe,pool)
  wrong_side.append(dict(wrongInboundSideFromPositiveX_delta_mm=delta,**r))
 assert any(g['new_strict_native_crossings'] for g in wrong_side[:-1])
 wrong_center=[]
 for delta in [20.,12.,8.,4.,1.,0.]:
  probe=A.translated(k,[-delta,4.4,0.])
  hits=A.collect(C,probe,pool)
  wrong_center.append(dict(yOffsetFromTrueHole_mm=4.4,remainingOutboardX_mm=delta,
        anyStrictContactNoNominalMatingExemptions=hits))
 assert any(g['anyStrictContactNoNominalMatingExemptions'] for g in wrong_center)
 listing={ 'status':'HOLD_NOMINAL_FOUR_INDEPENDENT_CARRIER_PATHS_PHYSICAL_CAPTURE_UNVERIFIED',
   'same222StationaryActualPartGeometry':True,'originalVisible35RootSHA256':aa,'originalLiteralOrderIndependentSeatFinal39IsNotAFrame':True,
   'selectedConcreteNominalOrder':order,'concreteRouteChecks':planned,
   'directedRigidPinToOtherPinContinuousAABBProofs':pair_bounds,
   'enumerationsUnderFixedFixtureOnly':subset_cases,
   'continuousExclusionAppliesOnlyBetweenThisMovingPinAndOtherAlreadySeatedPins':True,
   'noProofForSimultaneousMovingPins':True,
   'contactSignsUnderActualMaterialForceOrPinLockUnknown':True,'othersFixedNotObservedPhysically':True,
   'didNotMoveBaseTrayOrCube':True,'allowHardware':False,'allowU':False,'phaseCommits':0,
   'wrongOutsideDirection':wrong_side,'wrongHoleAxis':wrong_center,
   'candidateFutureExportKeys':[None,None,None,None],
   'guardOnlyOneExactPinAtATimeBeforeExpansion':'Current anchored 35 type1 rows and only explicitly confirmed earlier stock pins remain; next pose and stroke must be supplied by the true retained assembly.',
   'numericNoGeometryAssets':True,'newFrameCount':0}
 pathlib.Path(os.environ['QC_CASSETTE_ORDER_EVIDENCE']).write_text(json.dumps(listing,indent=2)+'\n')
'''

def sha(b):return hashlib.sha256(b).hexdigest()

def main(a):
    if a.output.exists():raise ValueError('refusing to overwrite the proof')
    first=a.first_harness.resolve()
    if sha(first.read_bytes())!=FIRST_SHA:raise ValueError('different frozen first-pin observation script')
    s=importlib.util.spec_from_file_location('same_cassette_first_pin',first)
    f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
    with tempfile.TemporaryDirectory(prefix='qc-pin-order-ref-') as t:
        tmp=Path(t);os.environ['QC_CASSETTE_ORDER_EVIDENCE']=str(tmp/'quantities.json')
        f.OBSERVE+=OBSERVE
        f.ready_source(a.root.resolve(),a.zip.resolve(),a.approach.resolve(),tmp/'base-first.json',a.source_repo)
        if sha((tmp/'base-first.json').read_bytes())!=FIRST_NUMBERS:
            raise ValueError('new audit would disturb immutable first-pin evidence')
        data=json.loads((tmp/'quantities.json').read_bytes())
        assert data['selectedConcreteNominalOrder']==list(IDS)
        assert len(data['concreteRouteChecks'])==4 and sum(v['axialProbeCount'] for v in data['concreteRouteChecks'])==328
        assert len(data['enumerationsUnderFixedFixtureOnly'])==24 and data['newFrameCount']==0
        data.update(sameSourceArchiveSHA256=f.ZIP,sameC5835dCacheSHA256=f.CACHE,sameOriginalTrialSHA256=f.TRIAL,
                 sameFrozenOriginalThreeVisualsSHA256=f.VISUAL,sameOriginalFirstPinNumericSHA256=FIRST_NUMBERS,
                 generalAssemblyClaim=False)
        with a.output.open('x') as p:json.dump(data,p,indent=2,ensure_ascii=False);p.write('\n')
    best=min(q['separationBound_mm'] for q in data['directedRigidPinToOtherPinContinuousAABBProofs'])
    print('All four actual meshes independently sampled in one concrete predecessor order (222/223/224/225 retained parts, 328 nominal samples).')
    print(f'12 directed continuous pair exclusions, minimum {best:g} mm, allowed reusing the frozen numerical paths for 24 permutations.')
    print('Wrong side and off-axis actual mesh refusals recorded; named molded contacts remain a physical gate. No frames or load verified.')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--first-harness',type=Path,default=H/'audit-first-pin.py')
    for k in ('root','zip','approach','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument("--source-repo",type=Path,help="real Git checkout for verifying the prepared archive")
    main(p.parse_args())
