#!/usr/bin/env python3
"""Original 11478 poses, independent 56 mm geometric cube and historical four-arm stock reference."""
from hashlib import sha256, sha1
from html import escape
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import argparse
import collections
import json
import os
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
VIEW=HERE.parent
COMMON=VIEW/'local-action-source/source/common'
COUPON=VIEW.parent/'four-arm/11478-flat-jaw'
HIST='dd9887f89cb694b91a218a5c93368be3f4a5aa34'
BASE='mechanical/inputs/baseline-machine-899.mpd'
PINS={
    'native_geometry.py':'c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9',
    'page-markup.template':'1672f58174128cd1199fce02c9e51451cac68aa2bbb483e32baa5c2eb8df7aa4',
    'viewer.css':'5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e',
    'OEM-11478-jaw-local-poses.mpd':'2fd66ac36eace5cd039c8587972dbb1d4dbdd7c7aaf83fa07b72dd5e911a4f57',
    'report.json':'2c602f82310d722e49a5b31a0109ab695e12a8d96d2170b081a24043ec03588f',
}
OBJECTS={
 BASE:('9ea870fb6f97c9602452e3d921e5938b91e83e79','5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'),
 'web/native-presentation.json':('9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79','3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b'),
 'web/candidate-colors.ldr':('fcbb3f76fc6bad407433cb8184504699c58cd082','30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1'),
 'web/vendor/THREE-LICENSE':('d33709fbf00f10b928bae20baf72a5c6da92d03a','4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454'),
}
VIEW_NAMES=[
 ('OEM-11478-close.ldr','名义闭位','未验夹力／对层；展示10件真夹头'),
 ('OEM-11478-open8.ldr','名义双侧开 8 mm','只是原样点，不是驱动实程'),
 ('OEM-11478-open8-roll45-REJECT.ldr','红例：8 mm / +45°碰方','严格穿入下界 2.328 mm，阻断退回；红色小点是原审计碰撞坐标'),
 ('OEM-11478-open8-axial10-park.ldr','停位对照：开8 mm／轴向退10 mm','仅该停位及局部名义余量；没有到达路径'),
 ('OEM-11478-open12p5-park.ldr','停位对照：开12.5 mm','仅该停位及局部名义余量；没有到达路径'),
]
ALLOWED_LIC={
 '0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt',
 '0 !LICENSE Licensed under CC BY 2.0 and CC BY 4.0 : see CAreadme.txt',
 '0 !LICENSE Redistributable under CCAL version 2.0 : see CAreadme.txt',
}
def sha(b): return sha256(b).hexdigest()
def need(b,why):
    if not b:raise ValueError(why)
def pin(file):
    b=file.read_bytes(); need(sha(b)==PINS[file.name],'not the verified source '+file.name)
    return b
def git(repo):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'','GIT_TERMINAL_PROMPT':'0',
        'GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1'}
    def command(*a):
        r=subprocess.run(['git','-C',str(repo),*a],env=env,capture_output=True,timeout=18)
        need(r.returncode==0,'exact local historical Git object missing; no fallback')
        return r.stdout
    out={}
    for file,(obj,h) in OBJECTS.items():
        need(command('rev-parse','--verify',f'{HIST}:{file}').decode().strip()==obj,'historical Git object mismatch')
        raw=command('cat-file','blob',obj)
        need(sha(raw)==h,'historical source SHA mismatch')
        out[file]=raw.decode('utf-8-sig')
    return out
def key(s): return s.strip().lower().replace(chr(92),'/')
def sections(text):
    all={};k=None
    for line in text.splitlines():
        s=line.strip()
        if s.upper().startswith('0 FILE '):
            k=key(s[7:]);need(k not in all,'duplicate original subfile '+k);all[k]=[]
        elif s.upper()=='0 NOFILE':k=None
        elif k is not None:all[k].append(s)
    return all
def part(line):return key(line.split(maxsplit=14)[14])
def attrs(lines):
    a=[l for l in lines if l.startswith('0 Author:')]; z=[l for l in lines if l.startswith('0 !LICENSE')]
    if len(a)==len(z)==1 and z[0] in ALLOWED_LIC and any(l.startswith('0 !LDRAW_ORG') for l in lines):return a+z
    return None
