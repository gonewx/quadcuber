#!/usr/bin/env python3
"""A minimal isolated extension of the existing R8 offline native renderer."""
from collections import Counter
from pathlib import Path
import argparse, hashlib, html, json, re, sys

HERE=Path(__file__).resolve().parent
TOP={'11478.dat','2780.dat','32523.dat','32524.dat','3708.dat','64179.dat'}
SOURCE_SHA={
 'reference.mpd':'5351bdfe7a68408e83d793e389c4a48aa81936c0468cf0ccf893e4eed880e6b5',
 'reference.json':'92f5b1af37a8f8898f01d11af0835b627044f08832a391330f519473e7672ea6',
 'index.json':'2ffb9f1022e1fea91aea672df43ac786494817db029bc279b0df4092f885be81',
 'baseline-machine-899.mpd':'5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56',
 'native-presentation.json':'3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b',
 'candidate-colors.ldr':'30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1',
 'THREE-LICENSE':'4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454',
}
VIEW_SHA={
 'build.py':'9d391f4750750cbb5c9cc1c7d768812a9ea402cd93823db66defb2bdc5886a62',
 'native_geometry.py':'c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9',
 'viewer.js':'76fda6e3377fb838a762a25a1c5de2875246b1bd05680bd37156063d9fdd5c00',
 'viewer.css':'5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e',
}
KEYS='case revision pose root poseSHA256 role'.split()
INFO={
 'yf0': ('0 mm · 闭位参考','理想整方偏航 ±15° 各6件侵入、±45° 各12件侵入。该原生局部不允许 B 整方，不是装机。'),
 'yf32': ('+32 mm · 零余量','活动最低 Y28，与56mm理想方顶相切，间隙 0 mm；本原生样不算完全退出。'),
 'yf34': ('+34 mm · 名义退出局部','活动最低 Y30，比理想方顶高2 mm；这不是实际 A 能产生/保持行程、双侧同步或 B/D 放行凭证。'),
 'yf40p25': ('+40.25 mm · 独立硬碰红态','原冻结样首次记录4对非配合撞销。标色为四对真实证据销，不是止挡或公差；不能沿此方向继续。'),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,key):
 b=path.read_bytes()
 if sha(b)!=SOURCE_SHA[key]:raise ValueError(f'wrong revision: {key}')
 return b.decode('utf-8-sig')
def exact_replace(s,old,new):
 if s.count(old)!=1:raise ValueError('renderer anchor count not one: '+old[:80])
 return s.replace(old,new,1)
def blocks(s):
 m=list(re.finditer(r'(?im)^0 FILE ([^\r\n]+)\r?\n',s))
 out={}
 for i,tag in enumerate(m):
  k=tag[1].strip().lower().replace(chr(92),'/')
  block=s[tag.start():m[i+1].start() if i+1<len(m) else len(s)]
  if k in out and out[k]!=block:raise ValueError('ambiguous part '+k)
  out[k]=block
 return out
def rows(b):
 return [s.split(maxsplit=14) for s in b.splitlines() if s.lstrip().startswith('1 ')]
def ref(r):return r[14].lower().replace(chr(92),'/')
def head(b,k,v):
 hits=[x[len(v):] for x in b.splitlines() if x.startswith(v)]
 if len(hits)!=1:raise ValueError(f'part {k} lacks unique {v}')
 return hits[0]
def geom_native(b):
 return [' '.join(x.lower().replace(chr(92),'/').split()) for x in b.splitlines() if re.match(r'^\s*[1234]\s',x)]
