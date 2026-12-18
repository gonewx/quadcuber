#!/usr/bin/env python3
"""Build the discrete 239-piece transfer coupon using the existing stock renderer."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import inspect
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
VIEW=HERE.parent
BED=VIEW/'opposed-bed58-local-preview'
COMMON=VIEW/'local-action-source/source/common'
TURN=VIEW.parent/'turntable/193-Z-following-double-stop'
RACK=TURN.parent/'239-discrete-pose-bridge'
# Local reproduction may point at the byte-pinned source-only staging copies.
import os
if os.environ.get('QC239_TEST_STAGING') == '1':
    BED=HERE/'ref/bed'
    COMMON=HERE/'ref/common'
    RACK=HERE.parent/'qc-turntable-239-pose-bridge'
    TURN=HERE.parent/'qc-64179-193-Z-following-double-stop'
PIN={
 BED/'build-preview.py':'4e444e2b8dbd2ff18070e57668325e2f46191c077fc9a8714c901e06865b8b43',
 BED/'bed-viewer.js':'367bfdaf13776d85ded56af9bfc1dc4ab582c6390deede3c4a2ff7430e1da9f8',
 TURN/'audit.py':'337756e714a64fd696013980fa81070b448a5be4352e8627c1de52263b70c3ba',
}
def sha(raw):return sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def locked(path):
    b=path.read_bytes()
    need(sha(b)==PIN[path],'not the exact same-version source: '+path.parent.name+'/'+path.name)
    return b.decode()
def sub_once(orig,a,b):
    need(orig.count(a)==1,'pinned adapter boundary is absent')
    return orig.replace(a,b,1)
def span(s,start,end):
    need(s.count(start)==s.count(end)==1,'pinned render reuse boundary changed')
    return s[s.index(start):s.index(end)]
def shared():
    p=BED/'build-preview.py'
    locked(p)
    spec=spec_from_file_location('stock_shared_bed',p)
    backend=module_from_spec(spec);spec.loader.exec_module(backend)
    # Only specialize the checked number of real stock subparts in the existing compiler.
    # The earlier source and previous 58 HTML are not changed.
    check=inspect.getsource(backend.graphics)
    check=sub_once(check,"len(ats)==61", "len(ats)==176")
    backend.COMMON=COMMON
    exec(compile(check,str(p)+' (239 attribution count specialization)','exec'),backend.__dict__)
    return backend

def script(shared_js,over):
    rest=over
    pieces={
      'GEOMETRY':span(shared_js,' const rgba=', ' function hold('),
      'CAMERA':span(shared_js,' function fit(', ' const mm='),
      'SCENE':span(shared_js,'  renderer=new THREE.WebGLRenderer','  for(const c of boxes)c.addEventListener'),
    }
    pieces['SCENE']=sub_once(pieces['SCENE'],'58件原厂双侧共床网格','239件正交退让原厂局部网格')
    for label,text in pieces.items():rest=sub_once(rest,'/* SHARED_58_'+label+' */',text)
    return rest

def render(backend, data, raw, css, jsc, lic):
    # Use the same 58 stock shell and replace only this model's labels and input panel.
    page=backend.render_page(raw,css,data,jsc,lic)
    page=page.replace('58件双侧共床', '239件正交退让')
    page=sub_once(page,'沿真实销和孔追踪左夹至右夹。屏蔽一根或两根低横只比较几何连接，不模拟拆卸、承载、转台或 D 层。',
      '先查看提销，再查看名义 X/Z 退让；没有 A 同步、开态锁销保持、加载或转层。')
    page=page.replace('原厂R8裸台架五站','239 件原厂正交退让')
    start=page.index('<fieldset id="bed-cuts">')
    stop=page.index('</aside>',start)
    page=page[:start]+'''<p id="orth-status" class="version-note" role="status" aria-live="polite">等待本地画布</p>
<div class="pose-controls"><button id="orth-prev" disabled>返回一站</button><span id="orth-counter">0.000 mm</span><button id="orth-next" disabled>退让一站</button></div>
<p>前 33 站仅手动提销；之后为左右退让。中间台与新增端罩沿 X，Z 台沿 X/Z。</p>
<p>包含四枚闭位销。提销与退让是分开的名义样点。旧B定子与转子都不转，未验证装方或承力。</p>
''' +page[stop:]
    a='原始网格为逐段署名的 LDraw CC BY 4.0 或 CC BY 2.0/4.0；署名随页面数据和下方列表，低横或颜色显示为本项目的独立审阅，不是 LEGO 官方搭建步骤。'
    b='原始网格逐段署名；CC BY 4.0 或 CC BY 2.0/4.0。颜色只突出图中已有的移动组，不代表实体颜色、载荷或 LEGO 官方步骤。'
    return sub_once(page,a,b)

def build(repo):
    backend=shared()
    import subprocess
    need(sha((RACK/'build.py').read_bytes())=='d6d45bea94c2da5f3fc4d74904b05652b033145a3ee24442db51e8d087728f24','unrecognized pose bridge')
    raw=subprocess.check_output([sys.executable,'-B',str(RACK/'build.py'),str(TURN)])
    need(sha(raw)=='b5cf453c20cf729498657ed8f330890df645c8097047bf103c6a2b3a14962a22','239 source positions mismatch')
    data0=json.loads(raw)
    rows=data0['roots']
    profile={k:[0,1,0] if rows[k]['motion']=='lift' else [1,0,int(rows[k]['motion']=='XZ')] for k in data0['movingRootOrder']}
    stages=[]
    for i,v in enumerate(data0['separateLiftSamples']+data0['openRetreatSamples'][1:]):
        xyz=dict(zip(data0['movingRootOrder'],v['movingPositionsMm']))
        stages.append(dict(index=i,lift=v['manualLiftUm'],retreat=v['nominalEqualRetreatUm'],xyzMm=xyz,nativeSignedMoveSHA256=sha(backend.canonical(xyz))))
    parts,libs=backend.read_sources(repo,locked(TURN/'audit.py'))
    for name in ('native_geometry.py','page-markup.template','viewer.css'):backend.locked(COMMON/name)
    part95658=[l.split(maxsplit=14)[14] for l in parts['95658.dat'] if l.startswith('1 ')]
    need(part95658==['99550c01.dat','99617c01.dat'],'wrong original motor child refs')
    roots,geo,credits=backend.graphics(rows,parts)
    data=dict(roots=roots, geometry=geo, credits=credits, stages=stages, profile=profile, oldDirectPinsNotIncluded=[],
       sourceSHA256=sha(raw),palette=dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',libs['web/candidate-colors.ldr'],re.I)))
    code='\n'.join([json.loads(libs['web/native-presentation.json'])['library'],
         script(locked(BED/'bed-viewer.js'),(HERE/'step-view.js').read_text())])
    page=render(backend,data,backend.locked(COMMON/'page-markup.template'),backend.locked(COMMON/'viewer.css'),code,libs['web/vendor/THREE-LICENSE'])
    return page, dict(physicalPieces=239,roots=len(roots),attributedNativeBlocks=len(credits),stages=len(stages),stage0=stages[0]['nativeSignedMoveSHA256'],stageEnd=stages[-1]['nativeSignedMoveSHA256'],htmlSHA256=sha(page.encode()),browserExecuted=False)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',type=Path,required=True)
    g=a.add_mutually_exclusive_group(required=True)
    g.add_argument('--audit',action='store_true');g.add_argument('--output',type=Path)
    args=a.parse_args()
    try:
        if args.output is not None:
            need(args.output.parent.is_dir() and not args.output.exists() and not args.output.is_symlink(),'use a fresh path in a local review directory')
        page,report=build(args.repo)
        if args.output is not None:
            with args.output.open('x',encoding='utf-8',newline='\n') as f:f.write(page)
        print(json.dumps(report,indent=2))
        return 0
    except (OSError,ValueError,KeyError,AssertionError,ImportError) as e:
        print('HOLD: '+str(e),file=sys.stderr)
        return 3
if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.exit(main())
