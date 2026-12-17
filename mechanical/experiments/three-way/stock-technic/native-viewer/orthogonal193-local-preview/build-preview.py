#!/usr/bin/env python3
"""Build the exact independent 193 part transfer coupon using the existing stock renderer."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import inspect
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
BED=HERE.parent/'opposed-bed58-local-preview'
COMMON=HERE.parent/'local-action-source/source/common'
TURN=HERE.parents[1]/'turntable'
RISER=TURN/'125-riser-orthogonal-transfer'
ORTHO=TURN/'125-orthogonal-stock-stage'
PIN={
 BED/'build-preview.py':'4e444e2b8dbd2ff18070e57668325e2f46191c077fc9a8714c901e06865b8b43',
 BED/'bed-viewer.js':'367bfdaf13776d85ded56af9bfc1dc4ab582c6390deede3c4a2ff7430e1da9f8',
 RISER/'audit.py':'14444409e9b9cedb931f020c23eea2fbd2a5622fb9f5a25571c49cb1190b270c',
 RISER/'locked-125-and-guide.json':'27e40fb05ad6e8fbd290ff302353fa493f2462cd33e84c2b874296578453b70b',
 RISER/'witness.json':'ce8af908097a70cd3ce8b9640e7077d033cf7037abb6e4fafc6eccf899e0702c',
 ORTHO/'witness.json':'89afc6eb043cc07e6be88b42a2ad787ff93bddd4a92dc92a716185df14788cb9',
 ORTHO/'locked-base-125.json':'d33417c53a940bc4522a9ff842bf6c23410ebdba67f52a8607ce14ce16b61a5f',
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
    check=sub_once(check,"len(ats)==61", "len(ats)==171")
    exec(compile(check,str(p)+' (193 attribution count specialization)','exec'),backend.__dict__)
    return backend

def positions(placement, witness, ortho, old125):
    names=('upperAndBed58','stockVerticalRotor33','migrationAndZ','ZGuide')
    need(set(old125)==set(names) and all(old125[k]==placement[k] for k in names),
         'older fixed 125 placements no longer equal the frozen version')
    need(witness['pinnedOrthogonalWitnessSHA256']==PIN[ORTHO/'witness.json'] and
         witness['frozen125andGuidePositionsSHA256']==PIN[RISER/'locked-125-and-guide.json']
         and ortho['previous125Digest']==PIN[ORTHO/'locked-base-125.json'],'source handoff chain mismatch')
    base={k:v for group in names for k,v in placement[group].items()}
    need(len(base)==125,'frozen 125 root roster mismatch')
    removed=witness['originalDirectJawPinsOnlyRemovedForNewOverlay']
    need(set(removed)=={f'{s}:fixed:{x}' for s in (-1,1) for x in (56,88)}
         and all(base[k]['partId']=='2780' for k in removed),'unknown original pin exclusion')
    old={k:v for k,v in base.items() if k not in removed}
    mv=old.pop('nativeMotor')
    need(mv['partId']=='95658','wrong type at real motor split')
    old['B:fixedShell']={**mv,'partId':'99550c01'}
    old['B:movingHub']={**mv,'partId':'99617c01'}
    jaws=('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')
    profile={f'{s}:{k}':[s,0,s] for s in (-1,1) for k in jaws}
    need(set(profile)<=set(old),'old real jaw root missing')
    need(set(placement['orthRootedEachSide'])=={'-1','1'},'orthogonal side mismatch')
    for s,v in placement['orthRootedEachSide'].items():
        need(len(v)==14 and 'stageX' in v and 'stageZ' in v,'true 14 guide roots per side missing')
        for k,r in v.items():
            ident=f'{s}:ORTH:{k}'
            need(ident not in old,'duplicate actual placement')
            old[ident]=r
            if not k.startswith(('fx:','axleX:')):
                n=int(s);profile[ident]=[n,0,n if k=='stageZ' else 0]
    riser=witness['newRiserPositions']
    need(len(riser)==44 and witness['sourceCount125Plus28OrthMinus4NamedOldDirectPinsPlus44Riser']==193
        and not set(riser)&set(old),'wrong installed riser instances')
    for k,v in riser.items():
        n=int(k.split(':',1)[0]);old[k]=v;profile[k]=[n,0,n]
    trial=witness['sameFinishedRiserBothSignedSidesForwardAndReverseAlongIdealOneOne']
    need(trial==dict(jointSamplesEachWay=41,onlyNewCrossings={},noProgrammedA=True),
         'only the 41 real signed same-source samples are supported')
    need(len(old)==194 and len(profile)==70 and all(k not in profile for k in ('B:movingHub','B:fixedShell')),
         'moving/fixed subset mismatch')
    return dict(sorted(old.items())),dict(sorted(profile.items())),removed

def route(source, profile, canonical):
    keys=[]
    # Use the original explicitly sampled i×.025 mm recurrence; no interpolation or extrapolation.
    for i in range(41):
        distance=i*.025
        xyz={k:[round(x[0]+x[1]*distance,8) for x in zip(source[k]['xyzMm'],axis)]
             for k,axis in profile.items()}
        keys.append(dict(index=i, offsetMicrometres=25*i, nativeSignedMoveSHA256=sha(canonical(xyz)), xyzMm=xyz))
    need(len({x['nativeSignedMoveSHA256'] for x in keys})==41,'duplicate pose evidence')
    return keys

def script(shared_js,over):
    rest=over
    pieces={
      'GEOMETRY':span(shared_js,' const rgba=', ' function hold('),
      'CAMERA':span(shared_js,' function fit(', ' const mm='),
      'SCENE':span(shared_js,'  renderer=new THREE.WebGLRenderer','  for(const c of boxes)c.addEventListener'),
    }
    pieces['SCENE']=sub_once(pieces['SCENE'],'58件原厂双侧共床网格','193件正交退让原厂局部网格')
    for label,text in pieces.items():rest=sub_once(rest,'/* SHARED_58_'+label+' */',text)
    return rest

def render(backend, data, raw, css, jsc, lic):
    # Use the same 58 stock shell and replace only this model's labels and input panel.
    page=backend.render_page(raw,css,data,jsc,lic)
    page=page.replace('58件双侧共床', '193件正交退让')
    page=sub_once(page,'沿真实销和孔追踪左夹至右夹。屏蔽一根或两根低横只比较几何连接，不模拟拆卸、承载、转台或 D 层。',
      '检查左右各自的名义 X/Z 退让。41个实际CAD样点，无A、机械端锁、扭矩或真实D。此图是局部不是整机。')
    start=page.index('<fieldset id="bed-cuts">')
    stop=page.index('</aside>',start)
    page=page[:start]+'''<p id="orth-status" class="version-note" role="status" aria-live="polite">等待本地画布</p>
<div class="pose-controls"><button id="orth-prev" disabled>返回一站</button><span id="orth-counter">0.000 mm</span><button id="orth-next" disabled>退让一站</button></div>
<p>每站：中间台沿 X；Z台、两层旧夹与新立件沿 X 和 Z。左右向外相反，Y 不动。每轴0.000–1.000 mm，不作连续插值。</p>
<p>原125关夹由四枚固定销定位，本193覆盖明确不装这四枚旧销；0 mm 不是已锁。旧B定子与转子都不转，未验证装方或承力。</p>
''' +page[stop:]
    a='原始网格为逐段署名的 LDraw CC BY 4.0 或 CC BY 2.0/4.0；署名随页面数据和下方列表，低横或颜色显示为本项目的独立审阅，不是 LEGO 官方搭建步骤。'
    b='原始网格逐段署名；CC BY 4.0 或 CC BY 2.0/4.0。颜色只突出图中已有的移动组，不代表实体颜色、载荷或 LEGO 官方步骤。'
    return sub_once(page,a,b)

def build(repo):
    backend=shared()
    inputs=[json.loads(locked(p)) for p in (RISER/'locked-125-and-guide.json',RISER/'witness.json',ORTHO/'witness.json',ORTHO/'locked-base-125.json')]
    rows,profile,removed=positions(*inputs)
    stages=route(rows,profile,backend.canonical)
    parts,libs=backend.read_sources(repo,locked(RISER/'audit.py'))
    for name in ('native_geometry.py','page-markup.template','viewer.css'):backend.locked(COMMON/name)
    part95658=[l.split(maxsplit=14)[14] for l in parts['95658.dat'] if l.startswith('1 ')]
    need(part95658==['99550c01.dat','99617c01.dat'],'wrong original motor child refs')
    roots,geo,credits=backend.graphics(rows,parts)
    data=dict(roots=roots, geometry=geo, credits=credits, stages=stages, profile=profile, oldDirectPinsNotIncluded=removed,
       sourceSHA256=PIN[RISER/'witness.json'],palette=dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',libs['web/candidate-colors.ldr'],re.I)))
    code='\n'.join([json.loads(libs['web/native-presentation.json'])['library'],
         script(locked(BED/'bed-viewer.js'),(HERE/'step-view.js').read_text())])
    page=render(backend,data,backend.locked(COMMON/'page-markup.template'),backend.locked(COMMON/'viewer.css'),code,libs['web/vendor/THREE-LICENSE'])
    return page,dict(status='193_LOCAL_DISCRETE_SOURCE_BROWSER_PENDING', frozenRiserWitnessSHA256=PIN[RISER/'witness.json'],
        riserSourceRevision='70cb321 (riser source integration; numerical placements pinned separately)',
        physicalPieces=193, trueDrawRoots=194, fixedRoots=124, XOnlyMovingRoots=sum(y[2]==0 for y in profile.values()),
        XZMovingRoots=sum(y[2]!=0 for y in profile.values()), countMovingRoots=len(profile), removed=removed,
        stockAttributedBlocks=len(credits), ccBy2And4=[r[0] for r in credits if '2.0' in r[1][1]],
        actualSampleCount=41, nativeScheduleSHA256=sha(backend.canonical(stages)),
        sampleSHA256=[stages[i]['nativeSignedMoveSHA256'] for i in (0,1,20,40)],
        htmlSHA256=sha(page.encode()),browserExecuted=False,hasRealAMotorCommand=False,DVerified=False,canOperateRobot=False)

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
