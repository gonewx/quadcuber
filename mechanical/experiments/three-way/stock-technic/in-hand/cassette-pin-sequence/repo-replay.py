#!/usr/bin/env python3
"""Source-only cassette first-pin and four-pin diagnostics; no installed frame, viewer or hardware."""
import argparse,hashlib,os,subprocess,sys,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
STOCK='mechanical/experiments/three-way/stock-technic'
VIEW=STOCK+'/native-viewer'
C5835D='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
PREFLIGHT=(
    'a41a86da9c891a0bdd31129c599ab7fc6c2f7c38', VIEW+'/preflight/prepare_pinned_inputs.py',
    '467e966e76e3418e2c7c33ae5865ed542f25901f','019243fe217d09ed162602256bc7591d3114e2e6baa38f00c43b04b384c5cd27')
EXPORTER=(
    'c741b8e8625186a91c50bd043119a9c4a0ce0702',VIEW+'/local-action-source/source/palm/export_source_approach.py',
    'cf3a218434bbd667f2a97683a055e6973b03f7aa','8314f466d1d16e350603728721375ed9ab0ae7161cd367ad4bc1f5f139bd4bbc')
ZIP_NAME='OPEN-ROOF-CASSETTE-EVIDENCE.zip'
ZIP=('7529f2838619e0c7df78b5420e632decf3ae2c97',STOCK+'/round-2026-12-16/'+ZIP_NAME,
    '0fa488b1adaef66605a0056adb7aa911851c6b32','4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9')
FIRST='1c1adbde82eef4a1f7836d3c72bc8e199e4d00690672c39dd630a512bc0d0fcb'
ORDER='ab3107595e5343e08149320ded7aaca29a884013b0fb2d5c9b89d0e771ce2ba4'
APPROACH='c6a786767581e586ea9638d7480c95846cfdc17af4d56809512c9adda6c204c8'
ENV=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',
        PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',OPENBLAS_NUM_THREADS='1')
def gate(c,msg):
    if not c:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a,quiet=False):
    return subprocess.run(['git','--no-replace-objects','-C',str(repo),*a],check=not quiet,env=ENV,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def same_blob(b,obj,digest):
    return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==obj and sha(b)==digest
def pinned(repo,spec,local,where):
    commit,path,obj,digest=spec
    have=git(repo,'cat-file','-e',commit+'^{commit}',quiet=True).returncode==0
    if have:
        gate(local is None,f'local exact Git object already available for {Path(path).name}; omit alternate source')
        data=git(repo,'show',f'{commit}:{path}').stdout
        provenance='frozen local Git object'
    else:
        gate(local is not None,f'pinned {commit[:7]} local Git object missing for {Path(path).name}; supply an authorized byte-exact copy (no network fallback)')
        data=local.read_bytes()
        provenance='matched explicit approved copy; default local Git-object path not tested here'
    gate(same_blob(data,obj,digest),f'not the tracked object: {Path(path).name}')
    where.write_bytes(data)
    print(f'{Path(path).name}: {obj} ({provenance})',flush=True)
def run(*a):
    subprocess.run([sys.executable,'-B',*map(str,a)],check=True,env=ENV)
def main(a):
    gate(git(a.repo,'cat-file','-e',C5835D+'^{commit}',quiet=True).returncode==0,
         'a genuine c5835d local Git commit is required for the source archive; no substitute accepted')
    if a.numbers_out:
        gate(not os.path.lexists(a.numbers_out),'choose a new numerical results destination')
        gate(a.numbers_out.parent.is_dir(),'numerical results parent does not exist')
    with tempfile.TemporaryDirectory(prefix='qc-palm-pin-source-') as temp:
        w=Path(temp)
        pre=w/'prepare_pinned_inputs.py';exp=w/'export_source_approach.py';original=w/ZIP_NAME
        pinned(a.repo,PREFLIGHT,a.local_preflight,pre)
        pinned(a.repo,EXPORTER,a.local_approach_exporter,exp)
        pinned(a.repo,ZIP,a.palm_zip,original)
        prepared=w/'prepared'
        # Preflight helper recognizes this exact same-repo ZIP copy. Authorship
        # and appropriate mesh closure are verified by that published helper.
        run(pre,'--repo',a.repo,'--output',prepared,'--palm-zip',original)
        root=prepared/'c5835d'
        reference=w/'unchanged-reference-inputs'
        run(exp,'--zip',prepared/ZIP_NAME,'--root',root,
            '--embedded',prepared/'cassette-three-local-poses-embedded.mpd','--out',reference)
        app=reference/'cassette-approach-14.mpd'
        gate(sha(app.read_bytes())==APPROACH,'unexpected existing 14-station source output')
        p=[('--root',root),('--source-repo',a.repo),('--zip',prepared/ZIP_NAME),('--approach',app)]
        args=[v for kv in p for v in kv]
        n=w/'numeric-only';n.mkdir()
        first=n/'first-cassette-pin-native-audit.json'
        run(HERE/'audit-first-pin.py',*args,'--output',first)
        gate(sha(first.read_bytes())==FIRST,'first-pin numerical evidence drift')
        print('First-pin numerical result SHA-256: '+FIRST,flush=True)
        if a.mode=='both':
            order=n/'native-four-pin-orders.json'
            run(HERE/'audit-pin-order.py',*args,'--output',order)
            gate(sha(order.read_bytes())==ORDER,'four-pin order evidence drift')
            print('Four-pin independent ordered numerical result SHA-256: '+ORDER,flush=True)
        if a.numbers_out:
            a.numbers_out.mkdir()
            for src in n.iterdir(): (a.numbers_out/src.name).write_bytes(src.read_bytes())
    print('Only numerical witness output may be preserved. No generated HTML, new MPD frame, source change, load or hardware acceptance.',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repo',type=lambda s:Path(s).resolve(),required=True)
    p.add_argument('--mode',choices=('first','both'),default='both')
    for name in ('local-preflight','local-approach-exporter','palm-zip','numbers-out'):
        p.add_argument('--'+name,type=lambda s:Path(s).resolve())
    main(p.parse_args())
