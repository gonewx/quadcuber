#!/usr/bin/env python3
"""Add an honest disabled-actions panel to the exact approved 239 native sample build."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

VIEW = 'mechanical/experiments/three-way/stock-technic/native-viewer'
BASE = '955133ffc6c791005c713656ab21a3963864aac8cc1183dec85ebc8cda01c4fd'
OBJECTS = {'render.py':'42dba04be1764ce74d69ff200bf777e0f749b3e0',
           'step-view.js':'144213b14221f7eeaa21f8b4b1ffcc290aff53f3',
           'report.json':'8ed37a803a901bd40d6d7fd34b7ff45c783e6841'}
OLD = (
    b'<span id="status-badge" class="hold"></span>',
    b'<button id="orth-next" disabled>',
    '<p>包含四枚闭位销。提销与退让是分开的名义样点。旧B定子与转子都不转，未验证装方或承力。</p>'.encode(),
    '退让一站</button>'.encode(),
)
NEW = (
    '<span id="status-badge" class="hold">HOLD · 239件局部，未放行</span>'.encode(),
    b'<button id="orth-next" disabled aria-describedby="sample-scope">',
    '''<p id="sample-scope">先逐站查看闭位销从 0 到 +8 mm 的名义上提，再检查每轴 0 到 1 mm 的同版退让。倒序回到第 1 站只显示原始几何；销没有实测重新闭锁。旧 B 不转，不放方或施力。</p>
<fieldset id="unverified-actions" disabled><legend>未验证，不能操作</legend>
<button type="button" disabled>A 同步</button>
<button type="button" disabled>开位／失电保持</button>
<button type="button" disabled>夹方／转 D 层</button>
<button type="button" disabled>整机复原</button>
</fieldset>'''.encode(),
    '下一已核样点</button>'.encode(),
)

def sha(b):return sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError(reason)
def git_blob(b):
    from hashlib import sha1
    return sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def bind(raw):
    updated=raw
    for x,y in zip(OLD,NEW):
        require(updated.count(x)==1 and updated.count(y)==0,'239 top badge or control identity differs')
        updated=updated.replace(x,y,1)
    cross=updated
    for x,y in reversed(tuple(zip(OLD,NEW))):cross=cross.replace(y,x,1)
    require(cross==raw,'change outside the labelled disabled controls')
    return updated
def build(repo):
    parent=repo/VIEW/'orthogonal239-local-preview'
    for name,ref in OBJECTS.items():
        require(git_blob((parent/name).read_bytes())==ref,'not the same published local source '+name)
    env=dict(os.environ)
    env.pop('QC239_TEST_STAGING',None) # resolve only the approved repo-relative reconstruction
    with TemporaryDirectory(prefix='qc239-guard-') as dir:
        old=Path(dir)/'base.html'
        p=subprocess.run([sys.executable,'-B',str(parent/'render.py'),'--repo',str(repo),'--output',str(old)],
                         cwd=repo,env=env,capture_output=True,timeout=90)
        require(p.returncode==0,'published native 239 build failed')
        source=old.read_bytes()
    require(sha(source)==BASE,'239 HTML is not the checked published candidate')
    page=bind(source)
    return page,{'status':'HOLD_239_NATIVE_LOCAL_ONLY_BROWSER_PENDING','source239HTMLSHA256':BASE,
                  'guardedHTMLSHA256':sha(page),'boundNativelySampledStations':73,
                  'onlyControls':'one step forward/backward; view controls',
                  'unverifiedActionsDisabled':['A sync','power-off retention','D layer/cube grip','whole-machine solve'],
                  'originalScriptAndNativeGeometryByteIdentical':True,'browserExecuted':False,'physicalAcceptance':False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--audit',action='store_true');g.add_argument('--output',type=Path)
    a=p.parse_args()
    try:
        if a.output is not None:require(a.output.parent.is_dir() and not a.output.exists() and not a.output.is_symlink(),'use a new local review file only')
        raw,report=build(a.repo.resolve())
        if a.output is not None:
            with a.output.open('xb') as f:f.write(raw)
        print(json.dumps(report,indent=2))
    except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
        print('HOLD: '+str(exc),file=sys.stderr)
        return 3
    return 0
if __name__=='__main__':sys.exit(main())
