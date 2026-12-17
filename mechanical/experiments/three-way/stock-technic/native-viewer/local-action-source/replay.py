#!/usr/bin/env python3
"""Offline, assetless source bundle. Rebuild externally supplied authorized inputs only."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
SRC=H/'source'
OUT={
 'R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html':'6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342',
 'PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html':'403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e',
 'QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html':'542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c',
}
PIN={
 'mechanical/inputs/baseline-machine-899.mpd':'5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56',
 'web/native-presentation.json':'3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b',
 'web/candidate-colors.ldr':'30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1',
 'web/vendor/THREE-LICENSE':'4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(p,h):
 if not p.is_file() or sha(p)!=h:raise ValueError(f'missing or changed pinned input: {p.name}')
def prep():
 manifest=json.loads((H/'source-sha256.json').read_text())
 here={str(f.relative_to(H)) for f in H.rglob('*') if f.is_file() and f.name not in {'source-sha256.json'}}
 assert here==set(manifest),'source package unexpected or missing files; extract to a fresh folder'
 n=0
 for rel,d in manifest.items():
  fp=H/rel
  verify(fp,d)
  if fp.suffix in {'.html','.mpd','.dat','.zip','.gz','.obj','.stl','.ply','.glb','.png','.jpg','.gif'}:raise ValueError('unexpected embedded artifact')
  b=fp.read_bytes().decode('utf-8')
  if re.search(r'/(?:workspace/scratch|home/agent|tmp/qc-)/?',b):raise ValueError('private path in source bundle')
  if re.search(r'(?m)^(?:0 FILE .*?\.dat|[234] \d+ [+-]?[\d.]+ [+-]?[\d.]+)\s',b):raise ValueError('part mesh found')
  n+=1
 print(f'Verified {n} source/metadata entries; no generated HTML, MPD, part mesh, private path or binaries.',flush=True)
def place(d,group,*names):
 d.mkdir(parents=True,exist_ok=True)
 for n in names:
  if isinstance(n,str):a=b=n
  else:a,b=n
  shutil.copyfile(SRC/group/a,d/b)
def execute(args,report=None,js=False):
 argv=(['node'] if js else [sys.executable,'-B'])+list(map(str,args))
 e=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
 if report:
  with report.open('wb') as f:subprocess.run(argv,stdout=f,env=e,check=True)
 else:subprocess.run(argv,env=e,check=True)
def main(x):
 prep()
 if x.check_source:return
 for arg in ('repo_dd9887','stock_four_arm','r8_source','repo_c5835d','palm_zip','palm_licensed_mpd','output'):
  if not getattr(x,arg):raise ValueError('required for rebuild: --'+arg.replace('_','-'))
 if x.output.exists():raise ValueError('choose a new output directory (not overwritten)')
 for k,h in PIN.items():verify(x.repo_dd9887/k,h)
 verify(x.repo_c5835d/'mechanical/experiments/three-way/viewer/meshes.js','26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063')
 verify(x.palm_zip,'4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9')
 verify(x.palm_licensed_mpd,'dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119')
 verify(x.r8_source/'twin_8184_r8_install_route.py','ef3b96d082ec5427f6327116cad9ffd11a2fe893296e928c03cf30c6e40edc30')
 with tempfile.TemporaryDirectory() as tmp:
  w=Path(tmp)
  rv=w/'qc-r8-source-stations-local/viewer'
  # Directory names here are temporary builder roles, not machine paths.
  home=w/'qc-handoff-six-share-staging/work-source'
  home.mkdir(parents=True)
  (home/'baseline').symlink_to(x.repo_dd9887,target_is_directory=True)
  place(rv,'common','build.py','native_geometry.py','viewer.css',('page-markup.template','index.template.html'))
  place(rv,'r8','viewer.js')
  place(rv.parent,'r8','verify-local-viewer.cjs')
  r8=w/'r8-test'; pa=w/'palm'; pv=pa/'viewer'
  place(r8,'r8','source_stations.py','build-local.py','assertions.cjs','verify-install.cjs')
  place(pa,'palm','export_source_approach.py','make_manifest.py','verify-palm-cassette-steps.cjs')
  place(pv,'common','build.py','native_geometry.py','viewer.css')
  place(pv,'palm','viewer.js',('page-markup.template','index.template.html'))
  (pv/'viewer.css').write_bytes((pv/'viewer.css').read_bytes()+(SRC/'palm/cassette-style-tail.css').read_bytes())
  proof=w/'proofs';proof.mkdir()
  # 1. R8: reconstruct frozen R-only reference and all 145 local checks.
  execute([r8/'source_stations.py','--repo',x.repo_dd9887,'--stock',x.stock_four_arm,'--r8',x.r8_source,'--out',r8/'stations'])
  r8out=w/list(OUT)[0]
  execute([r8/'build-local.py',r8out])
  execute([r8/'verify-install.cjs',r8out,r8/'stations/r8-R-3706-six-stations.json'],proof/'r8-node.log',js=True)
  # 2. Palm: rebuild original audit seed, then the fourteen exact stations.
  execute([pa/'export_source_approach.py','--zip',x.palm_zip,'--root',x.repo_c5835d,'--embedded',x.palm_licensed_mpd,'--out',pa/'native'])
  execute([pa/'make_manifest.py',pa/'manifest.json'])
  palm_out=w/list(OUT)[1]
  execute([pv/'build.py','--repo',x.repo_dd9887,'--models',pa/'native','--manifest',pa/'manifest.json','--output',palm_out])
  execute([pa/'verify-palm-cassette-steps.cjs',palm_out],proof/'palm-node.log',js=True)
  # 3. Actual turntable viewer: reconstruct checked local placement sources
  # from signed numeric inputs; direct OEM meshes come from frozen dd9887.
  base=w/'qc-outboard50-gated-viewer-local'
  shaft=w/'shaft'
  gate=SRC/'table-data'
  refs=w/'table-refs'
  execute([SRC/'table/compile_assetless_exit.py','--fixtures',gate,'--out',refs])
  execute([SRC/'table/test_assetless_exit.py',refs])
  place(base,'table',('build-table.py','build.py'),('table-markup.template','shell.html'),'pose-review-gate.js','inspection-ui.js','test-entry.cjs')
  execute([base/'build.py','--repo',x.repo_dd9887,'--pose',refs,'--gate',gate,'--renderer',rv,'--out',base/'output'])
  place(shaft,'shaft','build-shaft.py','shaft-inspection.js','test-shaft.cjs','single-shaft-positive-native.json')
  execute([shaft/'build-shaft.py',w])
  ta=w/list(OUT)[2]
  execute([shaft/'test-shaft.cjs',ta,gate/'acceptance-evidence-index.json'],proof/'table-node.log',js=True)
  for n,d in OUT.items():verify(w/n,d)
  print('All three generated local artifacts match frozen exact SHA; actual inline JS tested with DOM/WebGL boundary instrumentation.',flush=True)
  x.output.mkdir(parents=True,exist_ok=False)
  for n in OUT:shutil.copyfile(w/n,x.output/n)
  for n in proof.iterdir():shutil.copyfile(n,x.output/n.name)
  if x.assetless_references:
   for n in ('single-shaft-positive-five-assetless.mpd',):
    shutil.copyfile(w/n,x.output/n)
   shutil.copyfile(r8/'stations/r8-R-3706-6-assetless-references.mpd',x.output/'r8-R-3706-6-assetless-references.mpd')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--check-source',action='store_true')
 p.add_argument('--assetless-references',action='store_true')
 for k in ('repo-dd9887','stock-four-arm','r8-source','repo-c5835d','palm-zip','palm-licensed-mpd','output'):
  p.add_argument('--'+k,type=lambda n:Path(n).resolve())
 main(p.parse_args())
