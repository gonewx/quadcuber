#!/usr/bin/env python3
"""Locally opt into one independent Outboard50 red reference. Default is byte-for-byte unchanged."""
from decimal import Decimal
from pathlib import Path
import argparse,hashlib,json,re,sys

HERE=Path(__file__).resolve().parent
BASE='542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c'
PROOF='4af456dde1741ac4604dedeecda50b5c57cc131a90834023db4df345c803ec71'
REF='733461db8ece9c192944a24709df455e6a1f658a0ace66f07fc42dac5b0cbd00'
HOLD='3e0e6cedc67cb929bd6a412c18fcba896ff00fd88812d5f7262eb193be40e652'
CLOSURE='7780c92315f969f355e38b779f67db12b11a960e530db3575d1f9e69c7d808b6'
REV='6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed'
FROZEN_PARSERS={'build.py':'9d391f4750750cbb5c9cc1c7d768812a9ea402cd93823db66defb2bdc5886a62',
               'native_geometry.py':'c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9'}
HOLDROOT='outboard50-yf34-hold-nominal-withdrawal-only.ldr'
REDROOT='outboard50-yf31p75-hold-loss-fault-only.ldr'
REDKEY='yf31p75-hold-loss-fault-only'
PARTS={'11478.dat','2780.dat','32523.dat','32524.dat','3708.dat','64179.dat'}

def require(condition,error):
    if not condition:raise ValueError(error)

def sha(data):
    return hashlib.sha256(data.encode() if isinstance(data,str) else data).hexdigest()

def read(p,h,semantic_name=None):
    require(p and p.is_file(),f'missing authorized input: {semantic_name or p}')
    require(not semantic_name or p.name==semantic_name,f'unexpected input basename: {p.name}')
    data=p.read_bytes()
    require(sha(data)==h,f'wrong source SHA-256: {p.name}')
    return data

def unique_replace(text,old,new):
    require(text.count(old)==1,'expected one exact glue anchor: '+old[:80])
    return text.replace(old,new,1)

def json_str(obj):
    return json.dumps(obj,separators=(',',':'),ensure_ascii=False)

def indexed_stamp(f):
    return json_str([[i,c,[[round(v*10_000_000) for v in row] for row in rows]] for i,c,rows in f['groups']])

def by_id(raw, root):
    lines=raw.splitlines()
    require(lines[0]=='0 FILE '+root and lines[-1]=='0 NOFILE','wrong native root')
    require(sum(l.startswith('0 FILE ') for l in lines)==1 and all(l.startswith(('0 ','1 ')) for l in lines),'embedded or invalid part payload')
    n={}
    for i,l in enumerate(lines[:-1]):
        if l.startswith('0 instance '):
            k=l.removeprefix('0 instance ')
            require(k not in n and lines[i+1].startswith('1 '),'duplicate or missing part instance')
            s=lines[i+1].split()
            require(len(s)==15 and s[-1] in PARTS,'unsupported native reference')
            n[k]=s
    require(sum(l.startswith('1 ') for l in lines)==len(n)==50 and {s[-1] for s in n.values()}==PARTS,'wrong assembly inventory')
    return n

