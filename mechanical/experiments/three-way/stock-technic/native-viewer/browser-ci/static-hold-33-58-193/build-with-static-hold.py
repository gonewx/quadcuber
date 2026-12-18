#!/usr/bin/env python3
"""Add a visible HOLD before JS for three exact local candidates; no other bytes change."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

VIEW='mechanical/experiments/three-way/stock-technic/native-viewer'
CASES={
    '33':('empty33-local-preview','8772d4f2ce548d8259deced0aead16229af40ccf5faa5bd1fbf30332f8b7149f','Empty33-STATIC-HOLD.html'),
    '58':('opposed-bed58-local-preview','2eb47bcb5f00480b03628ece24cf05945a6b34b9637f12aca314378986c94f80','Bed58-STATIC-HOLD.html'),
    '193':('orthogonal193-local-preview','36611bd3d58ce9c08b3041e7fdf6a8e9062e1e9a3371bdd28bd98551465af914','Orthogonal193-STATIC-HOLD.html'),
}
BUILDERS={
    '33':'24add03726add0e45dbdb9f74ce2d5fcd97e7e441dfb0cb0e66bdd5e0b87583d',
    '58':'4e444e2b8dbd2ff18070e57668325e2f46191c077fc9a8714c901e06865b8b43',
    '193':'81bc1231b3e7486f9cd13e71cc7ff13c82eab934b4ee9f18b16b807aafbfadc6',
}
EMPTY=b'<span id="status-badge" class="hold"></span>'
LABEL='HOLD · 局部预览，未放行'
MARK=f'<span id="status-badge" class="hold">{LABEL}</span>'.encode()
CONTROL={
    '33':{'next-empty33'},
    '58':{'low:bedCross:-8','low:bedCross:8','bed-route','bed-prev','bed-next'},
    '193':{'orth-prev','orth-next'},
}

def sha(b):return sha256(b).hexdigest()
def need(t,msg):
    if not t:raise ValueError(msg)

class Initial(HTMLParser):
    def __init__(self, key, b):
        super().__init__(convert_charrefs=True)
        self.want=CONTROL[key]
        self.controls={}
        self.feed(b.decode('utf-8'))
        self.close()
        need(set(self.controls)==self.want and all(self.controls.values()),'an input is not initially disabled')
    def handle_starttag(self, name, attrs):
        a=dict(attrs)
        if name not in ('button','input','select'):return
        key=a.get('id')
        if 'data-qc-empty33-next' in a:key='next-empty33'
        if 'data-bed-cut' in a:key='low:'+a['data-bed-cut']
        if key in self.want:
            need(key not in self.controls,'duplicate standby control')
            self.controls[key]='disabled' in a

def only_static_hold(raw,key):
    need(raw.count(EMPTY)==1 and raw.count(MARK)==0,'missing or duplicate initial HOLD insertion')
    need(raw.index(b'class="stage-head"')<raw.index(EMPTY)<raw.index(b'<div id="view"'),'HOLD badge left the top of the viewport')
    old=Initial(key,raw)
    new=raw.replace(EMPTY,MARK,1)
    after=Initial(key,new)
    need(after.controls==old.controls and new.count(MARK)==1 and new.replace(MARK,EMPTY,1)==raw,
         'a change outside the HOLD label is prohibited')
    return new,sorted(after.controls)

def run(repo,t):
    v=repo/VIEW
    sources={}
    report={}
    for key,(preview,want,name) in CASES.items():
        p=v/preview/'build-preview.py'
        need(sha(p.read_bytes())==BUILDERS[key],'wrong native source entry: '+preview)
        before=t/(key+'-pinned.html')
        child=subprocess.run([sys.executable,'-B',str(p),'--repo',str(repo),'--output',str(before)],
                             cwd=repo,capture_output=True,timeout=40)
        need(child.returncode==0,'native source failed to build: '+preview)
        raw=before.read_bytes()
        need(sha(raw)==want,'wrong exact source candidate: '+preview)
        after,controls=only_static_hold(raw,key)
        sources[name]=after
        report[key]={'originalHTMLSHA256':want,'staticHoldHTMLSHA256':sha(after),'staticTopHOLD':LABEL,
                     'initialDisabledInputs':controls,'originalPayloadAndExecutableScriptsByteIdentical':True}
    return sources,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--audit',action='store_true',help='verify the isolated build and write no deliverable')
    mode.add_argument('--output',type=Path,help='a new empty local directory, created only after all 3 pins verify')
    a=p.parse_args()
    try:
        if a.output is not None:
            need(a.output.parent.is_dir() and not a.output.exists() and not a.output.is_symlink(),'output must be a new local directory')
        with TemporaryDirectory(prefix='qc-static-hold-') as new:
            pages,report=run(a.repo.resolve(),Path(new))
        if a.output is not None:
            a.output.mkdir()
            for name,raw in pages.items():
                with (a.output/name).open('xb') as f:f.write(raw)
        print(json.dumps({'status':'HOLD_STATIC_NATIVE_PREVIEWS_BROWSER_PENDING','browserExecuted':False,
                          'hardwareExecuted':False,'completeActionGateEligible':False,'cases':report},ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as exc:
        print('HOLD: '+str(exc),file=sys.stderr)
        return 3

if __name__=='__main__':sys.exit(main())
