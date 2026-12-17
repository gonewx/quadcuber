#!/usr/bin/env python3
"""Independent 95658 empty 33 preview. Builds only an offline local HOLD coupon."""
import argparse
from hashlib import sha256
import html
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
COMMON = HERE.parent/'local-action-source/source/common'
DIRECT = HERE.parents[1]/'turntable/direct-95658-fourface'
REFS = DIRECT/'empty33-refs'
CONTRACT = HERE.parent/'empty33-render-contract'
SOURCE = 'c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
GIT = {'web/native-presentation.json':('9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79','3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b'),
       'web/candidate-colors.ldr':('fcbb3f76fc6bad407433cb8184504699c58cd082','30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1'),
       'web/vendor/THREE-LICENSE':('d33709fbf00f10b928bae20baf72a5c6da92d03a','4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454')}
PINS = ((COMMON/'native_geometry.py','c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9'),
        (COMMON/'page-markup.template','1672f58174128cd1199fce02c9e51451cac68aa2bbb483e32baa5c2eb8df7aa4'),
        (COMMON/'viewer.css','5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e'),
        (REFS/'refs-only.py','10503e39b9c85c64877c24d2ab56ffe4335002604079fe48d314edf24d9fee1e'),
        (CONTRACT/'render-tap.js','d9a2d7a756e49248cb546c0f726216153112afa8c137cc101cfd9db124c4a752'))
PROOF = DIRECT/'empty33-five-stations/actual-five-source.json'
CASE, ROTOR = '99550c01-case', '99617c01-rotor'
FIXED = {CASE,'statorSill','ear:16.0','ear:32.0'}

def sha(b):
    return sha256(b).hexdigest()

def stable(x):
    return sha(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def need(ok, why):
    if not ok:
        raise ValueError(why)

def locked(path, expected):
    raw=path.read_bytes()
    need(sha(raw)==expected, f'unknown source {path.name}')
    return raw.decode('utf-8')

def mod(path, name):
    s=spec_from_file_location(name,path)
    obj=module_from_spec(s)
    s.loader.exec_module(obj)
    return obj

def git_sources(repo):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'','GIT_TERMINAL_PROMPT':'0',
         'GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1'}
    def get(*args):
        p=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=12)
        need(p.returncode==0,'missing private local Git object; no fetch')
        return p.stdout
    out={}
    for name,(blob,hash_) in GIT.items():
        need(get('rev-parse','--verify',f'{SOURCE}:{name}').decode().strip()==blob,'proof Git identity changed: '+name)
        raw=get('cat-file','blob',blob)
        need(sha(raw)==hash_,'proof Git bytes changed: '+name)
        out[name]=raw.decode()
    return out

def original_placements(refs, ref, lock, bus, np):
    roots=[]
    for r in lock['rows']:
        k,p,c,t,m=(r[x] for x in ('id','part','color','xyzLdu','matrixRowMajor'))
        t,q=np.array(t,dtype=float),np.array(m,dtype=float).reshape(3,3)
        if k=='nativeMotor':
            need(np.array_equal(t,[0,0,0]) and np.array_equal(q@[1,0,0],[0,1,0]),'fixed motor basis changed')
            roots += [(CASE,bus[0][-1],c,t,q),(ROTOR,bus[1][-1],int(bus[1][1]),t,q)]
        else:
            roots.append((k,p,c,t,q))
    need(len(roots)==len({x[0] for x in roots})==34 and FIXED <= {x[0] for x in roots},'wrong native root set')
    def pack(seq):
        q=np.round(seq,9)
        return np.where(q==0,0.,q).tolist()
    poses=[]
    for index,deg in enumerate((0,22.5)):
        a=np.deg2rad(deg)
        co,si=np.cos(a),np.sin(a)
        basis=np.array([[co,0,si],[0,1,0],[-si,0,co]])
        rows=[]
        for ident,part,color,t,q in roots:
            v,m=(t,q) if ident in FIXED else (basis@t,basis@q)
            rows.append(dict(id=ident,part=part,color=color,posLdu=pack(v),rotationRowMajor=pack(m.ravel())))
        need(stable(rows)==ref['levels'][index]['posePlacementSHA256'],'bound original pose differs; no substitution')
        need(stable([r for r in rows if r['id'] in FIXED])==ref['fixedRows'],'fixed rows changed')
        poses.append(rows)
    return poses