def build(a):
    incoming=read(a.base,BASE)
    if not a.enable_local_hold_loss:
        require(not any((a.reference,a.proof,a.parser_dir)),'opt-in required for any red-input path')
        return incoming
    require(all((a.reference,a.proof,a.parser_dir)),'provide all local red inputs explicitly')
    ref=read(a.reference,REF,'external50-yf31p75-hold-loss-fault-reference.mpd').decode()
    proof=json.loads(read(a.proof,PROOF,'external50-hold-loss-proof.json'))
    for name,h in FROZEN_PARSERS.items():read(a.parser_dir/name,h)
    sys.path.insert(0,str(a.parser_dir.resolve()))
    from build import model
    from native_geometry import NativeGeometry

    h=incoming.decode()
    p=re.search(r'<script id="payload"[^>]*>(.*?)</script>',h,re.S)
    require(p is not None,'original renderer payload not found')
    data=json.loads(p[1]); samples=data['families'][0]['variants'][0]['samples']
    anchor=samples[2]
    require(len(samples)==len(data['reviewEntries'])==4 and len(data['shaftFault']['samples'])==5,'changed original inspection route')
    require(anchor['id']=='yf34' and anchor['root']==HOLDROOT and anchor['revision']==REV and
            anchor['poseSha256']==sha(anchor['placementBlock'])==HOLD,'wrong +34 view')
    require(proof['partReferenceRoot']==REDROOT and proof['referenceOnlyMPDSHA256']==REF and
            proof['redWitness']['key']==REDKEY and proof['normal']['digitalSuccessor'] is None and
            proof['redWitness']['digitalPredecessor'] is None and not proof['physicalAcceptance'],'bad evidence restrictions')
    fixed=by_id(anchor['placementBlock'],HOLDROOT); red=by_id(ref,REDROOT)
    require(list(fixed)==list(red),'wrong instance IDs/order')
    expected_movable_prefixes=('lip32524:','wing11478:','cross32523:','lip2780:','wing2780:')
    changed=0
    for k,r in red.items():
        v=fixed[k]
        if r!=v:
            require(k.startswith(expected_movable_prefixes) and r[:3]+r[4:]==v[:3]+v[4:] and
                    Decimal(r[3])-Decimal(v[3])==Decimal('5.625'),'wrong red geometry transform')
            changed+=1
    require(changed==16 and all(red[k]==fixed[k] for k in red if k.startswith('stock-3708:')),'wrong moving subset')
    pool=data['mpdBlocks']; closure=[pool[j] for j in anchor['parts'][1:]]
    require(len(closure)==69 and sha(''.join(closure))==CLOSURE,'wrong original stock closure')
    require(all(x.splitlines()[0].endswith('.dat') and '\n0 Author:' in x and '\n0 !LICENSE' in x and
                '\n0 !LDRAW_ORG' in x for x in closure),'absent original source/attribution')
    result=model(ref+''.join(closure),REDROOT,'outboard50 explicit local red input')
    require(result['roots']==result['leaves']==50 and result['files']==70,'native parser count mismatch')
    require(result['blocks'][0]==ref and result['blocks'][1:]==closure,'reference or shared dependency changed on parsing')
    ng=NativeGeometry()
    index=ng.frame(result['blocks'],REDROOT)
    require(index['instances']==50 and len(ng.geometry)==len(data['nativeGeometry'])==6,'would add new native definitions')
    mapping={}
    for n,geo in enumerate(ng.geometry):
        m=[i for i,old in enumerate(data['nativeGeometry']) if geo==old]
        require(len(m)==1,'new or ambiguous exact native definition')
        mapping[n]=m[0]
    index['groups']=[[mapping[i],col,rows] for i,col,rows in index['groups']]
    require(sum(len(v) for _,_,v in index['groups'])==50 and not index.get('audit'),'unexpected proxy or extra witness mesh')
    where=len(pool);pool.append(ref)
    data['holdLoss']=dict(revision=REV,sourceProofSHA256=PROOF,referenceSHA256=REF,localDiagnosticOnly=True,
        sample=dict(id=REDKEY,root=REDROOT,placementBlock=ref,poseSha256=REF,role='fault',revision=REV,parts=[where,*anchor['parts'][1:]],
         indexed=index,leaves=50,label='失保持反例｜共同升程31.75 mm',
         note='31.75 mm是0.25 mm格点首个入方；32 mm接触，不是保持阈值。±15°人为固定理想方；没有真实下落、B动作或机械放行。'))
    h=h[:p.start(1)]+json_str(data).replace('<','\\u003c')+h[p.end(1):]
    seal=dict(revision=REV,proofSHA256=PROOF,holdRoot=HOLDROOT,holdSHA256=HOLD,redRoot=REDROOT,redSHA256=REF,redKey=REDKEY,
              sharedStockSHA256=CLOSURE,indexedSHA256=sha(indexed_stamp(index)),geometrySHA256=sha(json_str(data['nativeGeometry'])))
    glue=unique_replace((HERE/'hold-loss-glue.js').read_text(),'__HOLD_LOSS_SEAL__',json_str(seal))
    controls='''<button type="button" class="fault-opening" id="inspect-hold-loss" disabled>查看失保持反例</button>
<div id="hold-loss-panel" hidden><button type="button" id="exit-hold-loss">退出失保持反例</button></div>
<p id="hold-loss-proof-status" role="status" aria-live="polite">尚未验证反例资源。</p>'''
    h=unique_replace(h,'<p id="evidence-feedback"',controls+'\n<p id="evidence-feedback"')
    h=unique_replace(h,"function currentState(){if(shaftIndex!==null)",'''function currentState(){if(holdLossActive)return {group:null,version:{id:'external50-hold-loss-review'},sample:holdLossSample};if(shaftIndex!==null)''')
    h=unique_replace(h,"stage.dataset.drawnTriangles=String(renderer.info.render.triangles);","stage.dataset.drawnTriangles=String(renderer.info.render.triangles);syncHoldLoss();")
    h=unique_replace(h,"e.preventDefault();announce('设备未能继续绘制", "e.preventDefault();holdLossGraphicsLost=true;syncHoldLoss();announce('设备未能继续绘制")
    h=unique_replace(h,"D.disabled=!result.shown; updateAxle();","D.disabled=!result.shown; updateAxle(); syncHoldLoss();")
    h=unique_replace(h,"function exact(key,diagnostic=false){if(shaftIndex!==null)", "function exact(key,diagnostic=false){if(holdLossActive||shaftIndex!==null)")
    h=unique_replace(h,"if(shaftIndex!==null){setNote('FAULT_LATCHED');return;}","if(holdLossActive||shaftIndex!==null){setNote('FAULT_LATCHED');return;}")
    h=unique_replace(h,"ack.onclick=()=>{if(shaftIndex===null)apply", "ack.onclick=()=>{if(!holdLossActive&&shaftIndex===null)apply")
    h=unique_replace(h,"if(shaftIndex!==null||gate.snapshot().fault)return;","if(holdLossActive||shaftIndex!==null||gate.snapshot().fault)return;")
    h=unique_replace(h,"if(!stage.dataset.sample||(shaftIndex===null&&!gate.snapshot().shown))return;",
                      "if(holdLossActive||!stage.dataset.sample||(shaftIndex===null&&!gate.snapshot().shown))return;")
    h=unique_replace(h," ui({state:gate.snapshot()});",'\n'+glue+'\n ui({state:gate.snapshot()});')
    require("connect-src 'none'" in h and '</script' not in glue.lower(),'unexpected build changes')
    return h.encode()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--enable-local-hold-loss',action='store_true')
    for k in ('reference','proof','parser-dir'):p.add_argument('--'+k,type=Path)
    a=p.parse_args()
    require(not a.output.exists(),'refusing to replace any file')
    built=build(a)
    with a.output.open('xb') as out:out.write(built)
    print(sha(built), 'LOCAL OPT-IN: not distributable and no actual browser test' if a.enable_local_hold_loss else 'unchanged default')

if __name__=='__main__':main()
