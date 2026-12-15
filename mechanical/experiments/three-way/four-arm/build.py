"""Independent four-arm geometry and motion study. Not a controller."""
from collections import Counter
from pathlib import Path
import csv, json, math, subprocess, sys
import numpy as np
from scipy.spatial.transform import Rotation

DIR=Path(__file__).resolve().parent
ROOT=DIR.parents[3]
sys.path.insert(0,str(ROOT/'mechanical'))
import candidate as C
M=C.m
D=np.diag([1.,-1.,-1.])
I=np.eye(3)
AZ=np.array([[0,0,-1],[0,1,0],[1,0,0]])
BYZ=np.array([[1,0,0],[0,0,-1],[0,1,0]])
PIVOT=np.array([64.,80.,0.])
YAX=np.array([[0,-1,0],[1,0,0],[0,0,1]])
TRAVEL=40.8
BASE='db42e0c0c84695fbf099f002ac00652c7ab81a0d'

def native(n,pos,R=I,note='',color=14):
 return M.Part(n,color,np.asarray(pos,dtype=float)/.4,np.asarray(R),0,note)

def frame_parts():
 raw=(DIR/'r5-base.ldr').read_text()
 out=[]
 for i,l in enumerate(raw.splitlines(),1):
  if l.startswith('1 '):
   a=l.split();v=np.asarray(a[2:14],float)
   out.append(native(a[14],v[:3]*.4,v[3:].reshape(3,3),f'R5 frame B{i}',int(a[1])))
 assert len(out)==120
 return out

def lever_angle(drop):
 return math.degrees(math.asin((71.2+drop-PIVOT[1])/64))

def lever(drop):
 dy=71.2+drop-PIVOT[1]
 v=np.array([-math.sqrt(64**2-dy**2),dy,0.])/64
 A=np.stack([np.cross([0,0,1],v),[0,0,1],v],1)
 Q=PIVOT+64*v
 p=[native('40490.dat',PIVOT+[0,0,z]+32*v,A,f'64 mm inner arm {z}') for z in (-24,24)]
 p += [native('32524.dat',PIVOT+[0,0,32]-8*v,A,'short hand tab')]
 p += [native('2780.dat',PIVOT+[0,0,28]+t*v,AZ,'tab coupling pin',0) for t in (8,16)]
 p += [native('3707.dat',Q,AZ,'8L nose axle',0)]
 p += [native('3713.dat',Q+[0,0,z],I,f'nose bush {z}',71) for z in (-16,-8,0,8,16)]
 p += [native('32123a.dat',Q+[0,0,z],I,f'nose keeper {z}',71) for z in (-30,30)]
 return p

def pivot_parts():
 # Anchored 2-post towers: two independent frame holes per side, in BOTH
 # y=112 and y=128 beams. The 6536 90-degree block moves the z-axis bore
 # 8 mm inward from the post; two pinned tie beams stop yaw about the posts.
 out=[]
 for side,z,zz in [('N',-32.,-40.),('P',48.,40.)]:
  for x in (72.,96.):
   out.append(native('3707.dat',[x,104,z],YAX,f'mount post {side}-{x:g}',0))
   for y in (74.,86.,90.,102.,134.):
    out.append(native('32123a.dat',[x,y,z],BYZ,f'post collar {side}-{x:g}-{y:g}',71))
   for y in (80.,96.):
    out.append(native('6536.dat',[x,y,z],YAX,f'post crossblock {side}-{x:g}-{y:g}',71))
  # Local beam Z maps to global +X, local hole Y maps to +Z.
  beam_x=np.array([[0,0,1],[1,0,0],[0,1,0]])
  for y in (80.,96.):
   out.append(native('32316.dat',[80,y,zz],beam_x,f'mount bridge {side}-{y:g}',71))
   for x in ([88.] if y==80. else [64.,88.]):
    out.append(native('2780.dat',[x,y,(z+zz)/2],AZ,f'bridge pin {side}-{x:g}-{y:g}',0))
 out += [native('32073.dat',[64,80,-41],AZ,'split pivot N 5L',0),
         native('32073.dat',[64,80,36],AZ,'split pivot P 5L',0),
         native('32123a.dat',[64,80,-58],I,'negative keeper',71),
         native('32123a.dat',[64,80,54],I,'positive keeper',71)]
 return out

def index_parts():
 return [native(r['name'],np.array(r['position_ldu'])*.4,r['rotation'],r['id'],r['color'])
         for r in C.r1_rows if r['role']=='key']