def indexed_poses(poses, parts, compile_mesh, native_code):
    # Reuse the exact parser per signed root; retain its input identity through all inner color groups.
    # No shape reconstruction, identification by color, or change to the shipped compiler.
    names=set()
    def closure(name):
        if name in names:
            return
        names.add(name)
        for line in parts[name]:
            if line.startswith('1 '):
                closure(native_code(line.split(maxsplit=14)[14]))
    for r in poses[0]: closure(r['part'])
    need(len(names)==148,'stock input closure changed')
    def block(key):
        rows=[]
        for line in parts[key]:
            if line.lstrip().startswith('1 '):
                row=line.split(maxsplit=14)
                line=' '.join([*row[:14],native_code(row[14])])
            rows.append(line)
        return '0 FILE '+key+'\n'+'\n'.join(rows)+'\n'
    blocks=[block(n) for n in sorted(names)]
    sides=[]
    for frame in poses:
        keys={};groups=[];by_id={}
        for row in frame:
            ident=row['id']
            line=' '.join(str(n) for n in (1,row['color'],*row['posLdu'],*row['rotationRowMajor'],row['part']))
            piece=compile_mesh.frame(['0 FILE empty33-one.ldr\n'+line+'\n',*blocks],'empty33-one.ldr')
            need(piece['instances']==1 and piece['groups'], 'missing real native body '+ident)
            slots=[]
            for gid,color,xforms in piece['groups']:
                need(len(xforms)==1,'unexpected intra-part bucket for '+ident)
                key=(gid,color)
                if key not in keys:
                    keys[key]=len(groups)
                    groups.append([gid,color,[]])
                ix=keys[key]
                slots.append([ix,len(groups[ix][2])])
                groups[ix][2].append(xforms[0])
            by_id[ident]=slots
        sides.append((groups,by_id))
    g0,s0=sides[0];g1,s1=sides[1]
    allslots=[tuple(slot) for slots in s0.values() for slot in slots]
    need(s0==s1 and len(allslots)==len(set(allslots))==sum(len(g[2]) for g in g0)==sum(len(g[2]) for g in g1),'unstable or duplicate live bucket slots')
    need([g[:2] for g in g0]==[g[:2] for g in g1],'stock geometry buckets changed between poses')
    moves=[]; fixed=[]
    for ident,slots in s0.items():
        changed=[]
        for i,j in slots:
            if g0[i][2][j]!=g1[i][2][j]:
                changed.append((i,j))
                moves.append([i,j,g1[i][2][j]])
        need((not changed if ident in FIXED else len(changed)==len(slots)), 'unexpected fixed or moving native row '+ident)
        if ident in FIXED: fixed.append(ident)
    return dict(groups=g0,slots=s0,nextMoving=moves,attributions=[
        [key, [line for line in parts[key] if line.startswith(('0 Author:', '0 !LICENSE'))]] for key in sorted(names)
    ],fixedIDs=sorted(fixed))