def closure(k,blocks):
    seen=set()
    def get(k):
        if k in seen:return
        need(k in blocks,'missing local dat '+k)
        seen.add(k)
        for l in blocks[k]:
            if l.startswith('1 '):get(part(l))
    get(k);return seen
def flatten(k,seq):
    out=[]
    for l in seq:
        if l.startswith('1 '):
            w=l.split(maxsplit=14);l=' '.join(w[:14]+[part(l)])
        out.append(l)
    return '0 FILE '+k+'\n'+'\n'.join(out)+'\n'
def manifest(repo):
    fil=pin(COUPON/'OEM-11478-jaw-local-poses.mpd');rep=pin(COUPON/'report.json')
    needed={'OEM-11478-jaw-local-poses.mpd':('1c6ea12921e0eb57b52a9316b8df17558499eab1',fil),
            'report.json':('620bdc7c6afba8c4c6eff22096ed9f1a1fa9a9fe',rep)}
    for (blob,raw) in needed.values():need(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob,'280b641 content pin')
    report=json.loads(rep)
    fetched=git(repo); geom=sections(fetched[BASE]); oldRoot='machine_working-899.ldr'
    need(next(iter(geom))==oldRoot,'wrong 899 historic root')
    oldSource=[l for l in geom[oldRoot] if l.startswith('1 ')]
    need(len(oldSource)==899,'historic baseline root count changed')
    oldFiltered=[];excluded=[];oldClosure=set();owner={}
    for l in oldSource:
        k=part(l)
        if k not in owner:owner[k]=closure(k,geom)
        unclear=sorted(u for u in owner[k] if not attrs(geom[u]))
        if unclear:
            excluded.append({'id':k,'reason':unclear});continue
        oldFiltered.append(l);oldClosure.update(owner[k])
    need(collections.Counter(r['id'] for r in excluded)=={'geekservo.dat':4,'50945_nominal.dat':8,'62462.dat':1}
         and len(oldFiltered)==886 and len(oldClosure)==283,'new baseline permission gap, do not guess')
    model=sections(fil.decode()); need(list(model)==[key(n) for n,_,_ in VIEW_NAMES],'wrong five confirmed pose identities')
    stableIds=None
    sourceShapes=[];pose_records=[];couponClosure=set()
    witness=report['nominal_open_only8_empty_roll45_has_strict_target_layer_intersection']['45.0']
    need(witness['tri']==465 and witness['instance']=='-1:contact' and 2.32<witness['interior_depth_lower_mm']<2.34,'different red witness')
    for label,title,note in VIEW_NAMES:
        k=key(label);doc=model[k];ids={};ref=[];target=None
        guide=[l for l in doc if l.startswith(('2 ','4 '))]
        need(len(guide)==30 and sum(x.startswith('4 10000 ') for x in guide)==6,'bad original 56 mm overlay')
        for l in guide:
            pts=list(map(float,l.split()[2:]));need(len(pts)%3==0 and all(abs(x)<=70 for x in pts),'changed 56 mm scale')
        for l in doc:
            if l.startswith('0 // '):target=l[5:].strip()
            if l.startswith('1 '):
                need(target and target not in ids,'native instance ID missing or repeated')
                w=l.split(maxsplit=14);ids[target]={'part':part(l),'color':w[1],
                    'posLdu':[float(x) for x in w[2:5]], 'rotationRowMajor':[float(x) for x in w[5:14]]}
                ref.append(l); target=None
        need(len(ids)==10 and collections.Counter(v['part'] for v in ids.values())=={'11478.dat':4,'32523.dat':2,'32054.dat':4},'wrong 10 original parts')
        idMap={k:v['part'] for k,v in ids.items()}
        need(stableIds is None or stableIds==idMap,'instance or variant substitution')
        stableIds=idMap
        for u in set(idMap.values()):couponClosure.update(closure(u,geom))
        for name,rec in ids.items():
            if k.endswith('-close.ldr'):
                p=report['exact_closed_transforms'][name]
                need(p['part']==rec['part'] and all(abs(v*.4-u)<1e-8 for v,u in zip(rec['posLdu'],p['origin']))
                     and rec['rotationRowMajor']==[float(x) for row in p['orientation'] for x in row],'root differs from original native witness')
        sourceShapes.append((k,ref))
        pose_records.append({'key':k,'title':title,'note':note,'roots':ids,'status':'REJECT' if 'reject' in k else 'HOLD'})
    need(all(attrs(geom[k]) for k in couponClosure),'candidate closure has unknown asset attribution')
    allParts=oldClosure|couponClosure
    librarySpec=spec_from_file_location('native_geometry',COMMON/'native_geometry.py')
    mod=module_from_spec(librarySpec);librarySpec.loader.exec_module(mod)
    native=mod.NativeGeometry()
    blocks=[flatten(x,geom[x]) for x in sorted(allParts)]
    for record,(k,ref) in zip(pose_records,sourceShapes):
        indexed=native.frame([flatten(k,ref),*blocks],k)
        need(indexed['instances']==10,'candidate mesh population changed')
        record['groups']=indexed['groups']
    baseline=native.frame([flatten(oldRoot,oldFiltered),*blocks],oldRoot)
    need(baseline['instances']==886,'covered baseline root count wrong')
    data=dict(couponSHA=sha(fil),baselineSHA=OBJECTS[BASE][1],cubeEdgeMm=56,frames=pose_records,
        baseline=baseline,geometry=native.geometry,excluded=dict(collections.Counter(x['id'] for x in excluded)),
        witness={'sourceTriangle':witness['tri'],'nativeInstance':witness['instance'],'sourcePointMm':witness['point'],
                 'interiorDepthLowerMm':witness['interior_depth_lower_mm']},
        credits=[[n,attrs(geom[n])] for n in sorted(allParts)],
        palette=dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',fetched['web/candidate-colors.ldr'],re.I)))
    return data,fetched

def page(data,lib):
    html=pin(COMMON/'page-markup.template').decode()
    css=pin(COMMON/'viewer.css').decode()
    def one(old,new):
        nonlocal html
        need(html.count(old)==1,'base template contract changed')
        html=html.replace(old,new,1)
    html=html.replace('R8 裸台架五站','11478 薄夹与独立基线').replace('原厂R8裸台架五站','11478 薄夹五态')
    one('按相机或取证姿态检视五个原生站点。中间站由原杠杆公式直接求值。这里没有连续动画、实物动作或解方，也不是三案整机演示。',
      '左窗是未装车的 11478 十件夹头，五个原厂 CAD 快照独立选择。右窗可看 56 mm 贴纸方或旧四臂基线；两个镜头可以分别拖动。')
    one('<span id="status-badge" class="hold"></span>','<span id="status-badge" class="hold">HOLD · 薄夹局部，未装整机</span>')
    i=html.index('<div id="families"')
    j=html.index('<details class="notices">',i)
    html=html[:i]+'''<div class="dual-workspace">
<section class="viewport" aria-labelledby="jaw-title">
<div class="stage-head"><div><h2 id="jaw-title">11478 薄夹五态</h2><label for="jaw-pose">独立样点</label>
<select id="jaw-pose" disabled><option value="oem-11478-close.ldr">名义闭位</option><option value="oem-11478-open8.ldr">名义开8 mm</option><option value="oem-11478-open8-roll45-reject.ldr">红例：8 mm / +45°</option><option value="oem-11478-open8-axial10-park.ldr">停位：开8／轴向退10 mm</option><option value="oem-11478-open12p5-park.ldr">停位：开12.5 mm</option></select></div>
<span id="status-badge" class="hold">HOLD · 薄夹局部，未装整机</span></div>
<div class="qc-canvas" id="jaw-view" tabindex="0" aria-label="夹头：拖动旋转，滚轮或双指缩放"></div>
<div class="navtool"><button id="jaw-reset" disabled>左视角复位</button><label><input id="jaw-cube" type="checkbox" checked disabled>显示同位56 mm方</label></div>
<p id="jaw-state" class="render" role="status" aria-live="polite">HOLD · 等待本地绘制。样点互不连续，不验证驱动、夹力或传力。</p>
</section>
<section class="viewport" aria-labelledby="ref-title">
<div class="stage-head"><div><h2 id="ref-title">独立参考</h2>
<label for="ref-kind">参考对象</label><select id="ref-kind" disabled><option value="cube">56 mm 贴纸方</option><option value="baseline">旧四臂原厂基线</option></select></div>
<span class="hold">不与左侧组合</span></div>
<div class="qc-canvas" id="ref-view" tabindex="0" aria-label="参考：有独立拖动和缩放"></div>
<div class="navtool"><button id="ref-reset" disabled>右视角复位</button></div>
<p id="ref-state" class="render" role="status" aria-live="polite">56 mm 是尺寸正确的 26块／54贴纸数字模型，不是实拍、扫描或真实品牌模型。</p>
</section>
</div>
<fieldset id="unverified-actions" disabled><legend>没有相应证据，不能操作</legend>
<button type="button" disabled>实物夹紧／承载</button><button type="button" disabled>带方转层</button><button type="button" disabled>整机复原</button>
</fieldset>
'''+html[j:]
    i=html.index('<p>LDraw 原生')
    j=html.index('</p>',i)
    html=html[:i]+('<p>同仓 dd9887 原厂模型；保留作者及原许可。精确薄夹11478采用原冻结历史CCAL 2.0网格，仅供本机生成，不替换为现版或发布网格。'
     '旧基线只展示886/899：不显示4个Geekservo近似、8个名义胎和1个历史2-4ring6依赖未核的62462；不是拆除指导。'+html[j:])
    html=html.replace('<pre>{{LICENSE}}</pre>','<ol id="credits"></ol><pre>{{LICENSE}}</pre>')
    css+='''
.dual-workspace{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.qc-canvas{height:clamp(260px,48vh,630px);width:100%;position:relative;touch-action:none;}
.qc-canvas canvas{width:100%;height:100%;display:block;touch-action:none}
.qc-canvas:focus-visible{outline:2px solid #9c4d10}
#jaw-state.reject{background:#881b28;color:#fff;border-radius:6px;padding:8px}
#credits{max-height:17rem;overflow:auto}
#unverified-actions{margin-top:1rem}
@media(max-width:840px){.dual-workspace{grid-template-columns:1fr}}
'''
    js=json.loads(lib['web/native-presentation.json'])['library']+'\n'+(HERE/'preview.js').read_text()
    js=re.sub(r'</script',lambda _:r'<\/script',js,flags=re.I)
    serial=json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    for token,val in {'CSS':css,'PAYLOAD':serial,'SCRIPT':js,'LICENSE':escape(lib['web/vendor/THREE-LICENSE'])}.items():
        one('{{'+token+'}}',val)
    return html

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True,type=Path)
    out=p.add_mutually_exclusive_group(required=True);out.add_argument('--audit',action='store_true');out.add_argument('--output',type=Path)
    a=p.parse_args()
    try:
        if a.output is not None:need(a.output.parent.is_dir() and not a.output.exists() and not a.output.is_symlink(),'new local preview path required')
        for name in ('native_geometry.py','page-markup.template','viewer.css'):pin(COMMON/name)
        data,lib=manifest(a.repo);source=page(data,lib).encode()
        if a.output is not None:
            with a.output.open('xb') as f:f.write(source)
        print(json.dumps({'status':'HOLD_ONLY_ISOLATED_NATIVE_COUPON_AND_OLD_REFERENCE','browserExecuted':False,'physicalAcceptance':False,
            'couponSHA':data['couponSHA'],'baselineSHA':data['baselineSHA'],'htmlSHA256':sha(source),'physicalCubeScanned':False,
            'nominalCubeEdgeMm':56,'cubeCubies':26,'stickers':54,
            'candidateFrames':[dict(key=f['key'],status=f['status'],nativeRoots=len(f['roots'])) for f in data['frames']],
            'baselineOEMRendered':data['baseline']['instances'],'baselineHistoricalRoots':899,'baselineOmittedByPart':data['excluded'],
            'attributedNativeBlocks':len(data['credits'])},ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,ImportError,KeyError,subprocess.TimeoutExpired) as e:
        print('HOLD: '+str(e),file=sys.stderr)
        return 3
if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.exit(main())
