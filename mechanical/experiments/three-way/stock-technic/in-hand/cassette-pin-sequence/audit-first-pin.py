#!/usr/bin/env python3
"""Diagnostic only: first genuine 3673 insertion hypothesis from frozen 35-piece view; no new view."""
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess,sys,tempfile
from zipfile import ZipFile

ZIP='4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9'
GIT_BLOB='0fa488b1adaef66605a0056adb7aa911851c6b32'
CACHE='26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063'
TRIAL='3c35c2e88dc929d8d7bc8a86552f1a089ec3afbcd0333a0cce74fa4eec376f64'
GOLD='af68752cfaa5923f79dfbc67524715e45ab60038a8830465a6322cb92627f7e7'
VISUAL='d733513d043fa84b3b9ca9e1cca2c3738a32149a9fe1e20848e5b969fdc99c66'
APPROACH='c6a786767581e586ea9638d7480c95846cfdc17af4d56809512c9adda6c204c8'
C5835D='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
MEMBER=('roof-cassette/cassette-trial.py','roof-cassette/ear-native.cjs','roof-cassette/cassette-native.cjs',
        'roof-cassette/cassette-trial.json','roof-cassette/cassette-three-local-poses.mpd','roof-cassette/true-32526.json',
        'dock/stock-endpoint-audit.py','oem-dog-closure/true-dog-mesh.json')
MARKER=" return ({'status':'HOLD_GEOMETRY_MOUNT_AND_TWO_STOPS_CANDIDATE_NOT_DYNAMIC_DRIVE'"

# Inject observation only after original builds the identical assembly and visual roots.
# Source-authored signed X intrusion remains named local contact; no ability/force is promoted.
OBSERVE=r''' import os
 target=next(p for p in carrier if p['id']=="carrier/lower lock -1")
 ear=next(p for p in mounts if p['id']=="open side ear -1")
 wall=next(p for p in unit if p['id']=="unchanged vertical 5L wall -1")
 pool=O+mounts+foot+unit
 assert len(pool)==len({p['id'] for p in pool})==222
 assert not any(p['id'].startswith("carrier/") for p in pool)
 assert [p['id'] for p in pool if p['id'].startswith("fixed-foot/")]==[p['id'] for p in foot]
 assert target['part']=="3673.dat" and ear['part']=="32526.dat" and wall['part']=="32316.dat"
 rpose=lambda p:p["authored_native_pose_world_RH_Y_UP_mm"]
 assert rpose(target)['position_mm']==[-28.,88.,0.]
 pin_path=lambda t:A.translated(target,[-float(t),0.,0.])
 tip0=target['bbox'];tip20=pin_path(20)['bbox']
 world=np.array([np.minimum(tip0[0],tip20[0]),np.maximum(tip0[1],tip20[1])])
 candidate=[]
 separation=[]
 for p in pool:
  P=p['bbox'];gap=float(np.maximum(world[0]-P[1],P[0]-world[1]).max())
  if gap<=1.e-8:candidate.append(p)
  else:separation.append((gap,p['id']))
 original=next(r['axial_install_samples'] for r in insert if r['id']==target['id'])
 points=sorted(set(np.linspace(0.,20.,81).tolist()+[s['extra_outboard_X_mm'] for s in original]),reverse=True)
 trial=[]
 for t in points:
  detached=pin_path(t)
  rr=query(detached,pool)
  trial.append(dict(extraOutboardX_mm=t,**rr))
 common={s['extraOutboardX_mm']:s for s in trial}
 same=all(common[r['extra_outboard_X_mm']]==dict(extraOutboardX_mm=r['extra_outboard_X_mm'],
      **{k:v for k,v in r.items() if k!='extra_outboard_X_mm'}) for r in original)
 # Line along global X; inspect the native open bores and off-hole material.
 # A line whose projected YZ point misses every triangle is open in this ideal
 # mesh. Neighboring hits verify an actual wall, not empty modeling space.
 def axial_hits(p,y,z):
  tri=p['mesh']
  v=tri[:,0,1:];u=tri[:,1,1:]-v;w=tri[:,2,1:]-v
  d=u[:,0]*w[:,1]-u[:,1]*w[:,0];ok=np.abs(d)>1.e-12
  t=np.array([y,z])-v
  c=np.divide(t[:,0]*w[:,1]-t[:,1]*w[:,0],d,out=np.full(len(d),np.nan),where=ok)
  k=np.divide(u[:,0]*t[:,1]-u[:,1]*t[:,0],d,out=np.full(len(d),np.nan),where=ok)
  hit=ok&(c>1.e-8)&(k>1.e-8)&(c+k<1.-1.e-8)
  q=tri[:,0,0]+c*(tri[:,1,0]-tri[:,0,0])+k*(tri[:,2,0]-tri[:,0,0])
  return np.unique(q[hit].round(7)).tolist()
 holes={}
 for p in [ear,wall]:
  line=(88.043,.056)
  g=axial_hits(p,*line)
  off={f"Y{sign:+}/Z0.056":axial_hits(p,88.+sign*3.17,.056) for sign in [-1,1]}
  holes[p['id']]=dict(part=p['part'],worldAABB_mm=A.coords(p['bbox']),coaxialNearAxisProbeYZ_mm=list(line),
      intersectionXNearAxis_mm=g,materialRayIntersectionsX_mm=off)
  assert not g and all(off.values())
 # This reproduces the already-existing 0mm native root only to hash it.
 initial=ldraw_seq([('C-approach-13.ldr',env+[(p,1 if p is shaft else 71) for p in unit])])
 import hashlib
 aa=hashlib.sha256(initial.encode()).hexdigest()
 first=dict(scope="same exact q0 full authored CAD; true first-pin rigid pose audit, not an assembly or force pass",
   lastExistingPoseRoot='C-approach-13.ldr',lastExistingPoseSHA256=aa,stationaryTrueBodies=len(pool),
   fullNativeCurrentWithoutCarrierPinInstanceIDs=[p['id'] for p in pool],fixedFootPinIDs=[p['id'] for p in foot],
   firstCandidate=target['id'],part=target['part'],finalPhysicalFrame=rpose(target),startingPhysicalCenter_mm=[-48.,88.,0.],
   signedApproachDirection='from negative X travelling positive X; same axis in LDraw world (Y/Z flip)',
   targetTrueMeshAABB_mm=A.coords(target['bbox']),outboardTrueMeshAABB_mm=A.coords(tip20),closedSweepAABB_mm=A.coords(world),
   closedSweptAABBCandidates=[p['id'] for p in candidate],excludedOtherBodies=len(separation),
   minimumTrimlessAABoxSeparationToOthers_mm=round(min(separation)[0],7),nearestExcludedBody=min(separation)[1],
   examinedActualBoreAndWalls=holes, samples=trial,originalNineSameSourceWitnesses=same,
   bracketForStrictCheckCount=len(points),observedPushToolEnvelope=False,forceOrRetentionMeasured=False,realAssemblyVerified=False,
   noNewMPDOrViewerFrame=True,nextPoseKey=None,hasNoActualContinuation=True)
 pathlib.Path(os.environ['QC_FIRST_CARRIER_PIN_EVIDENCE']).write_text(json.dumps(first,indent=2)+'\n')
'''

