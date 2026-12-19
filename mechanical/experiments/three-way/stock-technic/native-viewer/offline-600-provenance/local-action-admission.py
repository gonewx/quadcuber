
"""Read-only admission against four exact viewer families; no browser or hardware.

Each required option is a path to one exact pinned input. File names and current
directory have no evidentiary role. Without --request print the verified manifest
as JSON. With --request print the exact matching row or refuse (exit 2).
--self-test runs regression checks against those same verified inputs.
"""
import argparse,base64,gzip,hashlib,io,json,os,re,stat,sys,contextlib
from pathlib import Path
PINS={
'r8':('R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html','6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342','63835bb1796eaf6cf46d90ac1d52f10dd36d7581d5c451934eab30708424c7ee','r8-node.log'),
'palm':('PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html','403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e','648646335e5ce75208e6b1376a40a142e998bdaec3213d18fbf22663ee06296c','palm-node.log'),
'table':('QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html','542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c','6c62c1da7304114d2d44079d2f7d2c569ee698e45e409991aaf936071c17bb1c','table-node.log'),
'trace600':('600-offline-trace-review.html','4e5298bdb4e0dca1a708cdac5382bbf500cba154fe49efad0c2620e307006e6c','1c1f3ce86971dc4800faa94350f951db8271a2fd4b8dd0f8beb6600e7bcca3bf','check-600-math.py'),
}
COVERAGE_PIN='e07e2251097f429dc723636fd6e11d7c8ae0f05f2bb6e72e236446bb57416247'
FIELDS={
    'coverage':'coverage', 'trace600-checker':'trace600_checker',
    'r8-html':'r8_html','r8-log':'r8_log',
    'palm-html':'palm_html','palm-log':'palm_log',
    'table-html':'table_html','table-log':'table_log',
    'trace600-html':'trace600_html',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(cond,why):
 if not cond: raise ValueError(why)
def verify(b,pin):
 require(sha(b)==pin,'frozen bytes mismatch')
 return b

def read_file(path, label):
 # A local regular file is required. O_NONBLOCK plus fstat prevents FIFO hangs
 # even if a path is raced between its type check and open on POSIX.
 try:
  require(path.is_file(), 'not a regular file')
  fd=os.open(path, os.O_RDONLY | getattr(os,'O_NONBLOCK',0) | getattr(os,'O_BINARY',0))
  with os.fdopen(fd,'rb') as f:
   require(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'not a regular file')
   return f.read()
 except (OSError,ValueError) as exc:
  raise ValueError(label+': unavailable or not a regular input file') from exc

def read_exact(path,label,pin):
 try:
  return verify(read_file(path,label),pin)
 except ValueError as exc:
  raise ValueError(label+': '+str(exc)) from exc

def build(args):
 inputs={f:getattr(args,f+'_html') for f in PINS}

 rows=[]
 coverage=json.loads(read_exact(args.coverage,'coverage',COVERAGE_PIN))
 for f,p in inputs.items():
  path,htmlpin,proofpin,source=PINS[f]
  blob=read_exact(p,f+'-html',htmlpin)
  if f=='trace600':
   checker=read_exact(args.trace600_checker,'trace600-checker',proofpin)
   ns={'__name__':'audit'}
   exec(compile(checker,source,'exec'),ns)
   with contextlib.redirect_stdout(io.StringIO()) as checked: ns['main'](p)
   require('PASS 44 mathematical D stages; 4/1446 representative samples' in checked.getvalue(),'trace replay')
   for case,m in re.findall(rb'id="case-([ab])">([A-Za-z0-9+/=]+)</script>',blob):
    raw=base64.b64decode(m,validate=True); tr=json.loads(gzip.decompress(raw)); claim=tr['sources']
    require(claim['proofCommit']=='158a4095bfb0b93e731417f627d0c0709c7171ed' and
            claim['proofSHA256']=='f5e0cc24613764f3498e34d02ff384f9a53ec2d209c3b7f425cc56d875b2a8d0','trace native proof identity')
    rows.append(dict(family=f,action='read_mathematical_fixture',state=case.decode(),htmlSHA256=htmlpin,
                     scope='MATHEMATICAL_ONLY',source=source,sourceSHA256=proofpin,casePayloadSHA256=sha(raw),
                     declaredProofCommit=claim['proofCommit'],declaredProofSHA256=claim['proofSHA256']))
   continue
  log=read_exact(getattr(args,f+'_log'),f+'-log',proofpin).decode()
  decoder=json.JSONDecoder()
  qa,off=decoder.raw_decode(log)
  c=coverage['cases'][f]
  require(c['htmlSHA256']==htmlpin,'inventory HTML mismatch')
  if f=='r8':
   require(qa['artifactSHA256']==htmlpin and qa['hardStopAfterSeating'] is True and qa['actualBrowser'] is False,'R8 report mismatch')
   refs={r['pose']:r['mpdWithOEMClosureSHA256'] for r in qa['checkedPoses']}
  elif f=='palm':
   require(qa['artifactSHA256']==htmlpin and qa['finalUnpinnedStop'] is True and qa['closedWasNeverAutoreached'] is True and qa['webglVerified'] is False,'palm mismatch')
   refs={r['id']:r['mpdExportSHA256'] for r in qa['checkedNativeSteps']+[qa['independentFault'],qa['independentClosedReference']]}
  else:
   table=json.loads(log[off:])
   require(table['sameArtifactSHA256']==htmlpin and qa['neverAutomaticallyWentToNormal'] is True and
           qa['explicitExitReturnedSameVersion'] is True and table['webGLBrowserVerified'] is False,'table mismatch')
   refs={r['pose']:r['exportSha256'] for r in table['inspections']} | {
         r['pose']:r['normalizedMpdExportSha256'] for r in qa['fiveRedShaftStations']}
  require(refs.keys()=={r['key'] for group in c['keys'].values() for r in group},'missing verified action station')
  for lane,group in c['keys'].items():
   for r in group:
    action={'local':'inspect_local_station','red':'inspect_fault','independent':'inspect_independent_reference'}[lane]
    if not (f=='table' and r['key'].startswith('ax')):
     require(refs[r['key']]==r['viewerExportSHA256'],('station export mismatch',f,r['key']))
    # Red ax Node digest uses normalized export; retain both separately without equating them.
    rows.append(dict(family=f,action=action,state=r['key'],htmlSHA256=htmlpin,source=source,sourceSHA256=proofpin,
                     scope='DISCRETE_LOCAL_CPU_ONLY',root=r['root'],
                     placementBlockSHA256=r['placementBlockSHA256'],viewerExportSHA256=r['viewerExportSHA256'],
                     nodeExportSHA256=refs[r['key']],hardStopAfterState=lane=='local' and r['key']==c['lastLocalKey']))
 require(len({(r['family'],r['action'],r['state']) for r in rows})==33,'row count/identity')
 return rows

def admit(rows,request):
 # Never reduce a request to a key or endpoint: evidence identity and scope are exact as well.
 return next((r for r in rows if type(request) is dict and r.keys()==request.keys()
              and all(type(v) is type(request[k]) and v==request[k] for k,v in r.items())),None)


def regression(rows,args):
 inputs={f:getattr(args,f+'_html') for f in PINS}
 def select(f,a,k): return next(x for x in rows if (x["family"],x["action"],x["state"])==(f,a,k))
 good=[select('r8','inspect_local_station','feed0'),select('palm','inspect_fault','no-pin-escape'),
       select('palm','inspect_independent_reference','independent-closed'),select('table','inspect_fault','ax112'),
       select('trace600','read_mathematical_fixture','b')]
 def check(c,v):
  if not c:raise ValueError(v)
 for r in rows: check(admit(rows,r)==r,'valid bound row')
 bad=[]
 for r in good:
  for action in ('digital_3d_solve','browser_render_pass','physical_pass','interpolate','live_control'):
   bad.append(r|dict(action=action))
  for k,v in [('family','other'),('htmlSHA256','0'*64),('sourceSHA256','0'*64),('state','invented'),('source','other')]:
   bad.append(r|{k:v})
 bad += [good[0]|dict(hardStopAfterState=1),good[0]|dict(state='feed40'),good[1]|dict(action='inspect_local_station'),
         good[2]|dict(action='inspect_local_station'),good[3]|dict(action='inspect_local_station'),
         good[3]|dict(state='hold-loss-31p75'),good[4]|dict(family='table'),
         good[4]|dict(action='inspect_local_station'),
         good[4]|dict(state='a'),good[4]|dict(solved3D=True),
         good[4]|dict(scope='MATCHES_ONE_NOMINAL_POSE_THEREFORE_SOLVED_3D')]
 for r in bad: check(admit(rows,r) is None,('unexpected admission',r))
 for p,h in ((p,PINS[f][1]) for f,p in inputs.items()):
  b=p.read_bytes()
  for m in (b+b' ',b[:40],b.replace(b'html',b'htmL',1)):
   try: verify(m,h)
   except ValueError: continue
   check(False,'mutated input admitted')
 print('PASS',len(rows),'exact rows;',len(bad),'negative claim requests; 12 altered byte candidates refused.',file=sys.stderr)
 for f,(_,_,pin,source) in PINS.items():
  p=getattr(args,f+'_log') if f!='trace600' else args.trace600_checker
  try: verify(p.read_bytes()+b' ',pin)
  except ValueError: continue
  check(False,'mutated support evidence admitted')
 print('PASS 4 altered evidence candidates refused.',file=sys.stderr)

def no_duplicates(pairs):
 obj={}
 for key,value in pairs:
  require(key not in obj,'duplicate request property')
  obj[key]=value
 return obj

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for name, attr in FIELDS.items():
  p.add_argument('--'+name,dest=attr,type=Path,required=True)
 modes=p.add_mutually_exclusive_group()
 modes.add_argument('--request',type=Path,help='JSON file containing exactly one manifest row')
 modes.add_argument('--self-test',action='store_true',help='run exact-match and mutation checks')
 args=p.parse_args(argv)
 try:
  request=json.loads(read_file(args.request,'request'),object_pairs_hook=no_duplicates) if args.request is not None else None
  rows=build(args)
  if args.self_test: regression(rows,args)
  if args.request is not None:
   result=admit(rows,request)
   require(result is not None,'unsupported request or mismatched evidence')
  else:
   result=dict(schema='quadcuber-frozen-local-actions/v1',scope='READ_ONLY_HOLD',canClaim3DSolve=False,
               realBrowserVerified=False,physicalRelease=False,rows=rows)
  print(json.dumps(result,sort_keys=True,indent=2))
 except (OSError,ValueError,KeyError,TypeError,IndexError,RuntimeError) as exc:
  print('REFUSED: '+str(exc),file=sys.stderr)
  return 2
 return 0

if __name__=='__main__':
 sys.exit(main())
