#!/usr/bin/env python3
"""Narrow offline c741 Outboard50 chain. Never distribute viewer output or infer a native proof."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from decimal import Decimal as D
from pathlib import Path

HERE=Path(__file__).resolve().parent
STOCK=Path('mechanical/experiments/three-way/stock-technic')
ACTION=STOCK/'native-viewer/local-action-source'
PRIOR=STOCK/'round-2026-12-17-motion/model-records/rear-crossbeam-native.json'
SOURCE_LOCK='ccb11ff5d9a5f1a4d74e1b27ed0fae4672fa2a7059bd4c297818784fd464aa3f'
ANCHOR='542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c'
ANCHOR_NAME='QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html'
REFERENCE='external50-yf31p75-hold-loss-fault-reference.mpd'
REF_SHA='733461db8ece9c192944a24709df455e6a1f658a0ace66f07fc42dac5b0cbd00'
OLD_MPD='5351bdfe7a68408e83d793e389c4a48aa81936c0468cf0ccf893e4eed880e6b5'
HOLD_SHA='3e0e6cedc67cb929bd6a412c18fcba896ff00fd88812d5f7262eb193be40e652'
OLD_COLLAPSE='2d3e8aa231b21534caa1ac5ab0afb91678b23830ef024bcb4c5b215990cbc6a3'
PROOF='4af456dde1741ac4604dedeecda50b5c57cc131a90834023db4df345c803ec71'
PROOF_NAME='external50-hold-loss-proof.json'
MOVING='6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed'
FIXED='194e51ab5c51a9412f1831e36d172585b1687323cbee518e9ae89b2dcb2aaf8d'
ROOT='outboard50-yf31p75-hold-loss-fault-only.ldr'
ROOT34='outboard50-yf34-hold-nominal-withdrawal-only.ldr'
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',
        PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')

def check(ok,msg):
    if not ok:raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()

def blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()

def guard(path,hash):
    b=path.read_bytes()
    check(sha(b)==hash,'SHA mismatch: '+path.name)
    return b

def git(repo,*argv,quiet=False):
    return subprocess.run(['git','--no-optional-locks','-C',str(repo),*argv],env=ENV,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=not quiet)

def run(cmd,*argv,capture=False):
    return subprocess.run([cmd,*map(str,argv)],env=ENV,check=True,text=True,stdout=subprocess.PIPE if capture else None)

def py(f,*argv):return run(sys.executable,'-B',f,*argv)

def place(source,dest,mapping):
    dest.mkdir(parents=True,exist_ok=True)
    for n in mapping:
        a,b=mapping[n] if isinstance(mapping,dict) else (n,n)
        shutil.copyfile(source/a,dest/b)

def intake(a,w,lock):
    source=w/'c741'
    baseline=w/'dd'
    c741=lock['c741Commit']; dd=lock['baselineCommit']
    native=git(a.repo,'cat-file','-e',c741+'^{commit}',quiet=True).returncode==0
    if native:
        check(a.c741_source_copy is None,'c741 Git object exists: omit alternate source copy')
        check(git(a.repo,'rev-parse',c741+'^{tree}').stdout.strip().decode()==lock['c741TreeSHA'],'wrong c741 tree object')
        check(git(a.repo,'merge-base','--is-ancestor',dd,c741,quiet=True).returncode==0,'dd9887 is not a locally verified c741 ancestor')
    else:
        check(a.c741_source_copy is not None,'c741 Git object unavailable in this local checkout; provide a full authorized history or an exact verified c741 source copy. No downloads.')
    for k,bid in lock['c741Blobs'].items():
        payload=git(a.repo,'show',f'{c741}:{k}').stdout if native else (a.c741_source_copy/k).read_bytes()
        check(blob(payload)==bid,'wrong locked c741 blob: '+k)
        out=source/k;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(payload)
    check(git(a.repo,'cat-file','-e',dd+'^{commit}',quiet=True).returncode==0,
          'required local dd9887 Git object unavailable; no baseline substitutes')
    for k,bid in lock['baselineBlobs'].items():
        payload=git(a.repo,'show',f'{dd}:{k}').stdout
        check(blob(payload)==bid and sha(payload)==lock['baselineSHA256'][k],'wrong locked dd9887 asset: '+k)
        out=baseline/k;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(payload)
    print('c741 source custody: '+('local immutable Git objects' if native else 'explicit source copy, all selected Git blob identities matched; local c741 object unavailable')+
          '; dd9887 baseline: local immutable Git objects.',flush=True)
    sources=source/ACTION/'source'
    m=json.loads((source/ACTION/'source-sha256.json').read_bytes())
    for p in sources.rglob('*'):
        if p.is_file():
            check(sha(p.read_bytes())==m[str(p.relative_to(source/ACTION))],'source file differs from c741 manifest '+p.name)
    return source,baseline,sources

def generate_red_placement(refs,src,table_data,out):
    """Proof-derived rigid positions only: does not recalculate original native intersections."""
    collapse=json.loads(guard(src/PRIOR,OLD_COLLAPSE))
    fw=json.loads(guard(table_data/'fixed-outboard-native.json',FIXED))['parts']
    active=json.loads(guard(table_data/'outboard-moving-native.json',MOVING))['new_move_stock_only_16']
    check(len(fw)==34 and len(active)==16 and not set(fw)&set(active),'not original outboard50')
    check(collapse['frozen50']==MOVING,'wrong release counterexample design')
    old=collapse['synchronized_fall_from_plus34_with_cube_fixed_yaw_collision']
    check(set(old)=={'-1','1'},'both signed original fault records needed')
    for key,row in old.items():
        check(row['fixed_cube_yaw_deg']==int(key)*15 and row['first_strict_grid_common_lift_mm']==31.75 and
            row['previous_grid_lift_no_strict_mm']==32 and len(row['proof'])==4 and
            set(row['proof'])<=set(active),'wrong collapse evidence')
    blocks=re.split(rb'(?m)^0 FILE ',guard(refs/'external50-native-exit-4-reference.mpd',OLD_MPD))[1:]
    matching=[b'0 FILE '+b for b in blocks if b.splitlines()[0].decode()==ROOT34]
    check(len(matching)==1 and sha(matching[0])==HOLD_SHA,'wrong locked stationary +34 reference')
    lines=matching[0].decode().splitlines()
    names=[s.removeprefix('0 instance ') for s in lines if s.startswith('0 instance ')]
    rows=[s for s in lines if s.startswith('1 ')]
    check(len(names)==len(rows)==len(set(names))==50 and set(names)==set(fw)|set(active),'wrong root inventory')
    result=['0 FILE '+ROOT,'0 Outboard-50 source replay; loss-of-hold static fault witness only (shared 31.75 mm model lift).',
        '0 No actual fall, latch, release, motor, cube, crossbeam or operating action is represented.',
        '0 Contact is evaluated separately against an ideal stationary 56 mm cube at +/-15 degrees.',
        '0 OEM LDraw part references only; install the authorized original library separately.']
    for k,row in zip(names,rows,strict=True):
        s=row.split()
        v=(active if k in active else fw)[k]
        x,y,z=map(lambda a:D(str(a)),v['pos_mm'])
        check(len(s)==15 and s[-1]==v['part']+'.dat' and list(map(D,s[2:5]))==[x/D('.4'),-(y+(34 if k in active else 0))/D('.4'),-z/D('.4')],
              'mismatched c741 stationary reference instance '+k)
        if k in active:
            s[3]=format(D(s[3])+D('2.25')/D('.4'),'f')
            row=' '.join(s)
        result+=['0 instance '+k,row]
    red=('\n'.join([*result,'0 NOFILE',''])).encode()
    check(sha(red)==REF_SHA,'refs-only red output does not match local verified identity')
    out.write_bytes(red)

def main(a):
    raw=guard(HERE/'repo-input-lock.json',SOURCE_LOCK)
    lock=json.loads(raw)
    check(a.verify_local_opt_in==bool(a.native_proof),'request an explicit local opt-in only with the separately authorized full proof')
    if a.native_proof:
        check(a.native_proof.name==PROOF_NAME,'wrong full local proof file name')
        guard(a.native_proof,PROOF)
    with tempfile.TemporaryDirectory(prefix='qc-outboard50-c741-') as tmp:
        w=Path(tmp)
        c,b,src=intake(a,w,lock)
        table=src/'table';tbl_data=src/'table-data';base=w/'qc-outboard50-gated-viewer-local'
        renderer=w/'renderer';shaft=w/'shaft'; refs=w/'refs'
        place(src/'common',renderer,['build.py','native_geometry.py','viewer.css'])
        place(src/'r8',renderer,['viewer.js'])
        place(table,base,{x:(x,y or x) for x,y in (
            ('build-table.py','build.py'),('table-markup.template','shell.html'),
            ('pose-review-gate.js',None),('inspection-ui.js',None),('test-entry.cjs',None))})
        place(src/'shaft',shaft,['build-shaft.py','shaft-inspection.js','test-shaft.cjs','single-shaft-positive-native.json'])
        py(table/'compile_assetless_exit.py','--fixtures',tbl_data,'--out',refs)
        py(table/'test_assetless_exit.py',refs)
        py(base/'build.py','--repo',b,'--pose',refs,'--gate',tbl_data,'--renderer',renderer,'--out',base/'output')
        py(shaft/'build-shaft.py',w)
        original=w/ANCHOR_NAME
        guard(original,ANCHOR)
        # The c741 old-viewer test harness uses the preexisting sibling role.
        log=run('node',shaft/'test-shaft.cjs',original,tbl_data/'acceptance-evidence-index.json',capture=True)
        check('fiveRedShaftStations' in log.stdout and '"neverAutomaticallyWentToNormal": true' in log.stdout,'old viewer tests missing')
        print('Original c741 Three CPU / existing five-shaft and normal-gate tests passed; not a browser test.',flush=True)
        print('C741 old viewer rebuilt from frozen source: '+ANCHOR,flush=True)
        red=w/REFERENCE
        generate_red_placement(refs,c,tbl_data,red)
        print('C741 tracked signed source + original refs compiler reproduce independent refs-only placement: '+REF_SHA+
              ' (no native audit or physical acceptance is synthesized).',flush=True)
        default=w/'default-copy.html'
        py(HERE/'build-patch.py','--base',original,'--output',default)
        check(original.read_bytes()==default.read_bytes(),'default viewer changed')
        refused=w/'must-not-exist.html'
        no_full=subprocess.run([sys.executable,'-B',str(HERE/'build-patch.py'),'--base',str(original),
            '--reference',str(red),'--parser-dir',str(renderer),'--enable-local-hold-loss','--output',str(refused)],
            stderr=subprocess.PIPE,text=True,env=ENV)
        check(no_full.returncode!=0 and 'provide all local red inputs explicitly' in no_full.stderr and not refused.exists(),
            'repo-only inputs incorrectly enable the red viewer')
        print('Verified fail-closed: source-only checkout cannot enable opt-in without full exact proof; no output.',flush=True)
        if a.verify_local_opt_in:
            # This proves the test wiring against the c741-derived old page and fixture, not repo closure.
            run('sh',HERE/'replay-local.sh',original,red,a.native_proof,renderer,
                tbl_data/'acceptance-evidence-index.json',table/'test-entry.cjs')
            print('LOCAL ONLY: six+six cases ran using explicitly supplied external full audit; proof is not provided by c741.',flush=True)
        else:
            print('Repo-only mode: no opt-in viewer built; no generated files retained.',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repo',required=True,type=Path)
    p.add_argument('--c741-source-copy',type=Path,
                   help='already-authorized complete selected source mirror only when the exact c741 Git object is absent')
    p.add_argument('--verify-local-opt-in',action='store_true')
    p.add_argument('--native-proof',type=Path)
    main(p.parse_args())