def sha(b):return hashlib.sha256(b).hexdigest()
def guard(path,h):
    b=path.read_bytes()
    if sha(b)!=h:raise ValueError(f'wrong frozen input: {path.name}')
    return b

PIN_CODE = ("five-x-level-shoe-band-install-path.py", "five-x-heel-belt-tube.py",
            "five-x-heel-audit.py", "five-x-module-audit.py", "five-ev3-medium-audit.py",
            "five-native-audit.py", "five-native-v3-audit.py")
SOURCE_PATHS = tuple("mechanical/experiments/three-way/stock-technic/in-hand/"+p for p in PIN_CODE)+(
    "mechanical/experiments/three-way/in-hand/model.js",)

def validate_source_tree(root, source_repo):
    # Do not create an ersatz checkout. Verify the thin archived source files
    # against the actually available immutable Git object. The original
    # frozen native mesh cache receives its independent SHA check below.
    env = dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0")
    def repo_git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(source_repo or root),*args],env=env)
    if source_repo is None and repo_git("rev-parse","HEAD").strip().decode()!=C5835D:
        raise ValueError("unrecognized original c5835d Git source; do not mix a different cassette")
    if repo_git("rev-parse","--verify",C5835D+"^{commit}").strip().decode()!=C5835D:
        raise ValueError("missing matched c5835d immutable Git object")
    for name in SOURCE_PATHS:
        if (root/name).read_bytes()!=repo_git("show",f"{C5835D}:{name}"):
            raise ValueError("prepared cassette source differs from immutable Git blob: "+name)