ROLE={r['id']:r['role'] for r in C.rows}

def build():
 nodes=[]; joints=[]; actions=[]
 def nd(id,parent=None,pos=None,R=None,p=None):
  d=dict(id=id,parent=parent,position=np.round(D@(np.zeros(3) if pos is None else pos),7).tolist(),quaternion=np.round(Rotation.from_matrix(D@(I if R is None else R)@D).as_quat(),9).tolist())
  if p is not None: d.update(partId=p.name,meshId=p.name,color=p.color,approximate=p.name.lower()=='geekservo.dat')
  nodes.append(d)
 def j(id,node,typ,axis,mn,mx):
  joints.append(dict(id=id,nodeId=node,type=typ,axis=axis,min=mn,max=mx))
 def part(id,p,parent=None,origin=None):
  nd(id,parent,p.pos*.4-(np.zeros(3) if origin is None else origin),p.rot,p)
 nd('assembly',pos=[0,-140,0]);nd('tray','assembly');j('tray','tray','prismatic',[0,-1,0],0,TRAVEL)
 nd('lift','assembly',PIVOT);j('lift','lift','revolute',[0,0,1],0,lever_angle(TRAVEL)-lever_angle(0))
 base=frame_parts(); pivot=pivot_parts()
 core=[p for p in C.core_parts() if ROLE[p.note]!='lever']
 for i,p in enumerate(base+pivot): part(f'base_{i}',p,'assembly')
 for i,p in enumerate(core): part(f'core_{i}',p,'tray' if ROLE[p.note]=='moving' else 'assembly')
 for i,p in enumerate(lever(0)): part(f'lift_{i}',p,'lift',PIVOT)
 for a,p in zip('RL',index_parts()):
  key='key_'+a; nd(key,'assembly')
  j(key,key,'prismatic',[0,0,-1 if a=='R' else 1],0,24)
  part(key+'_element',p,key)
 basearm=C.module(0.,0.); sample=C.module(M.OPEN_S,0.); half=C.module(M.OPEN_S*.5,0.)
 def change(i,p):
  a=basearm[i];r=p.rot@a.rot.T; t=(p.pos-r@a.pos)*.4
  return r,t
 groups={}; members={}
 for i,b in enumerate(basearm):
  vals=[]
  for s in (half,sample):
   r,t=change(i,s[i]);vals+=list(np.round(r.ravel(),6))+list(np.round(t,6))
  key=(bool(b.head),*vals)
  if key not in groups: groups[key]=i
  members[i]=groups[key]
 for arm in M.ARMS:
  nd(arm,'assembly',R=M.ARM_ROT[arm]);nd(arm+'_roll',arm)
  j(arm+'_roll',arm+'_roll','revolute',[1,0,0],-360,360)
  for i in groups.values():
   host=arm+'_roll' if basearm[i].head else arm
   for k,a in [('x',[1,0,0]),('y',[0,1,0]),('z',[0,0,1]),('q',[0,0,1])]:
    nid=f'{arm}_g{i}_{k}'; nd(nid,host); j(nid,nid,'revolute' if k=='q' else 'prismatic',a,-200,200);host=nid
  for i,b in enumerate(basearm):part(f'{arm}_element{i}',b,f'{arm}_g{members[i]}_q')
 points={}
 for k in range(13):
  armset=C.module(M.OPEN_S*k/12,0.)
  points[k]={i:change(i,armset[i]) for i in groups.values()}
 def pose(drop,roll,openings):
  d={'tray':drop,'lift':lever_angle(drop)-lever_angle(0),'key_R':24.,'key_L':24.}
  for a in M.ARMS:
   d[a+'_roll']=roll[a]
   for i,(r,t) in points[openings[a]].items():
    q=D@r@D
    for k,val in zip('xyz',D@t): d[f'{a}_g{i}_{k}']=round(float(val),6)
    d[f'{a}_g{i}_q']=round(math.degrees(math.atan2(q[1,0],q[0,0])),6)
  return d
 def motion(id,label,keys,warning):
  frames=[]
  for index,k in enumerate(keys):
   if index==0:p=k;ts=[0.]
   else:p=keys[index-1];ts=[n/12 for n in range(1,13)]
   for t in ts:
    mix=lambda x,y:x+(y-x)*t
    roll={a:mix(p[2][i],k[2][i]) for i,a in enumerate(M.ARMS)}
    op={a:round(mix(p[3][i],k[3][i])) for i,a in enumerate(M.ARMS)}
    c=dict(position=[0,140+mix(p[4],k[4]),0]); typ=k[6] if len(k)>6 else None
    if typ=='flip':c['quaternion']=Rotation.from_euler('x',mix(p[7] if len(p)>7 else 0,k[7]),degrees=True).as_quat().tolist()
    if typ=='layer':
     angle=mix(p[7] if len(p)>7 else 0,k[7]);c['turn']=dict(axis='x',side=1,degrees=angle)
     if t==1:del c['turn'];c['moves']=[('R2' if abs(k[7])==180 else 'R' if k[7]<0 else "R'")]
    frames.append(dict(tMs=round(mix(p[0],k[0])),pose=pose(mix(p[1],k[1]),roll,op),cube=c,contact=k[5] if t==1 or p is k else p[5]))
  actions.append(dict(id=id,label=label,frames=frames,warning=warning))
 OO=[12]*4; CC=[0]*4; FB=[12,12,0,0]; LR=[0,0,12,12]; Z=[0]*4; LR90=[90,90,0,0]
 warns='设计演示：托盘传力接触、支点到框架的固定和全量扫掠尚未验收。'
 motion('load','装入 → 托盘与 F/B 交接 → 托盘退下',[
  (0,0,[50]*4,OO,68,'四臂开，托盘上限；放入演示'),(1050,0,[50]*4,OO,0,'托盘承重'),(2100,0,[50,50,0,0],OO,0,'托盘承重，F/B空转归零'),(3100,0,[50,50,0,0],FB,0,'托盘与 F/B 并存，确认两压头都吃力'),(4300,TRAVEL,[50,50,0,0],FB,0,'F/B承重，托盘向下退40.8 mm'),(5300,TRAVEL,LR90,FB,0,'F/B承重，R/L开夹调位'),(5800,TRAVEL,LR90,CC,0,'两对都夹紧，静止后才交接')],warns)
 for a,label in [(90,'R +90°'),(-90,'R −90°'),(180,'R 180°')]:
  motion(f'layer-{a}',label+' 分层拧动',[(0,TRAVEL,Z,CC,0,'F/B竖直承担反扭矩；R夹待转外层'),(1500,TRAVEL,[a,0,0,0],CC,0,'R到位，F/B仍固定中层','layer',-a)],'名义动画，未验证轮胎打滑及相邻层动态净空。')
 motion('flip','R/L 整方翻转 90°',[(0,TRAVEL,Z,LR,0,'R/L夹紧承重，F/B张开保持竖直','flip',0),(1500,TRAVEL,[-90,90,0,0],LR,0,'R/L同一世界轴转动整方，F/B让开','flip',90)],'名义动画，未验证同步、受载偏移及掉电保持。')
 motion('park','托盘接回 → 停靠',[(0,TRAVEL,[50,50,0,0],FB,0,'F/B承重，其余不动'),(1200,0,[50,50,0,0],FB,0,'托盘上位，确认接住才松 F/B'),(2200,0,[50,50,0,0],OO,0,'托盘承重，F/B已松开'),(3100,0,[50]*4,OO,0,'停靠姿态，不上电')],warns)
 scene=dict(id='four-arm',label='优化四臂',status='名义运动学 · 原夹头实机曾跨层，不可用于带载放行',warning='本视图按理想对中；已观察实机夹到邻层。夹头松旷、回差、受力下垂和轮胎压缩未被这套求解动画消除。杠杆的4.47 mm净空不表示夹头层缝净空。',description='R5 双层闭合框＋主线四臂＋低走短杠杆。带双柱框架接口；两端止点、预紧、实际负载与联锁尚待验收；已知库存少一只完整旋转驱动。',units='mm',axes='RH_Y_UP',cube=56,cubeCenter=[0,140,0],nodes=nodes,joints=joints,actions=actions)

 jaw_samples=[]
 for k in range(13):
  out={}
  for i,(r,t) in points[k].items():
   q=D@r@D
   for axis,val in zip('xyz',D@t):out[f'_g{i}_{axis}']=round(float(val),6)
   out[f'_g{i}_q']=round(math.degrees(math.atan2(q[1,0],q[0,0])),6)
  jaw_samples.append(out)
 motion('compare-load','参数同视角：F/B回零遇旧U杆',[
  (0,0,[50]*4,OO,0,'同一R5框及夹头，托盘承重'),
  (1400,0,[50,50,0,0],OO,0,'F/B回零；低置短杆与回转头包络名义分离 4.47 mm（局部）'),
  (2200,0,[50,50,0,0],FB,0,'F/B受力前仍由托盘支承')],warns)
 prior=[p for p in C.core_parts() if ROLE[p.note]=='lever']
 # Keep all frozen head/support/base instances at the same exact world pose.
 xs=[n for n in nodes if n['id']!='lift' and not n['id'].startswith(('lift_','key_'))
     and not (n['id'].startswith('base_') and int(n['id'].split('_')[-1])>=len(base))]
 zs=[j for j in joints if j['id'] not in ('lift','key_R','key_L')]
 old_nodes=[]
 for i,p in enumerate(prior):
  nd(f'old_lever_{i}','assembly',p.pos*.4,p.rot,p)
  old_nodes.append(nodes.pop())
 old_action={**actions[-1],'label':'旧R5高位U形杠杆 · 上位对照',
  'frames':[dict(f,pose={k:v for k,v in f['pose'].items() if k not in ('lift','key_R','key_L')},contact=(f['contact'].replace('低置短杆与回转头包络名义分离 4.47 mm（局部）','旧U形内臂进入下夹指扫掠区') if f['tMs']<2200 else '旧模型进入接管姿态，不能以此验证真实夹持')) for f in actions[-1]['frames']]}
 scene['comparison']=dict(id='r5-lever-swap',label='旧 R5 高位U杆 / 新 下置短杆',
  actionId='compare-load',anchor=[0,94,0],evidence='同一 R5 双层框、导轨、四臂和夹头，仅替换托盘致动和安装件。旧干涉是名义网格记录；AABB候选对不是实物碰撞次数。',
  common='R5 底框、原轮胎夹头、56mm名义方、主导轨沿用。亮黄色：本分支托盘致动变化。',
  old=dict(id='four-arm-r5-reference',label='旧 R5 高位U杆',status='名义旧模型，不作实机结果',
   units='mm',axes='RH_Y_UP',cube=56,cubeCenter=[0,140,0],nodes=xs+old_nodes,joints=zs,actions=[old_action]),
  fresh=dict(label='新 下置短杆 + 双柱轴座',actionId='compare-load',
             highlight=[n['id'] for n in nodes if n['id'].startswith('lift_') or (n['id'].startswith('base_') and int(n['id'].split('_')[-1])>=len(base))]),
  oldHighlight=[n['id'] for n in old_nodes])
 meta=dict(jaws=jaw_samples,noseY=71.2,pivotY=float(PIVOT[1]),reach=64)
 script='const scene='+json.dumps(scene,ensure_ascii=False,separators=(',',':'))+';'
 script+='if(globalThis.QuadFourArm)scene.engine=QuadFourArm.engine(QuadFourArm.rigFromSamples('+json.dumps(meta,separators=(',',':'))+'));'
 (DIR/'viewer-proposal.js').write_text('(()=>{'+script+'QUADCUBER_3D.register(scene);})();\n',encoding='utf-8')

 whole=base+pivot+core+lever(0)+[p.moved(I,[0,0,(1 if a=='R' else -1)*60]) for a,p in zip('RL',index_parts())]+C.state_parts({a:(M.OPEN_S,50) for a in M.ARMS})
 order=json.loads((ROOT/'mechanical/inputs/asset-order.json').read_text());assert all(C.resolve(p.name) in order for p in whole)
 assets='\n'.join('0 FILE '+n+'\n'+'\n'.join(C.files[n]) for n in order)+'\n'
 (DIR/'four-arm-prototype.mpd').write_text('0 FILE four-arm-prototype.ldr\n0 GEOMETRY PROTOTYPE - NO POWERED OR PHYSICAL ACCEPTANCE\n'+'\n'.join(p.ldraw() for p in whole)+'\n'+assets,encoding='utf-8')
 with (DIR/'bom.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['LDraw Part','LDraw Color','Quantity'])
  for (name,c),n in sorted(Counter((p.name,p.color) for p in whole).items()):w.writerow([name,c,n])
 assert len(whole)==sum('partId' in n for n in nodes)
 print(f'Four-arm nominal MPD: {len(whole)} parts; {len(actions)} interactions; no physical acceptance.')

if __name__=='__main__':build()
