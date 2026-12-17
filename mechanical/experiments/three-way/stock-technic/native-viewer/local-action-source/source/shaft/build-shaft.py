#!/usr/bin/env python3
"""Enhance exact local external50 HTML without adding or changing any geometry definitions."""
from pathlib import Path
import hashlib,json,re,sys

H=Path(__file__).resolve().parent
B=H.parent/'qc-outboard50-gated-viewer-local'
BASE='ac689fc3fcbeb2039fd6ed7b002d623b19ffd03c5dbd9709726640619dcad907'
EVIDENCE='b118a47cb6a1d0dfc546198eb5a7b50b3b2046a49337e8cc7ffa0b0bbc5de58e'
KEYROW='0 instance stock-3708:1:16'
ids=('ax0','ax12p5','ax64p5','ax96p5','ax112')
notes=(
 '闭位原始轴，从原生起点进入这个独立反例。真轴Y−4…92 mm。',
 '轴下端8.5 mm，超出翼11478上缘8 mm。+12只等高；这是首次严格正分离的0.5 mm样。',
 '轴下端60.5 mm，高于下承梁顶60 mm。+64只等高，轴尚未越过上承梁全部高度。',
 '轴下端92.5 mm，高于上承梁顶92 mm。+96只等高；本样已经完全退出上下两道承梁。无原厂实体肩接住。',
 '轴下端108 mm，超出上承梁顶16 mm，其他49件原位。最长记录+112 mm，不是止挡、允许行程或实际带电退出。',
)
def sha(b):return hashlib.sha256(b).hexdigest()
def text(p,h):
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('Wrong source '+p.name)
 return b.decode()
def alone(s,a,b):
 if s.count(a)!=1:raise ValueError('Not one edit anchor '+a[:80])
 return s.replace(a,b,1)
def typelines(s):return [x for x in s.splitlines() if x.startswith('1 ')]
def index_for(s):
 lines=s.splitlines()
 a=lines.index(KEYROW)
 return a,sum(l.startswith('1 ') for l in lines[:a])
