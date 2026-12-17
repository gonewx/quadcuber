#!/usr/bin/env python3
"""Build a temporary offline view of the verified 58-piece opposed common bed."""
import argparse
import ast
from hashlib import sha256
import html
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import os
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
COMMON=HERE.parent/'local-action-source/source/common'
BED=HERE.parents[1]/'turntable/opposed-common-bed-58'
STOCK='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
PINS={
 'audit-bed.py':'57c9c337530991a7e8c8e549f467ff620e99a8d590d83eeecf5904aa05ee2f64',
 'fixed-16-positions.json':'4c2c76da8650b7b6017fe3cfa1d5ce42e3a6a0835d7dc82075d6c503e58c1813',
 'common-bed.json':'90bcebc91f4e90e85fc9a08edeed589cd4c92d8b868d3d3d1463c180d0ed531c',
 'native_geometry.py':'c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9',
 'page-markup.template':'1672f58174128cd1199fce02c9e51451cac68aa2bbb483e32baa5c2eb8df7aa4',
 'viewer.css':'5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e',
}
LIB={
 'web/native-presentation.json':('9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79','3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b'),
 'web/candidate-colors.ldr':('fcbb3f76fc6bad407433cb8184504699c58cd082','30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1'),
 'web/vendor/THREE-LICENSE':('d33709fbf00f10b928bae20baf72a5c6da92d03a','4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454'),
}

def need(ok, why):
    if not ok: raise ValueError(why)
def sha(b): return sha256(b).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def locked(path):
    b=path.read_bytes()
    need(sha(b)==PINS[path.name], 'mismatch in pinned source '+path.name)
    return b.decode()
def native_key(k): return k.lower().replace(chr(92),'/')

def read_sources(repo, audit):
    # Read the shared stock list from the exact already verified audit; never execute its CLI.
    top=ast.parse(audit)
    def constant(k):
        vals=[n.value for n in top.body if isinstance(n,ast.Assign)
              and any(isinstance(t,ast.Name) and t.id==k for t in n.targets)]
        need(len(vals)==1,'missing exact common-bed audit variable '+k)
        return ast.literal_eval(vals[0])
    need(constant('COMMIT')==STOCK,'wrong common-bed stock origin')
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'','GIT_TERMINAL_PROMPT':'0',
          'GIT_NO_REPLACE_OBJECTS':'1','GIT_OPTIONAL_LOCKS':'0'}
    def git(*a):
        p=subprocess.run(['git','-C',str(repo),*a],env=env,capture_output=True,timeout=15)
        need(p.returncode==0,'missing exact approved local Git object; will not fetch')
        return p.stdout
    def verify(path,blob,hash_):
        need(git('rev-parse','--verify',STOCK+':'+path).decode().strip()==blob,'wrong native Git object')
        raw=git('cat-file','blob',blob)
        need(sha(raw)==hash_,'wrong native Git content')
        return raw.decode('utf-8-sig')
    mpd={}
    for path,blob,hash_,overwrite in constant('SOURCES'):
        here={}; k=None
        for line in verify(path,blob,hash_).splitlines():
            s=line.strip()
            if s.upper().startswith('0 FILE '):
                k=native_key(s[7:]); need(k not in here,'duplicate stock block '+k);here[k]=[]
            elif s.upper()=='0 NOFILE':
                k=None
            elif k is not None:
                here[k].append(s)
        for k,v in here.items():
            if overwrite or k not in mpd:mpd[k]=v
    return mpd,{k:verify(k,*v) for k,v in LIB.items()}