def template(markup, css, d, js, license_):
    def single(old, new):
        nonlocal markup
        need(markup.count(old)==1,'pinned source markup insertion mismatch')
        markup=markup.replace(old,new)
    markup=markup.replace('R8 裸台架五站','95658 原厂33件空盘').replace('R8 裸台架局部证据','95658 单试件证据')
    single('按相机或取证姿态检视五个原生站点。中间站由原杠杆公式直接求值。这里没有连续动画、实物动作或解方，也不是三案整机演示。',
           '可拖动观察并手动选一次原生空盘角位：0° → +22.5°。无方、不控硬件；不是 D 层、整机或解方。')
    start=markup.index('<div class="select"><label for="version">')
    end=markup.index('</aside>',start)
    ref=d['meta']
    attrs=' '.join(f'{k}="{html.escape(v,quote=True)}"' for k,v in {
        'data-trial-key':ref['trialKey'],'data-route-sha256':ref['route'],
        'data-from-sha256':ref['poses'][0], 'data-target-sha256':ref['poses'][1]}.items())
    markup=markup[:start]+('''<div class="version-note">56 mm 项目 · 空载对照，无魔方</div>
<div class="pose-controls"><span id="pose-counter">未绘制</span>
<button type="button" data-qc-empty33-next '''+attrs+''' disabled>下一点：+22.5°（无方）</button></div>
<div class="sample-note"><p>一次点击仅切换该试件的真实数字角位。失败或版本不符时保持最后确认的姿态。</p></div>
<details><summary>数据来源及原厂归属</summary><p>原厂数据来自同仓固定 c5835d stock MPD，已验证 148 个 LDraw 几何段。几何索引及逐段作者/许可见本机页面内置数据。</p></details>
''')+markup[end:]
    nl=markup.index('<p>LDraw 原生')
    nr=markup.index('</p>',nl)
    markup=markup[:nl]+'<p>仅使用原始 148 个可追溯 LDraw CC BY 4.0 段，页面内数据含逐段作者和原许可。LEGO 商标归 LEGO Group，与本审阅无关联。'+markup[nr:]
    djson=json.dumps(d,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    js=re.sub(r'</script',lambda _: r'<\/script',js,flags=re.I)
    for key,text in {'CSS':css,'PAYLOAD':djson,'SCRIPT':js,'LICENSE':html.escape(license_)}.items():
        single('{{'+key+'}}',text)
    return markup

def build(repo):
    loads={p:locked(p,h) for p,h in PINS}
    ref=mod(CONTRACT/'contract.py','empty33_click').exact_proof(PROOF)
    refs=mod(REFS/'refs-only.py','locked_empty33_refs')
    source=git_sources(repo)
    parts,bus=refs.read_git_stock(repo)
    base=refs.read_reference_lock()
    refs.closure(parts,base['rows'],bus)
    compiler=mod(COMMON/'native_geometry.py','locked_native_index')
    poses=original_placements(refs,ref,base,bus,compiler.np)
    ng=compiler.NativeGeometry()
    indexed=indexed_poses(poses,parts,ng,compiler.code)
    touch=mod(CONTRACT/'contract.py','empty33_witness_plan')
    data=dict(indexed, geometry=ng.geometry,
              palette=dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',source['web/candidate-colors.ldr'],re.I)),
              meta=dict(scope=touch.SCOPE,trialKey=touch.TRIAL,route=ref['route'],poses=[p['posePlacementSHA256'] for p in ref['levels'][:2]],
                        fixedRows=ref['fixedRows'],fixedCase=ref['fixedCase'],
                        relative=[p['jointMatrixInFixedOemCaseRowMajor'] for p in ref['levels'][:2]]))
    js='\n'.join([json.loads(source['web/native-presentation.json'])['library'],loads[CONTRACT/'render-tap.js'],
                  (HERE/'preview.js').read_text()])
    body=template(loads[COMMON/'page-markup.template'],loads[COMMON/'viewer.css'],data,js,source['web/vendor/THREE-LICENSE'])
    return body,dict(
        status='BUILT_SOURCE_BACKED_BROWSER_PENDING', rootRows=34, physicalParts=33, fixedNativeIds=data['fixedIDs'],
        stockAttributedBlocks=len(data['attributions']), totalDrawSlots=sum(len(x[2]) for x in data['groups']),
        movedSlots=len(data['nextMoving']), statorSlots=data['slots'][CASE], rotorSlots=data['slots'][ROTOR],
        poseSHA256=data['meta']['poses'], sourceIdMapSHA256=stable(data['slots']),
        htmlSha256=sha(body.encode()), browserExecuted=False, physicalDVerified=False, fullActionGateEligible=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--audit',action='store_true',help='validate the build but write no HTML')
    g.add_argument('--output',type=Path,help='new local path; never overwritten')
    a=p.parse_args()
    try:
        if a.output is not None:
            need(not a.output.exists() and not a.output.is_symlink() and a.output.parent.is_dir(),'use a fresh path in an existing local review directory')
        out,report=build(a.repo)
        if a.output is not None:
            with a.output.open('x',encoding='utf-8',newline='\n') as f:
                f.write(out)
        print(json.dumps(report,indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError,ImportError,subprocess.TimeoutExpired) as e:
        sys.stderr.write('HOLD: '+str(e)+'\n')
        return 3

if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.exit(main())
