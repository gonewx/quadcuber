#!/usr/bin/env python3
"""Native 16/16+24T palm drive sample replay, not an integrated actuator."""
import argparse
from hashlib import sha256,sha1
from html import escape
from importlib.util import module_from_spec,spec_from_file_location
import io,json,math,os,re,subprocess,sys,zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
VIEW=HERE.parent
MAIN=VIEW.parent
SRC=MAIN/'in-hand/palm-geekservo-offset-16-16-24-drive'
COMMON=VIEW/'local-action-source/source/common'
HISTORY='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
BASE='generated/mechanical/models/FB0-held.mpd'
ROOT='mechanical/experiments/three-way/stock-technic'
OAX=ROOT+'/four-arm/axial/ldraw/'
DOCS={
 'audit.py':('23a264f2128039ed27174f9459b6758fca1b6578','309901f2874258212779d195f7db42275d943f17496d6f6be0924dac837917b4'),
 'evidence.json':('3c48bfea1badb8b329e9b7c1c40c933f14d5ddc1','a1a168dbd58330cb7f8eca5e4efce7852586e78131de2505c47b803de23d24c9'),
}
CORE={
 'native_geometry.py':'c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9',
 'page-markup.template':'1672f58174128cd1199fce02c9e51451cac68aa2bbb483e32baa5c2eb8df7aa4',
 'viewer.css':'5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e',
}
TOOLS={
 'web/native-presentation.json':'3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b',
 'web/candidate-colors.ldr':'30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1',
 'web/vendor/THREE-LICENSE':'4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454',
}
ACTUAL_PARTS={'A16':'94925/94925.dat','B16':'94925/94925.dat','C24':'base/3648b.dat','rack':'64781/64781.dat',
 'B-shaft':'base/44294.dat','front-eye':'base/43857.dat','rear-eye':'base/43857.dat'}
COLORS={'A16':'4','B16':'1','C24':'25','rack':'71','B-shaft':'72','front-eye':'7','rear-eye':'7'}
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(raw):return sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def blob(raw):return sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def pinned(file,hash_):
    raw=file.read_bytes();need(sha(raw)==hash_,'wrong frozen local input: '+file.name);return raw
def norm(n):return n.strip().lower().replace(chr(92),'/')
def documented():
    out={}
    for n,(oid,h) in DOCS.items():
        b=pinned(SRC/n,h);need(blob(b)==oid,'wrong authored Git blob '+n);out[n]=b
    doc=json.loads(out['evidence.json'])
    pins=doc['source_hashes']
    need(set(pins)=={BASE,ROOT+'/turntable/correction/native_check.py',ROOT+'/turntable/correction/build_geekservo_drive_coupon.py',
                     *[OAX+str(n)+'.zip' for n in (32269,32270,64781,94925)]},'source pin handoff inconsistent')
    return doc,pins

def read_git(repo,pins):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1'}
    data={}
    for f,h in pins.items():
        r=subprocess.run(['git','-C',str(repo),'show',HISTORY+':'+f],env=env,capture_output=True,timeout=15)
        if r.returncode or sha(r.stdout)!=h:raise ValueError('missing or changed original local Git input; no fallback: '+f)
        data[f]=r.stdout
    return data
def attrs(lines):
    authors=[x for x in lines if x.startswith('0 Author:')]
    lics=[x for x in lines if x.startswith('0 !LICENSE')]
    allowed={'0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt',
       '0 !LICENSE Licensed under CC BY 2.0 and CC BY 4.0 : see CAreadme.txt'}
    need(len(authors)==len(lics)==1 and lics[0] in allowed and any(x.startswith('0 !LDRAW_ORG') for x in lines),'missing local original stock attribution')
    return authors+lics
def parse_mpd(doc):
    out={};cur=None
    for raw in doc.decode('utf-8-sig').splitlines():
        s=raw.strip()
        if s.upper().startswith('0 FILE '):
            cur=norm(s[7:]);need(cur not in out,'duplicated exact MPD part');out[cur]=[]
        elif s.upper()=='0 NOFILE':cur=None
        elif cur:out[cur].append(s)
    return out