def graphics(placements, mpd):
    spec=spec_from_file_location('licensed_native_geometry',COMMON/'native_geometry.py')
    native=module_from_spec(spec);spec.loader.exec_module(native)
    np=native.np
    ats={}; visiting=set()
    def take(name):
        if name in ats:return
        need(name not in visiting,'native cyclic shape')
        visiting.add(name)
        data=mpd[name]
        who=[s for s in data if s.startswith('0 Author:')]
        lic=[s for s in data if s.startswith('0 !LICENSE')]
        allowed={'0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt',
                 '0 !LICENSE Licensed under CC BY 2.0 and CC BY 4.0 : see CAreadme.txt'}
        need(len(who)==len(lic)==1 and lic[0] in allowed and any('!LDRAW_ORG' in s for s in data),
             'missing or unknown LDraw attribution '+name)
        for s in data:
            if s.startswith('1 '):take(native_key(s.split(maxsplit=14)[14]))
        visiting.remove(name);ats[name]=[who[0],lic[0]]
    for row in placements.values(): take(row['partId']+'.dat')
    need(len(ats)==61,'stock recursive closure changed')
    blocks=[]
    for key in sorted(ats):
        ll=[]
        for line in mpd[key]:
            if line.startswith('1 '):
                f=line.split(maxsplit=14);line=' '.join([*f[:14],native_key(f[14])])
            ll.append(line)
        blocks.append('0 FILE '+key+'\n'+'\n'.join(ll)+'\n')
    geom=native.NativeGeometry(); roots={}
    for ident,r in sorted(placements.items()):
        q=np.asarray(r['rotationMatrix'],float);t=np.asarray(r['xyzMm'],float)/.4
        need(q.shape==(3,3) and np.isfinite(q).all() and t.shape==(3,) and np.isfinite(t).all()
             and abs(np.linalg.det(q)-1)<1e-7 and np.allclose(q.T@q,np.eye(3),atol=1e-7),'not the native proper rotation '+ident)
        root=' '.join(map(str,[1,7,*t,*q.ravel(),r['partId']+'.dat']))
        f=geom.frame(['0 FILE one-bed-root.ldr\n'+root+'\n',*blocks],'one-bed-root.ldr')
        need(f['instances']==1 and f['groups'] and all(len(g[2])==1 for g in f['groups']),
             'no actual source root geometry '+ident)
        roots[ident]=dict(part=r['partId'], xyzMm=r['xyzMm'], draw=f['groups'])
    return roots,geom.geometry,[[n,v] for n,v in sorted(ats.items())]