def numeric(v):return ('%.9f'%v).rstrip('0').rstrip('.') if v else '0'
def gen(dest):
 dest.mkdir(exist_ok=True,parents=True)
 html=text(B/'output/QuadCuber-outboard50-exact-evidence-LOCAL-HOLD.html',BASE)
 evidence=json.loads(text(H/'single-shaft-positive-native.json',EVIDENCE))
 m=re.search(r'<script id="payload"[^>]*>(.+?)</script>',html,re.S)
 data=json.loads(m[1]); before=len(data['nativeGeometry'])
 family=data['families'][0]['variants'][0]
 old=family['samples'][0];source=old['placementBlock']
 a,i=index_for(source)
 assetless=[];samples=[]
 normal=typelines(source)
 assert len(normal)==50 and normal[i].endswith('3708.dat') and len(evidence['allScan225'])==225
 assert evidence['unchangedNativeInstances']==49 and evidence['noStrictCADPairAtAll225Samples']
 assert evidence['originalExternal50SourceSHA256']==old['revision']
 for key,sta,note in zip(ids,evidence['geometryStates'],notes,strict=True):
  y=sta['yShift_mm'];name='outboard50-single-shaft-'+key+'-fault.ldr'
  src=source.splitlines()
  r=src[a+1].split(' ')
  x,oy,z=map(float,r[2:5])
  assert [x,oy,z]==[100.,-110.,-40.]
  r[3]=numeric(oy-y/.4)
  src[a+1]=' '.join(r)
  src[0]='0 FILE '+name
  src[1]=f'0 External50 same assembly: independent one-shaft positive Y failure sample at {y:g} mm. Not an actuator.'
  src[2]='0 The original 49 other positions are unmodified. Assetless references; use original six part definitions.'
  block='\n'.join(src)+'\n'
  after=typelines(block)
  assert len(after)==50
  assert before==len(data['nativeGeometry'])
  assert sum(x!=z for x,z in zip(normal,after,strict=True))==(1 if y else 0)
  assert all(u==v or k==i for k,(u,v) in enumerate(zip(normal,after,strict=True)))
  assetless.append(block)
  rendered=json.loads(json.dumps(old['indexed']))
  matches=[]
  for group in rendered['groups']:
   for s,p in enumerate(group[2]):
    if p[9:]==[x,oy,z]:matches.append((group,s))
  assert len(matches)==1
  g,n=matches[0];p=g[2].pop(n);p[10]=oy-y/.4
  rendered['groups'].append([g[0],'0x2a013b4',[p]])
  assert sum(len(row[2]) for row in rendered['groups'])==50 and len(g[2])
  p0=len(data['mpdBlocks']);data['mpdBlocks'].append(block)
  sources=[p0]+old['parts'][1:]
  label='轴 +'+numeric(y)+' mm'
  samples.append(dict(id=key,root=name,offsetMM=y,role='fault',revision=old['revision'],
   placementBlock=block,poseSha256=sha(block.encode()),indexed=rendered,parts=sources,leaves=50,
   label=label,note=note,exportSha256=sha(''.join(data['mpdBlocks'][p] for p in sources).encode())))
 data['shaftFault']=dict(sampleCount=5,samples=samples,indexedGeometryDefinitionsReused=before,
     evidenceSHA256=EVIDENCE,originalPlacementIndex=i,part=evidence['shaftInstance'],unchangedInstances=49,
     noMechanicalCommands=True,normalFrameIsNotAProductionAction=True)
 html=html[:m.start(1)]+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+html[m.end(1):]
 button='''<button class="fault-opening" id="inspect-shaft-fault">独立查看无肩导轴退出</button>
<div id="shaft-panel" hidden><button id="shaft-next">下一红色取证站</button><button id="exit-shaft-fault">明确退出导轴故障</button></div>'''
 html=alone(html,'<button id="acknowledge-fault" hidden>返回此前选过的正常证据</button>',
  '<button id="acknowledge-fault" hidden>返回此前选过的正常证据</button>'+button)
 html=alone(html,'function currentState(){const group=',"""function currentState(){if(shaftIndex!==null){const version={id:'external50-shaft-fault'};return {group:null,version,sample:shaftPictures[shaftIndex]};}const group=""")
 html=alone(html,'D.disabled=!result.shown;','D.disabled=!result.shown; updateAxle();')
 html=alone(html,'function exact(key,diagnostic=false){const saved=',"function exact(key,diagnostic=false){if(shaftIndex!==null){S.value='';setNote('FAULT_LATCHED');return;}const saved=")
 html=alone(html,'const s=gate.snapshot(),index=normal.findIndex','if(shaftIndex!==null){setNote(\'FAULT_LATCHED\');return;}\n  const s=gate.snapshot(),index=normal.findIndex')
 html=alone(html,"ack.onclick=()=>apply(gate.acknowledge(gate.snapshot().lastNormal));","ack.onclick=()=>{if(shaftIndex===null)apply(gate.acknowledge(gate.snapshot().lastNormal));};")
 html=alone(html,' ui({state:gate.snapshot()});','\n'+(H/'shaft-inspection.js').read_text()+'\n ui({state:gate.snapshot()});')
 html=alone(html,'if(!gate.snapshot().shown)return;','if(!stage.dataset.sample||(shaftIndex===null&&!gate.snapshot().shown))return;')
 name='QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html'
 (dest/name).write_text(html)
 geo=''.join(assetless)
 (dest/'single-shaft-positive-five-assetless.mpd').write_text(geo)
 proof=dict(sha256=sha(html.encode()),priorHTML=BASE,originalNativeNumbers=EVIDENCE,
    poseReferenceMPDSHA256=sha(geo.encode()),includesNewMeshDefinitions=False,
    meshDefinitionCount=before,normalPoseAndFourPinHardFaultUnchanged=True,scope='LOCAL only (original 11478 distribution not reviewed); assetless pose MPD contains references only',
    states=[dict(key=s['id'],root=s['root'],originalPlacementSHA=s['poseSha256'],withStockExportSHA=s['exportSha256']) for s in samples])
 (dest/'provenance.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 print(name+' '+proof['sha256'])
if __name__=='__main__':gen(Path(sys.argv[1]))