def closure(d):
 found={}
 stack=list(sorted(TOP,reverse=True))
 while stack:
  k=stack.pop()
  if k in found:continue
  if k not in d:raise ValueError('missing original LDraw '+k)
  b=d[k]
  a=head(b,k,'0 Author: ');lic=head(b,k,'0 !LICENSE ');org=head(b,k,'0 !LDRAW_ORG ')
  if not (k.endswith('.dat') and a and org.split()[0] in {'Part','Subpart','Primitive','8_Primitive','48_Primitive'} and
          ('CC BY 4.0' in lic or 'CCAL version 2.0' in lic)):
     raise ValueError(f'unproven official object: {k}')
  if '88738' in k or 'geekservo' in k:raise ValueError(f'unlicensed input: {k}')
  found[k]=dict(sha256=sha(b.encode()),nativeGeometryTokenSHA256=sha(('\n'.join(geom_native(b))+'\n').encode()),
        author=a,license=lic,officialOrg=org,block=b)
  stack.extend(reversed([ref(r) for r in rows(b)]))
 if len(found)!=69:raise ValueError(f'expected original exact closure of 69, got {len(found)}')
 return found
def integration_renderer(base):
 s=base.read_text()
 lower=s.index(' (data.families||[]).forEach(')
 upper=s.index(" for(const el of document.querySelectorAll('[data-camera]'))")
 s=s[:lower]+(HERE/'inspection-ui.js').read_text()+s[upper:]
 s=exact_replace(s,' const stage=$(\'view\'); const familyBox=$(\'families\');',' const stage=$(\'view\');')
 s=exact_replace(s," const V=$('version'), S=$('sample'), D=$('download');"," const S=$('sample'), D=$('download');")
 a=s.index(' function options(box, seq)')
 b=s.index(' /* Native renderer above',a)
 s=s[:a]+s[b:]
 s=exact_replace(s,"  const f=currentState().sample, target=document.createElement('a')","  if(!gate.snapshot().shown)return;\n  const f=currentState().sample, target=document.createElement('a')")
 s=exact_replace(s," stage.dataset.ready='false';stage.dataset.drawnTriangles='0';"," stage.dataset.ready='false';stage.dataset.drawnTriangles='0';delete stage.dataset.root;delete stage.dataset.poseSha256;")
 s=exact_replace(s,'stage.dataset.root=f.root;','stage.dataset.root=f.root;stage.dataset.poseSha256=f.poseSha256;')
 s=exact_replace(s,' ui(true);\n})();','})();')
 return s