def parse_zip(data):
    out={}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for f in z.namelist():
            if not f.endswith('.dat'):continue
            k=norm(f).split('/',1)[1];need(k not in out,'duplicate native zip name')
            out[k]=[x.strip() for x in z.read(f).decode('latin1').splitlines()]
    return out
def shapes(raw):
    banks={'base':parse_mpd(raw[BASE]),'94925':parse_zip(raw[OAX+'94925.zip']),'64781':parse_zip(raw[OAX+'64781.zip'])}
    sky={}
    def take(prefix,k):
        name=prefix+'/'+k
        if name in sky:return
        lines=banks[prefix][k]
        sky[name]=attrs(lines),[]
        for s in lines:
            if s.startswith('1 '):
                row=s.split(maxsplit=14);ref=norm(row[14]);take(prefix,ref)
                s=' '.join([*row[:14],prefix+'/'+ref])
            sky[name][1].append(s)
    for full in set(ACTUAL_PARTS.values()):
        prefix,k=full.split('/',1);take(prefix,k)
    expected={'94925':21,'64781':35}
    for prefix,count in expected.items():
        need(sum(x.startswith(prefix+'/') for x in sky)==count,'frozen stock recursive closure changed')
    file=COMMON/'native_geometry.py'
    spec=spec_from_file_location('frozen_native_part',file)
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    native=mod.NativeGeometry()
    blocks=['0 FILE '+k+'\n'+'\n'.join(ln)+'\n' for k,(_,ln) in sorted(sky.items())]
    models={}
    for k,p in ACTUAL_PARTS.items():
        root='0 FILE one-source-drive.ldr\n1 '+COLORS[k]+' 0 0 0 1 0 0 0 1 0 0 0 1 '+p+'\n'
        f=native.frame([root,*blocks],'one-source-drive.ldr')
        need(f['instances']==1 and f['groups'],'named original mesh not loaded '+k)
        models[k]=dict(originalDat=p,groups=f['groups'])
    return models,native.geometry,[[k,a] for k,(a,_) in sorted(sky.items())]