def render_page(raw,css,body,script,lic):
    raw=raw.replace('R8 裸台架五站','58件双侧共床').replace('R8 裸台架局部证据','58件双侧共床证据')
    old='按相机或取证姿态检视五个原生站点。中间站由原杠杆公式直接求值。这里没有连续动画、实物动作或解方，也不是三案整机演示。'
    need(raw.count(old)==1,'wrong common shell text')
    raw=raw.replace(old,'沿真实销和孔追踪左夹至右夹。屏蔽一根或两根低横只比较几何连接，不模拟拆卸、承载、转台或 D 层。')
    i=raw.index('<div class="select"><label for="version">')
    j=raw.index('</aside>',i)
    raw=raw[:i]+'''<fieldset id="bed-cuts"><legend>低横检查（只隐藏并从图中删除）</legend>
<label><input type="checkbox" data-bed-cut="bedCross:-8" disabled> 排除 Z−8 mm</label>
<label><input type="checkbox" data-bed-cut="bedCross:8" disabled> 排除 Z+8 mm</label>
</fieldset>
<p id="bed-result" class="version-note" role="status" aria-live="polite">等待本地绘制</p>
<div class="select"><label for="bed-route">查看完整销孔路径</label><select id="bed-route" disabled></select></div>
<div class="pose-controls"><button id="bed-prev" disabled>上一个连接件</button><button id="bed-next" disabled>下一个连接件</button></div>
<p id="bed-step" class="sample-note" aria-live="polite"></p><ol id="bed-route-parts" tabindex="0"></ol>
<p class="sample-note">青、橙代表两根低横，各自可完成拓扑路径；共用件为白黄色。高亮与端点标色是说明，不代表材料或接触力。</p>
''' + raw[j:]
    i=raw.index('<p>LDraw 原生')
    j=raw.index('</p>',i)
    raw=raw[:i]+'<p>原始网格为逐段署名的 LDraw CC BY 4.0 或 CC BY 2.0/4.0；署名随页面数据和下方列表，低横或颜色显示为本项目的独立审阅，不是 LEGO 官方搭建步骤。'+raw[j:]
    raw=raw.replace('<pre>{{LICENSE}}</pre>','<ol id="bed-credits"></ol><pre>{{LICENSE}}</pre>')
    p=json.dumps(body,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    safe=re.sub(r'</script',lambda _:r'<\/script',script,flags=re.I)
    for q,v in {'PAYLOAD':p,'SCRIPT':safe,'LICENSE':html.escape(lic),'CSS':css+'''
#bed-cuts{display:grid;gap:.6rem;margin-bottom:.6rem;border:1px solid #7d94a3;padding:.8rem}
#bed-route-parts{max-height:11rem;overflow:auto;font-size:.82rem;padding-left:1.45rem}
#bed-route-parts [aria-current=true]{background:#ffe7a1;color:#242222}
#bed-credits{max-height:14rem;overflow:auto;font-size:.82rem}
'''}.items():
        tag='{{'+q+'}}';need(raw.count(tag)==1,'wrong common token '+tag);raw=raw.replace(tag,v)
    return raw

def build(repo, src):
    fixed=json.loads(locked(src/'fixed-16-positions.json'))
    evidence=json.loads(locked(src/'common-bed.json'))
    added=evidence['addedGeometry']; upper={**fixed,**added}
    need(len(fixed)==16 and len(added)==42 and len(upper)==58 and evidence['oldVerifiedUpper16Unmodified']
         and evidence['noPathWhenBothCrossBracesRemoved'] and evidence['noExternalPlatformReactionAssumption']
         and evidence['rigidUnintendedOverlap']=={}, 'not the frozen independent 58 stock pieces')
    links=[]
    for field,count in [('oldTruePortControls',20),('nativeNearAxisAndWallTests',54)]:
        measurements=evidence[field]
        need(len(measurements)==count,'wrong verified joint roster')
        for tag,measurement in sorted(measurements.items()):
            pin,receiver=tag.split('/')
            need(pin in upper and receiver in upper and upper[pin]['partId'] in ('2780','6558'),'synthetic adjacency')
            if field=='nativeNearAxisAndWallTests':
                need(measurement['axis']=='Y' and measurement['receiverID']==upper[receiver]['partId']
                     and not any(measurement['axisCoreInActualPinSpanMm'])
                     and all(measurement['R2p7GenuineCircularWallCrossingsMm']),'unverified native receiver')
            links.append([pin,receiver])
    need(len(set(map(frozenset,links)))==74,'native joint duplicates')
    mpd,lib=read_sources(repo,locked(src/'audit-bed.py'))
    for n in ('native_geometry.py','page-markup.template','viewer.css'):locked(COMMON/n)
    roots,geo,credits=graphics(upper,mpd)
    js='\n'.join([json.loads(lib['web/native-presentation.json'])['library'],(HERE/'graph.js').read_text(),(HERE/'bed-viewer.js').read_text()])
    payload=dict(roots=roots,geometry=geo,credits=credits,edges=links,reference=evidence['mechanicalGraphUsesBothCrossBracesSeparately_TestRoutes'],
       bedSHA256=PINS['common-bed.json'], palette=dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',lib['web/candidate-colors.ldr'],re.I)))
    page=render_page(locked(COMMON/'page-markup.template'),locked(COMMON/'viewer.css'),payload,js,lib['web/vendor/THREE-LICENSE'])
    return page,dict(state='OFFLINE_NATIVE_PREVIEW_BROWSER_PENDING',assemblySHA256=PINS['common-bed.json'],nativeGraphSHA256=sha(canonical(links)),
      physicalInstances=len(roots),fixedUpperInstances=len(fixed),nativePinsAndReceiverLinks=len(links),nativeDrawSlots=sum(len(x['draw']) for x in roots.values()),
      attributedGeometryClosure=len(credits),ccBy2And4=[x[0] for x in credits if '2.0' in x[1][1]],htmlSHA256=sha(page.encode()),
      realBrowserExecuted=False,physicalHoldVerified=False,DVerified=False,wholeMachine=False)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo',required=True,type=Path);cli.add_argument('--bed-source',type=Path,default=BED)
    op=cli.add_mutually_exclusive_group(required=True)
    op.add_argument('--audit',action='store_true');op.add_argument('--output',type=Path)
    cfg=cli.parse_args()
    try:
        if cfg.output is not None:
            need(cfg.output.parent.is_dir() and not cfg.output.exists() and not cfg.output.is_symlink(),
                 'output must be a new local temp review file')
        page,report=build(cfg.repo,cfg.bed_source)
        if cfg.output is not None:
            with cfg.output.open('x',encoding='utf8',newline='\n') as f:f.write(page)
        print(json.dumps(report,indent=2))
        return 0
    except (OSError,ValueError,ImportError,KeyError,subprocess.TimeoutExpired) as e:
        print('HOLD: '+str(e),file=sys.stderr)
        return 3
if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.exit(main())
