#!/usr/bin/env python3
"""Reuse the same offline R8 renderer; only the audited single-R route enters the scene."""
import hashlib,json,re,sys,tempfile
from pathlib import Path

H=Path(__file__).resolve().parent
R=H.parent
V=R/'qc-r8-source-stations-local/viewer'
IDS=('feed72','feed40','feed395','feed355','feed115','feed0')
NOTES=(
 '原轴仍距座位72 mm；保持盘48.8 mm、原作用域454件，以及未安装的Y58半套。',
 '真轴近端Y56.2；仍在Y54端32056的Y56表面正Y外侧0.2 mm。',
 '真轴近端Y55.7；沿Y已到真实Y54板投影0.3 mm。不是入孔力或完全啮合。',
 '真轴近端Y51.7；沿Y进入另一片Y50的投影0.3 mm。两个投影不是受载验收。',
 '真轴近端Y27.7；到原32524轨道末面Y28的0.3 mm投影。进给未完。',
 '单根3706名义到座，未装Y58半套，止退没有通过；在此终止。不存在本入口的后续安装姿态。'
)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edit(t,a,b):
 if t.count(a)!=1:raise ValueError('Unexpected renderer source '+a[:50])
 return t.replace(a,b,1)
def go(dest,frames=None):
 sys.path.insert(0,str(V))
 from build import build
 f=frames or H/'stations'
 doc=json.loads((f/'r8-R-3706-six-stations.json').read_text())
 keys=doc['stationKeys'];xx=[]
 assert doc['auditSampleCount']==145 and doc['exactAuditedSceneFixedStockParts']==454 and len(keys)==6
 for k,item,note in zip(IDS,keys,NOTES,strict=True):
  p=f/item['sourceMPD']
  assert item['rawNativeMPDSHA256']==sha(p)
  assert not re.search(r'\b(?:geekservo|88738)[^ ]*\.dat',p.read_text(),re.I)
  xx.append(dict(id=k,label=f'距座位 +{item["distanceFromSeatPositiveY_mm"]:g} mm',
     file=item['sourceMPD'],sha=item['rawNativeMPDSHA256'],leaves=455,root='axial-core.ldr',
     note=note,origin='冻结R8 R翼单3706夹具和原145个采样。CAD为Y向下，正侧馈入至0。原版校验 '+doc['sourceRouteSHA256'],
     drawWitness={doc['trueMovingInstance']:dict(part='3706.dat',color='0x2a013b4')}))
 manifest=dict(schema=1,families=[dict(id='r8-r-install',label='四臂方案 · R翼试件',variants=[
  dict(id='3706-only-red-gate',label='同版3706一根轴馈入',note='6个真实取证站经过该原装入工位的145个样点复跑；仅R翼 455件，454件固定。台48.8mm，未装Y58。',samples=xx)])])
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'manifest.json';p.write_text(json.dumps(manifest,ensure_ascii=False))
  page=Path(t)/'native.html'
  build(p,f,R/'qc-handoff-six-share-staging/work-source/baseline',page)
  html=page.read_text()
 html=edit(html,'<title>QuadCuber · 原厂R8裸台架五站</title>','<title>QuadCuber · R8 R翼 3706原厂轴馈入</title>')
 html=edit(html,'<h1 id="main-title">R8 裸台架五站</h1>','<h1 id="main-title">R8 R翼 · 3706 真轴馈入</h1>')
 html=edit(html,'按相机或取证姿态检视五个原生站点。中间站由原杠杆公式直接求值。这里没有连续动画、实物动作或解方，也不是三案整机演示。','仅按原 +Y 进给检视六个冻结取证站；紫色为唯一被试轴，其余454件未动。到座未装Y58半套，不是实体安装、四翼动作或驱动。')
 html=edit(html,'<button id="next">下一个</button>','<button id="next">下一原生馈入站</button>')
 html=edit(html,'<button class="export" id="download">','<button id="request-collar">Y58半套装入（未有动作）</button><p id="route-stop" role="status"></p><button class="export" id="download">')
 html=edit(html," $('next').onclick=()=>{if(k<currentState().version.samples.length-1){k++;ui(false);}};",
   """ $('next').onclick=()=>{
   if(k>=currentState().version.samples.length-1)return;
   const f=currentState().sample;
   if(stage.dataset.ready!=='true'||stage.dataset.sample!==f.id||stage.dataset.root!==f.root){
     $('route-stop').textContent='当前原生网格未载入，不能推进。';return;
   }
   $('route-stop').textContent='';k++;ui(false);
   if(k===currentState().version.samples.length-1)$('route-stop').textContent='到座查验：未装Y58半套，停止。';
 };
 $('request-collar').onclick=()=>{$('route-stop').textContent='无同版 Y58 装入轨迹，保持原生姿态；不视为轴向锁定。';};""")
 dest.write_text(html)
 print(dest.name,sha(dest))
if __name__=='__main__':go(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