def ready_source(root,arc,pose,out,source_repo=None):
    raw=guard(arc,ZIP)
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=GIT_BLOB:
        raise ValueError('wrong same repository ZIP blob')
    guard(root/'mechanical/experiments/three-way/viewer/meshes.js',CACHE)
    approach=guard(pose,APPROACH)
    begin=approach.index(b'0 FILE C-approach-13.ldr\n')
    q13=approach[begin:]
    assert q13.count(b'\n1 ')==35 and q13.endswith(b'0 NOFILE\n')
    validate_source_tree(root,source_repo)
    with tempfile.TemporaryDirectory(prefix='qc-first-pin-') as d:
        w=Path(d)
        with ZipFile(arc) as z:
            for name in MEMBER:
                a=w/name;a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes(z.read(name))
        c=w/'roof-cassette';t=c/'cassette-trial.py'
        raw=guard(t,TRIAL).decode()
        if raw.count(MARKER)!=1:raise ValueError('wrong original cassette observation anchor')
        p=c/'first-pin-diagnostic.py';p.write_text(raw.replace(MARKER,OBSERVE+MARKER,1))
        for script,name in (('ear-native.cjs','ear.json'),('cassette-native.cjs','context.json')):
            with (w/name).open('wb') as f:
                subprocess.run(['node',str(c/script),str(root)],stdout=f,check=True)
        if (w/'ear.json').read_bytes()!=(c/'true-32526.json').read_bytes():
            raise ValueError('OEM 32526 mesh changed')
        em=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',
                QC_FIRST_CARRIER_PIN_EVIDENCE=str(w/'numbers.json'))
        with (w/'source-run.log').open('wb') as f:
            subprocess.run([sys.executable,'-B',str(p),str(root),str(w/'context.json'),str(w/'ear.json'),
                  str(w/'oem-dog-closure/true-dog-mesh.json'),str(w/'trial.json'),str(w/'original-three.mpd')],
                  stdout=f,env=em,check=True)
        gold=guard(c/'cassette-trial.json',GOLD)
        orig=guard(c/'cassette-three-local-poses.mpd',VISUAL)
        if (w/'trial.json').read_bytes()!=gold or (w/'original-three.mpd').read_bytes()!=orig:
            raise ValueError('observation changed preexisting cassette output')
        lookup=json.loads(gold)['sequential_pins_in_fixed_and_removable_components']
        four=[e for e in lookup if e['id'].startswith('carrier/')]
        assert len(lookup)==8 and len(four)==4
        rows=[dict(id=e['id'],sampleCount=len(e['axial_install_samples']),
                   namedOverlapSamples=sum(bool(s['named_molded_socket_fit_only']) for s in e['axial_install_samples']),
                   unnamedStrictSampleCount=sum(bool(s['new_strict_native_crossings']) for s in e['axial_install_samples'])) for e in four]
        assert all(e['sampleCount']==9 and not e['unnamedStrictSampleCount'] for e in rows)
        data=json.loads((w/'numbers.json').read_bytes())
        assert data['lastExistingPoseSHA256']==sha(q13) and data['originalNineSameSourceWitnesses']
        assert all(not x['new_strict_native_crossings'] for x in data['samples'])
        assert data['nextPoseKey'] is None and data['hasNoActualContinuation'] and not data['realAssemblyVerified']
        data.update(sourceArchiveSHA256=ZIP,sourceArchiveGitBlobSHA1=GIT_BLOB,sourceGitCommit=C5835D,
                    originalTrialSourceSHA256=TRIAL,originalTrialProofSHA256=GOLD,original3IndependentMPDSHA256=VISUAL,
                    original14ApproachMPDSHA256=APPROACH,original4AllOtherSevenPresentNumericChecks=rows,
                    sourceRouteBoundary='Original signed +X/-X sample tests moved each lock independently with the other seven in place. Not a demonstrated safe first-to-last sequence.',newlyExportedNativeFrames=0)
        with out.open('x') as f:json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')
        print('Same archive: original proof and three original anchors exact; 35-piece 0 mm root exact.')
        print(data['firstCandidate'],data['stationaryTrueBodies'],'unchanged true CAD parts;',len(data['samples']),'first-pin probes, no unrelated strict crossings.')
        print('Closed swept AABB candidates:',data['closedSweptAABBCandidates'],
             '; excluded',data['excludedOtherBodies'],'minimum box separation',data['minimumTrimlessAABoxSeparationToOthers_mm'])
        print('Named molded socket contacts remain, no physical assembly/hold or new viewer pose.')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('root','zip','approach','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--source-repo',type=Path,help='real Git checkout for verifying the archived c5835d Python and scene sources')
    a=p.parse_args()
    if a.output.exists():raise ValueError('refusing to overwrite evidence')
    ready_source(a.root.resolve(),a.zip.resolve(),a.approach.resolve(),a.output.resolve(),a.source_repo)