def pose_sources(doc):
    proof=doc['alternative_16T_stock_bearing_and_insertion_custody']
    joint=proof['same_teeth_phase_sum_9p75_on_A_mark_B_clock_zero_stock_assembly_candidates']
    need(doc['status']=='HOLD_LOCAL_GEAR_LAYOUT_ONLY_NOT_INSTALLED'
         and joint['actual_A_angle_deg']==9.75 and joint['actual_B_key_setup_angle_deg']==0 and joint['rack_datum_U_mm']==0
         and joint['193_mesh_points_operating_48mm_first_strict_if_any']=={},'193 tooth samples no longer verified')
    need(set(joint['native_ordered_service'])=={'zero_B_key_shaft_axial_install','B_axial_before_C_and_front_eye','C_axial_after_B','rack_radial_after_gears'}
         and all(not w['first_queried_strict_mm'] for w in joint['native_ordered_service'].values()),'authored service snapshots changed')
    warning=joint['first_separate_turning_shaft_against_real_round_43857_warning_if_any']
    need(warning[:2]==[.25,-111.328125] and proof['positive_axial_retention_and_oem_shell_input_still_missing']
         and doc['direct_A_gear_axial_hold_checked_separately']['nominal_male_key_overlap_after_5p6mm_full_pull']==0,'must retain both independent rejections')
    marks={'front-eye':warning[2]['front_43857_only'],'rear-eye':warning[2]['rear_43857_only']}
    H=[[1,0,0],[0,-1,0],[0,0,-1]]
    eye=[[1,0,0],[0,0,1],[0,-1,0]] # column form of published [E[0],-E[2],E[1]] row operator
    axle=[[0,0,-1],[0,1,0],[1,0,0]] # column transpose of published [E[2],E[1],-E[0]]
    def rot(a):
        a=math.radians(a);return [[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]
    def mul(A,B):return [[sum(x*y for x,y in zip(row,col)) for col in zip(*B)] for row in A]
    def placed(pos,rot):return {'positionMm':pos,'rotationRowMajor':[float(round(x,10)) for row in rot for x in row]}
    def one(i,include_ref=False):
        q=i/4;angle=(24-q)/(24*3.2/360)
        parts={
          'A16':placed([0,0,4],mul(rot(9.75+angle),H)),
          'B16':placed([0,16,4],mul(rot(-angle),H)),
          'C24':placed([0,16,24],mul(rot(-angle),H)),
          'rack':placed([q-24,1.6,24],H),
        }
        if include_ref:
            parts['B-shaft']=placed([0,16,16],mul(rot(-angle),mul(axle,H)))
            parts['front-eye']=placed([0,20,36],mul(eye,H))
            parts['rear-eye']=placed([0,20,-4],mul(eye,H))
        return dict(qMicrometres=i*250,groups=parts,placementSHA256=sha(canonical(parts)))
    routes=[one(i) for i in range(193)]
    status=[
      {'key':'bench-q24','u':24,'kind':'HOLD','note':'轴0°，两原厂圆孔与齿链的名义装入参考；没有舵机、连接夹笼或整掌承重根。','stage':one(96,True),'witnesses':{}},
      {'key':'bearing-reject-q025','u':.25,'kind':'REJECT','note':'0.25 mm：44294 与两枚43857的名义 CAD 分面冲突。实物间隙未知，未放行轴套运行。','stage':one(1,True),'witnesses':marks},
    ]
    need(all(set(st['groups'])=={'A16','B16','C24','rack'} for st in routes),'unchecked evidence included in stepped stack')
    return routes,status

def render(data,src):
    make=COMMON/'page-markup.template';html=pinned(make,CORE[make.name]).decode()
    css=pinned(COMMON/'viewer.css',CORE['viewer.css']).decode()
    def one(a,b):
        nonlocal html
        need(html.count(a)==1,'common shell mismatch')
        html=html.replace(a,b,1)
    html=html.replace('原厂R8裸台架五站','单手｜16/16+24 原厂传动试片').replace('R8 裸台架五站','16/16+24 传动与轴孔拒证')
    one('按相机或取证姿态检视五个原生站点。中间站由原杠杆公式直接求值。这里没有连续动画、实物动作或解方，也不是三案整机演示。',
         '左窗仅逐个显示已查齿面的 193 个 0–48 mm 原厂齿条样点。右窗保留未能放行的轴孔静态反例；两个视角各自独立。')
    a=html.index('<div id="families"');b=html.index('<details class="notices">',a)
    html=html[:a]+'''<div class="dual-workspace">
<section class="viewport"><div class="stage-head"><div><h2>纯齿面样点 · 16T/16T/24T＋齿条</h2><span id="tooth-offset">0.00 mm／193站</span></div>
<span class="hold">HOLD · 不带轴承与掌架</span></div>
<div id="tooth-view" class="qc-canvas" tabindex="0" aria-label="传动试片，独立拖动旋转与缩放"></div>
<div class="navtool"><button id="tooth-reset" disabled>左视角复位</button><button id="tooth-prev" disabled>返回一站</button><button id="tooth-next" disabled>前进一站</button></div>
<p id="tooth-note" class="render" role="status">未绘制 · 每站0.25 mm；只有齿面原厂数据，不等于能带轴承或扭矩。</p></section>
<section class="viewport"><div class="stage-head"><div><h2>轴孔／舵机接口 · 独立参考</h2>
<label for="bench-case">静态样点</label><select id="bench-case" disabled><option value="bearing-reject-q025">红例：q=0.25 mm两轴孔首碰</option><option value="bench-q24">装入对照 q=24 mm，轴0°</option></select></div>
<span class="hold">HOLD · 无真实输出轴或壳</span></div>
<div id="bench-view" class="qc-canvas" tabindex="0" aria-label="轴孔试片，独立拖动旋转与缩放"></div>
<div class="navtool"><button id="bench-reset" disabled>右视角复位</button></div>
<p id="bench-note" class="render reject" role="status">红例：名义 CAD 分面冲突，实物间隙未知；不是已测物理卡死。</p></section>
</div>
<fieldset id="unverified-actions" disabled><legend>未获证，不可操作</legend>
<button type="button" disabled>Geekservo输入／保持</button><button type="button" disabled>四柱撤离／掌内持方</button>
<button type="button" disabled>转层或整方翻转</button><button type="button" disabled>整机复原</button>
</fieldset>
'''+html[b:]
    a=html.index('<p>LDraw 原生');b=html.index('</p>',a)
    html=html[:a]+'<p>只用逐段署名原厂零件，源为同仓 c5835d 的 FB0 和冻结94925/64781 ZIP。保留原 CC BY 头，页面内含原作者；无需在线下载。颜色只标角色，床台架与舵机壳没有输入资料，不画替身。'+html[b:]
    html=html.replace('<pre>{{LICENSE}}</pre>','<ol id="credits"></ol><pre>{{LICENSE}}</pre>')
    css+='''
.dual-workspace{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.qc-canvas{height:clamp(250px,46vh,610px);width:100%;touch-action:none;position:relative}
.qc-canvas canvas{width:100%;height:100%;display:block;touch-action:none}
.reject{background:#881b28;color:#fff;border-radius:6px;padding:8px}
#credits{max-height:17rem;overflow:auto}
#unverified-actions{margin-top:1rem}
@media(max-width:840px){.dual-workspace{grid-template-columns:1fr}}
'''
    encoded=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    lib=json.loads(src['web/native-presentation.json'])
    js=lib['library']+'\n'+(HERE/'preview.js').read_text()
    js=re.sub(r'</script',lambda _:r'<\/script',js,flags=re.I)
    for label,x in {'CSS':css,'PAYLOAD':encoded,'SCRIPT':js,'LICENSE':escape(src['web/vendor/THREE-LICENSE'].decode())}.items():
        one('{{'+label+'}}',x)
    return html.encode()

def main():
    y=argparse.ArgumentParser(description=__doc__);y.add_argument('--repo',type=Path,required=True)
    p=y.add_mutually_exclusive_group(required=True);p.add_argument('--audit',action='store_true');p.add_argument('--output',type=Path)
    a=y.parse_args()
    try:
        if a.output is not None:need(not a.output.exists() and not a.output.is_symlink() and a.output.parent.is_dir(),'use a new local file')
        for n,h in CORE.items():pinned(COMMON/n,h)
        doc,pins=documented()
        models,geo,credits=shapes(read_git(a.repo,{k:pins[k] for k in (BASE,OAX+'94925.zip',OAX+'64781.zip')}))
        routes,refs=pose_sources(doc);libs=read_git(a.repo,TOOLS)
        payload={'models':models,'geometry':geo,'credits':credits,'stages':routes,'references':refs,'evidenceSHA256':DOCS['evidence.json'][1],
             'palette':dict(re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',libs['web/candidate-colors.ldr'].decode(),re.I))}
        page=render(payload,libs)
        if a.output is not None:
            with a.output.open('xb') as out:out.write(page)
        print(json.dumps({'status':'HOLD_NAMED_STOCK_TOOTH_SAMPLES_ONLY','htmlSHA256':sha(page),
          'evidenceSHA256':DOCS['evidence.json'][1],'gearToothOnlyStations':len(routes),'maximumCheckedRackTravelMm':48,
          'toothOnlyNativeInstances':4,'separateStaticReferencedInstances':7,'staticReferences':[r['key'] for r in refs],
          'approvedLocalOriginalNativeBlocks':len(credits),'browserExecuted':False,'wholePalm':False,
          'driveElectricalOrEndLoadProof':False},indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError,ImportError,subprocess.TimeoutExpired) as e:
        print('HOLD: '+str(e),file=sys.stderr)
        return 3
if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.exit(main())