def go(repo,pose,gate,renderer,out):
 for n,digest in VIEW_SHA.items():
  if sha((renderer/n).read_bytes())!=digest:raise ValueError('wrong renderer source: '+n)
 sys.path.insert(0,str(renderer))
 from build import model,witness_geometry
 from native_geometry import NativeGeometry
 mpd=read(pose/'external50-native-exit-4-reference.mpd','reference.mpd')
 evidence=json.loads(read(pose/'external50-native-exit-4.json','reference.json'))
 index=json.loads(read(gate/'acceptance-evidence-index.json','index.json'))
 mpd_blocks=blocks(mpd)
 rows0=[{f:r[f] for f in KEYS} for r in index['entries'] if r['case']=='table']
 assert [r['pose'] for r in rows0]==evidence['orderedInspectionKeys']==list(INFO)
 assert all(r['revision']==evidence['source']['moving16SHA256'] for r in rows0)
 p=repo/'mechanical/inputs/baseline-machine-899.mpd'
 inputs=closure(blocks(read(p,'baseline-machine-899.mpd')))
 deps=''.join(x['block'] for x in inputs.values())
 ng=NativeGeometry();samples=[];pool=[];mapping={};audit=[]
 for row in rows0:
  key,root=row['pose'],row['root']
  raw=mpd_blocks[root]
  e=evidence['stages'][key]
  assert sha(raw.encode())==row['poseSHA256']==e['originalLibraryReferenceBlockSHA256']
  assert root==e['originalNativeRoot'] and len(rows(raw))==50 and {ref(r) for r in rows(raw)}==TOP
  r=model(raw+deps,root,key); r_blocks=r.pop('blocks')
  if r['leaves']!=50 or r['files']!=70:raise ValueError(f'Bad dependency closure: {key}')
  u=(e['geometryEvidence']['strictNonmates'])
  ws={}
  if row['role']=='fault':
   assert len(u)==4
   for pair in u:
    aa,bb=pair.split(' / ')
    ws['instance '+aa]={'part':'2780.dat','color':'0x2de166a'}
    ws['instance '+bb]={'part':'2780.dat','color':'0x2e9a021'}
   assert len(ws)==8
  hs=ng.frame(witness_geometry(r_blocks,ws) if ws else r_blocks,root)
  if hs['instances']!=50:raise ValueError('Wrong stock instance count')
  refs=[]
  for block in r_blocks:
   if block not in mapping:mapping[block]=len(pool);pool.append(block)
   refs.append(mapping[block])
  label,note=INFO[key]
  if u:note+=' 真配对：'+'；'.join(sorted(u))+'。'
  samples.append(dict(id=key,root=root,role=row['role'],revision=row['revision'],poseSha256=row['poseSHA256'],
   placementBlock=raw,exportSha256=sha(''.join(r_blocks).encode()),independentGeometryEvidence=e['status'],
   leaves=50,parts=refs,indexed=hs,label=label,note=note))
  audit.append(dict(pose=key,root=root,placementBlockSHA256=sha(raw.encode()),instances=50,highlightedPinCount=len(ws),
   normalizedMPDWithStockClosureSHA256=samples[-1]['exportSha256']))
 assert len(pool)==73 # 4 exact roots + 69 shared stock sections
 library=json.loads(read(repo/'web/native-presentation.json','native-presentation.json'))['library']
 colors=read(repo/'web/candidate-colors.ldr','candidate-colors.ldr')
 lic=read(repo/'web/vendor/THREE-LICENSE','THREE-LICENSE')
 payload=dict(reviewEntries=rows0,nativeGeometry=ng.geometry,mpdBlocks=pool,
  families=[dict(id='table',variants=[dict(id='external50',samples=samples)])],
  palette={c:v for c,v in re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',colors,re.I)})
 css=(renderer/'viewer.css').read_text()+'''
.fault-panel {display:grid;gap:.5rem;margin-top:.7rem;}
button.fault-opening {color:#9f1940;border:1px solid #e5a8ba;font-weight:650;}
#status-badge.reject {background:#fae1e8;color:#8b1338;}
#view:not([data-sample]) {min-height:180px;}
[hidden] {display:none !important;}
#source-hash {overflow-wrap:anywhere;}
'''
 app=library+'\n'+integration_renderer(renderer/'viewer.js')
 def script(x):return re.sub(r'</script',r'<\/script',x,flags=re.I)
 page=(HERE/'shell.html').read_text()
 for k,v in ('CSS',css),('LICENSE',html.escape(lic)),('PAYLOAD',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')),('GATE',script((HERE/'pose-review-gate.js').read_text())),('RENDERER',script(app)):
  page=exact_replace(page,'{{'+k+'}}',v)
 out.mkdir(parents=True,exist_ok=True)
 entry=out/'QuadCuber-outboard50-exact-evidence-LOCAL-HOLD.html'
 entry.write_text(page)
 details=dict(originalDependencies=SOURCE_SHA, reusedViewerSource=VIEW_SHA,
  artifactSHA256=sha(page.encode()),originalNativeLibraryParts=sorted(TOP),stockClosure={k:{v:w for v,w in x.items() if v!='block'} for k,x in sorted(inputs.items())},
  licenseCounts=dict(Counter(x['license'] for x in inputs.values())),sourcePoses=audit,thirdPartyRaw88738Included=False,
  nearServoApproximationIncluded=False,hardStopOnlyEvidence=True,wholeMachine=False,mayMove=False,maySolve=False,realBrowserVerified=False,
  distributionAuthorized=False,distributionStatus='local only; confirm historical 11478 CCAL terms before any wider packaging')
 (out/'native-source-provenance.json').write_text(json.dumps(details,ensure_ascii=False,indent=2)+'\n')
 print(f'{entry.name}: {len(page.encode())} bytes sha256={details["artifactSHA256"]}')
 print('4 exact roots × 50 placed original instances; one red diagnostic; 69 official, credited dependency segments.')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for name in ('repo','pose','gate','renderer','out'):p.add_argument('--'+name,type=Path,required=True)
 x=p.parse_args()
 go(x.repo,x.pose,x.gate,x.renderer,x.out)
