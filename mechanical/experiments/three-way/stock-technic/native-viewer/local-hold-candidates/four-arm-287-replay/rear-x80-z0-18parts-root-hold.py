import sys,numpy as np, itertools
import argparse,hashlib,json
from pathlib import Path
# RESEARCH HOLD. F/B rotor root geometry only, not an integrated solver.
# Source parent 954dd76d262df1bb3065c3bba993d623a643e114.
# Reproduction: python this.py <c5835d mechanical> <strict checker directory> <ldraw root> --official-zip <complete.zip> --emit-overlay-poses --fb-open-13 --fb-crossbar-hold --guide-flex-hold
# 18 stock candidate parts, 13 jaw openings, 24 intended strict joint intersections each; no additional candidate crossings.
# 104 near-arm checks with no AABB candidates, not whole-machine. Original gear/44294 supports unchanged. No force, preload, hardware, end stop or solve approval.
p=argparse.ArgumentParser(description='Historical c5835d nominal F/B Z0 root test, HOLD')
p.add_argument('mechanical',type=Path);p.add_argument('strict_path',type=Path)
p.add_argument('ldraw',type=Path,help='LDraw library root containing official parts/32063.dat, parts/3737.dat, p/axleend2.dat')
p.add_argument('--pose',type=int,default=0,choices=range(13))
p.add_argument('--fb-crossbar-hold',action='store_true',help='Install two-axis X96 F/B crossbar design; experimental only')
p.add_argument('--emit-overlay-poses',action='store_true',help='Emit JSON lines for all geometry poses without validation')
p.add_argument('--virtual-close-mm',type=float,default=0,help='CAD only; extra shoe closure in mm')
p.add_argument('--official-zip',type=Path,help='Official complete LDraw ZIP (required for this model)')
p.add_argument('--guide-flex-hold',action='store_true')
p.add_argument('--scan',action='store_true',help='Scan both true drive links in 13 discrete poses')
p.add_argument('--asymmetric-closed-probe',action='store_true',help='All six pairs in unmounted asymmetric closing occupancy')
p.add_argument('--fb-open-13',action='store_true',help='Experimental true 80-part F/B 13 mm stroke, unresolved central coupling')
p.add_argument('--fb-return',action='store_true',help='Include new F/B front and rear return construction (not restrained/actuated)')
p.add_argument('--layer-budget',action='store_true',help='Bound neighbor-layer axial clearance using every original mesh triangle vertex')
args=p.parse_args()
for f,h in [('candidate.py','8d8afb59e15e700b29d38a89e32537cba37298ad'),('inputs/baseline_model.py','aae1f20d27b32b565268c822996623e05d6a838f')]:
 raw=(args.mechanical/f).read_bytes(); assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
sys.path[:0]=[str(args.mechanical),str(args.strict_path)]
import candidate as C,geometry as G
def read_part(f):
 q=args.ldraw/f
 if q.is_file():return q.read_text().splitlines()
 RubberZ(f.split('/')[-1])
 return C.files[f.split('/')[-1]]
import zipfile
if args.official_zip is None: raise SystemExit('Specify --official-zip for the official OEM parts archive.')
_zip=zipfile.ZipFile(args.official_zip)
_zindex={n.removeprefix('ldraw/').lower().replace('\\','/'):n for n in _zip.namelist() if n.lower().endswith('.dat')}
def RubberZ(n):
    n=n.lower().replace('\\','/')
    if n in _done:return
    _done.add(n)
    p=next(_zindex[k] for k in (n,'p/'+n,'parts/'+n) if k in _zindex)
    dat=_zip.read(p).decode('latin1').splitlines()
    C.files[n]=dat
    for line in dat:
        t=line.split()
        if len(t)>14 and t[0]=='1':RubberZ(' '.join(t[14:]))
_done=set()
RubberZ('45590.dat')

placements=[]
geom_placements={}
def reset():
 placements.clear()
 geom_placements.clear()
D=np.diag([1.,-1.,-1.]); S=np.array([[1,0,0],[0,0,-1],[0,1,0]]); Y=np.array([[0,0,1],[1,0,0],[0,1,0]]); Z=np.array([[0,1,0],[0,0,1],[1,0,0]]); A=np.array([[0,-1,0],[1,0,0],[0,0,1]])
def M(n,R,q):
 record=dict(part=n+'.dat',position_mm=np.asarray(q).tolist(),rotation=R.tolist())
 placements.append(record)
 triangles=C.mesh(n+'.dat')*.4@R.T+q
 geom_placements[id(triangles)]=record
 return triangles
news=[('near32278',M('32278',S,[40,0,z]))for z in[-16,16]]+[('far32525',M('32525',S,[40,0,z]))for z in[-56,56]]
news +=[('guide3707',M('3707',Z,[40,y,z]))for y in[-40,-8,8,40]for z in[-36,36]]
for sy,sz in itertools.product([-1,1],repeat=2):
 T=np.array([[0,0,1],[0,-sz,0],[sz,0,0]])
 for n,r,t in [('32140',T,[48,sy*40,sz*16]),('6536',A,[48,sy*48,sz*24]),('front4519',Z,[40,sy*48,sz*20]),('mid4519',Y,[48,sy*44,sz*24]),('rear3705',Y,[64,sy*36,sz*16])]:
  mesh=n[-4:] if n not in ['32140','6536'] else n;news.append((n+f':{sy}/{sz}',M(mesh,r,t)))

# v2 static carriage joints; X pins, shoe spacers, half-bush limits, circular followers.
Q=np.array([[0,1,0],[0,0,1],[1,0,0]])
Xb=np.array([[0,0,1],[0,1,0],[-1,0,0]])
def carriage(travel):
 out=[]
 for sy,sz in itertools.product([-1,1],repeat=2):
  z=sz*(32+travel)
  out.append(('shoe',M('32523',Q,[24,24*sy,z])))
  for k in [16,32]:
   y=k*sy;sgn=(-1 if k==16 else 1)*sy
   out.append(('block',M('6536',np.diag([1.,sgn,sgn]),[40,y,z])))
   out.append(('xaxle',M('3705',np.eye(3),[32,y,z])))
   out.extend(('xbush',M('32123a',Xb,[x,y,z]))for x in [18,30,34,46])
 return out

C.files['32063.dat']=read_part('parts/32063.dat')
C.files['3737.dat']=read_part('parts/3737.dat')
C.files['axleend2.dat']=read_part('p/axleend2.dat')
def links(x,ys):
 dist=x-40
 r=np.sqrt(40**2-dist**2)
 q=[]
 for sz in [-1,1]:
  u=np.array([dist/40,0,-sz*r/40]);w=np.array([0.,1.,0.])
  R=np.column_stack((np.cross(w,u),w,u))
  # 32524 first to sixth: use local z=-24 and +16 (last hole extends 8mm beyond inner end).
  centre=np.array([56,ys[0 if sz<0 else 1],sz*r])+u*20
  q.append(('32063link',M('32063',R,centre)))
 return q
skip=set(range(120,154))|set(range(158,162))|set(range(163,167))
outx=[24,40,56]
def platform(travel):
 out=[]
 for sz in [-1,1]:
  z=sz*(32+travel)
  out.extend(('middle32523',M('32523',Q,[48,y,z]))for y in [-24,24])
  
  for sy in [-1,1]:
   out.append(('shoe',M('32523',Q,[24,24*sy,z])))
   for k in [16,32]:
    y=k*sy;sgn=(-1 if k==16 else 1)*sy
    out.append(('block',M('6536',np.diag([1.,sgn,sgn]),[40,y,z])))
    out.append(('xaxle',M('3707',np.eye(3),[48,y,z])))
    out.extend(('xbush',M('32123a',Xb,[x,y,z]))for x in ([18,30,34,62] if k==16 else [18,30,34,54,58,62]))
 return out
def outputs(travel):
 res=[]
 for sz in [-1,1]:
  z=sz*(32+travel); R=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
  res.extend(('output6536',M('6536',R,[56,y,z]))for y in [-16,16])
  res.append(('output3705',M('3706',Y,[56,0,z-8*sz])))
 return res
fixed=list(placements)
print_lines=[]
for k,x in enumerate(np.linspace(71.750716,58.827645,13)):

 ys=(-10,10)
 reset()
 if args.virtual_close_mm and k==0:
  RR0=np.sqrt(40**2-(71.750716-40)**2)
  x=40+np.sqrt(40**2-(RR0-args.virtual_close_mm)**2)
 travel=np.sqrt(40**2-(x-40)**2)-np.sqrt(40**2-(71.750716-40)**2)
 out=platform(travel)+outputs(travel); ll=links(x,ys)
 R=D@C.m.ARM_ROT['R']
 old=C.module(max(0,min(C.m.OPEN_S,(71.750716-x)/.4)),90)
 Y=np.array([[0,0,1],[1,0,0],[0,1,0]])
 center=[x+16,0,0]
 head=[('32013shift',M('32013',R@old[154].rot,R@old[154].pos*.4+[16,0,0])),('3737short',M('3737',R@old[162].rot,[x+60,0,0])),
 ('cross3705',M('3705',Y,center)),('spacer-',M('32123a',S,[x+16,-6,0])),('spacer+',M('32123a',S,[x+16,6,0])),
 ('retainer-',M('32123a',S,[x+16,-14,0])),('retainer+',M('32123a',S,[x+16,14,0]))]
 g=C.module(0,90)[115]
 guide=M('39793',R@g.rot,R@g.pos*.4+[16,0,0])
 placements[-1].update(group='STATIC_UNMOUNTED', caution='not attached; excluded from rotating group; optional static candidate only')
 if k==args.pose or args.emit_overlay_poses:
  chosen=dict(status='HOLD',arms='R-only, historical roll90',origin_mm=[0,140,0],source='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f',pose=k,
              removals=sorted(skip|{115,154,155,156,157,162}),travel_mm=travel,parts=fixed+placements.copy(),
              missing=['static 39793 attachment (not validated / not buildable yet)','physical pivot fit','hard captures','grounding rear guide','axis service path','whole-machine continuous motion'])
 if k==args.pose and args.layer_budget:
  chosen['layer_budget']=[]
  for angle in (0,0.5,1,2,3,5,7,9,10):
   r=np.deg2rad(angle); gaps=[]
   for part in chosen['parts']:
    if part.get('group')=='STATIC_UNMOUNTED': continue
    t=C.mesh(part['part'])*.4@np.asarray(part['rotation']).T+part['position_mm']
    gap=float(np.min(t[:,:,0]*np.cos(r)-np.hypot(t[:,:,1],t[:,:,2])*np.sin(r))-56/6)
    gaps.append((gap,part['part'],part['position_mm']))
   limiting=min(gaps)
   chosen['layer_budget'].append(dict(tilt_deg=angle,nominal_gap_mm=limiting[0],
      at_0p5mm_offset_and_57mm_cube=limiting[0]-0.5-1/6,
      at_0p8mm_offset_and_57mm_cube=limiting[0]-0.8-1/6,
      at_1mm_offset_and_57mm_cube=limiting[0]-1-1/6,
      limiting_part=limiting[1],limiting_position_mm=limiting[2]))
 if k==args.pose and args.fb_return:
  i0=len(placements)
  dz=travel
  XQ=np.array([[0,0,1],[0,1,0],[-1,0,0]])
  YQ=np.array([[0,0,1],[1,0,0],[0,1,0]])
  out=[]
  for sz,sy in itertools.product([-1,1],repeat=2):
   z=sz*(32+dz);z2=z-8*sz
   r=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
   for y in [8*sy,16*sy]:
    out.append(('3705.dat',M('3705',np.eye(3),[40,y,z])))
    for x in [40,48]:out.append(('6536.dat',M('6536',r,[x,y,z])))
  for sz in [-1,1]:
   z=sz*(32+dz);z2=z-8*sz
   out.append(('32524.dat',M('32524',XQ,[56,0,z2])))
   for x in [40,48]:out.append(('3707.dat',M('3707',YQ,[x,0,z2])))

  for sz in [-1,1]:
   z=sz*(32+dz)-8*sz
   for y in [-8,8]:
    R0=np.array([[0,0,1],[1,0,0],[0,1,0]])
    R1=np.array([[0,0,-1],[1,0,0],[0,-1,0]])
    RQ=np.array([[0,1,0],[-1,0,0],[0,0,1]])
    for idx,x in enumerate([64,72]):
     out.append(('6536.dat',M('6536',R0 if idx==0 else R1,[x,y,z])))
     out.append(('4519.dat',M('4519',YQ,[x,y/2,z])))
     out.append(('3705.dat',M('3705',np.eye(3),[76,y,z+(8 if idx==0 else -8)])))
    out.append(('32523.dat',M('32523',RQ,[80,y,z])))

  hits=[]
  for i,(n,V) in enumerate(out):
   for m,T in out[:i]:
    if h:=G.strict(V,T):hits.append([n,m,h['world_mm']])
  local_parts=placements[i0:]
  P0=D@C.m.ARM_ROT['R']
  placements_by_arm={}
  for arm in ('F','B'):
   A0=D@C.m.ARM_ROT[arm]@C.m.rot_x(-90)@P0.T
   placements_by_arm[arm]=[dict(part=p0['part'],position_mm=(A0@p0['position_mm']).tolist(),rotation=(A0@p0['rotation']).tolist()) for p0 in local_parts]
  chosen['fb_return_hold']=dict(parts=placements_by_arm,local_count=len(local_parts),hits=hits,warning='F/B return linkage only; still excludes independent guide frame, drive inputs, shoe mounting, and positive capture.')
 if k==args.pose and args.asymmetric_closed_probe:
  assert args.pose==0, 'Closed frame only, not a mechanism'
  V=[(p['part'],p['position_mm'],C.mesh(p['part'])*.4@np.array(p['rotation']).T+p['position_mm'])
       for p in chosen['parts'] if p['part']!='39793.dat' and p['position_mm'][0]<90]
  P0=D@C.m.ARM_ROT['R']
  C.files['87083.dat']=read_part('parts/87083.dat')


  # Four-arm closed occupancy screen; not an assembly because rear support and forward/cross transfer are still absent.
  geo={}
  assembly_by_arm={}
  for arm,roll in [('R',90),('L',90),('F',0),('B',0)]:
   T0=D@C.m.ARM_ROT[arm]@C.m.rot_x(roll-90)@P0.T
   geo[arm]=[]
   assembly_by_arm[arm]=[]
   for n,p,U in V:
    x,y,z=p; q=np.array(p,dtype=float); U=U.copy()
    if arm in ('R','L'):
     if abs(y)==32 and (n=='32123a.dat' or (n=='3707.dat' and x==48)):
      U=U+[0,-8*np.sign(y),0]; q[1]-=8*np.sign(y)
    else:
     if n=='3707.dat' and x==48:
      y1=(8 if abs(y)<30 else 16)*np.sign(y)
      U=M('87083',np.eye(3),[36,y1,z]); n='87083.dat';q=np.array([36,y1,z])
     elif n=='32123a.dat' and x in [18,30,34,62]:continue
     elif n=='32523.dat' and x==24:
      U=U+[0,-8*np.sign(y),0];q[1]-=8*np.sign(y)
     elif x>=34:U=U+[32,0,0];q[0]+=32
    geo[arm].append((n,q,U@T0.T))
    original=next((p0 for p0 in chosen['parts'] if p0['part']==n and p0['position_mm']==p),None)
    local_r=np.eye(3) if n=='87083.dat' else np.array(original['rotation'])
    assembly_by_arm[arm].append(dict(part=n,position_mm=(T0@q).tolist(),rotation=(T0@local_r).tolist()))
  pairs=[]
  for a0,b0 in itertools.combinations(geo,2):
   hits=[]
   for n,pa,T in geo[a0]:
    for m,pb,U in geo[b0]:
     if h:=G.strict(T,U):hits.append((n,m,h['world_mm']))
   pairs.append(dict(arms=[a0,b0],count=len(hits),examples=hits[:5]))
  chosen['asymmetric_closed_occupancy_only']=dict(pairs=pairs,placements=assembly_by_arm,warning='Unsustained component occupancy only: rear frame and drive deliberately repositioned, no rigid connection, fixed robot/frame/cube unintended fits not checked.')
 if (k==args.pose or args.emit_overlay_poses) and args.fb_open_13:
  n0=len(placements)
  xb=108.66060555964672-9.110650931734899*k/12
  if args.virtual_close_mm and k==0:xb=72+np.sqrt(40**2-(16-args.virtual_close_mm)**2)
  dz=float(np.sqrt(40**2-(xb-72)**2)-16)
  XQ=np.array([[0,0,1],[0,1,0],[-1,0,0]])
  YQ=np.array([[0,0,1],[1,0,0],[0,1,0]])
  P0=D@C.m.ARM_ROT['R']
  CM=D@C.m.ARM_ROT['F']@C.m.rot_x(-90)@P0.T
  out=[]
  for sz,sy in itertools.product([-1,1],repeat=2):
   z=sz*(32+dz);z2=z-8*sz
   r=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
   for y in [8*sy,16*sy]:
    if not args.fb_crossbar_hold:
     out.append(('3705_X',M('3705',np.eye(3),[40,y,z])))
     for x in [40,48]:out.append(('6536',M('6536',r,[x,y,z])))
    elif abs(y)==8:
     out.append(('innerFB3706',M('3706',np.eye(3),[44,y,z])))
     for x in [56,64]:out.append(('innerFB6536',M('6536',r,[x,y,z])))
    else:
     out.append(('outerFB6536',M('6536',r,[56,y,z])))
  for sz in [-1,1]:
   z=sz*(32+dz);z2=z-8*sz
   out.append(('32524_central',M('32524',XQ,[56,0,z2])))
   for x in ([56,64] if args.fb_crossbar_hold else [40,48]):
    n='32073' if args.fb_crossbar_hold else '3707'
    out.append(('front_cross',M(n,YQ,[x,0,z2])))

  for sz in [-1,1]:
   z=sz*(32+dz)-8*sz
   for y in [-16,16]:
    R0=np.array([[0,0,1],[1,0,0],[0,1,0]])
    R1=np.array([[0,0,-1],[1,0,0],[0,-1,0]])
    RQ=np.array([[0,1,0],[-1,0,0],[0,0,1]])
    for idx,x in enumerate([64,80]):
     out.append(('rear6536',M('6536',R0 if idx==0 else R1,[x,y,z])))
     if not args.fb_crossbar_hold:out.append(('rearYaxle-historical-reference',M('3705',YQ,[x,y/2,z])))

     if not args.fb_crossbar_hold:out.append(('rearXaxle',M('3705',np.eye(3),[84,y,z+(8 if idx==0 else -8)])))
     elif idx==(1 if sz>0 else 0):out.append(('rearXaxle',M('3705',np.eye(3),[84,y,z-8*sz])))
    out.append(('rear32523',M('32523',RQ,[88,y,z])))

  for sz in [-1,1]:
   z=sz*(16+dz)
   u=np.array([(xb-72)/40,0,-z/40]); w=np.array([0.,1.,0.])
   out.append(('new32063',M('32063',np.column_stack((np.cross(w,u),w,u)),[72,6*sz,z]+u*20)))
   rb=np.array([[0,0,1],[1,0,0],[0,1,0]])
   out.append(('new4519output',M('4519',rb,[72,0,z])))
  old=C.module(0,0); ff=D@C.m.ARM_ROT['F']
  Qc=CM.T@ff@old[154].rot
  out.append(('new32013',M('32013',Qc,[xb,0,0])))
  rb=np.array([[0,0,1],[1,0,0],[0,1,0]])
  out.append(('new4519input',M('4519',rb,[xb,0,0])))
  for y in [-10,10]:
   z0=np.array([[1,0,0],[0,0,-1],[0,1,0]])
   out.append(('new32123a',M('32123a',z0,[xb,y,0])))

  for sz in [-1,1]:
   z=sz*(16+dz)
   R=np.array([[0,0,1],[0,1,0],[-1,0,0]])
   if sz==1:R=C.m.rot_x(180)@R
   out.append(('centre32140',M('32140',R,[72,0,z])))
  if not args.fb_crossbar_hold:
   for sz in [-1,1]:
    z=sz*(32+dz)
    for ys in [-1,1]:
     R=np.array([[1,0,0],[0,0,-sz],[0,sz,0]])
     for y in [8,16]:
      out.append(('outer6536',M('6536',R,[56,y*ys,z])))
    out.append(('outer32524',M('32524',XQ,[56,0,z+8*sz])))
    out.append(('outer3707',M('3707',YQ,[56,0,z+8*sz])))
  if args.fb_crossbar_hold:
   CY=np.array([[0,1,0],[0,0,1],[1,0,0]])
   YY=np.array([[0,0,1],[1,0,0],[0,1,0]])
   N=[]
   for sz in [-1,1]:
    z=sz*(32+dz)
    N.append(('crossbar32524',M('32524',CY,[96,0,z])))
    for y in [-16,16]:
     N.append(('fb_integrated_X3737',M('3737',np.eye(3),[60,y,z])))
    for y in [-8,8]:
     r=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
     N.append(('drive-cross6536',M('6536',r,[88,y,z])))
    N.append(('centreY-4519',M('4519',YY,[88,0,z-8*sz])))
    # second non-coaxial root; long X shafts from X80 leading block to X96 crossbar
    for y in [-8,8]:
     rr=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
     N.append(('second6536',M('6536',rr,[80,y,z])))
     N.append(('commonX3705',M('3705',np.eye(3),[88,y,z])))
    N.append(('secondY3706',M('3706',YY,[80,0,z-8*sz])))
   axles=[]
   for part in placements[n0:]:
    if part['part'] not in {f'{x}.dat' for x in [3705,3706,3707,32062,32073,4519,3737,87083]}:continue
    R=np.asarray(part['rotation']); q=np.asarray(part['position_mm']); T=C.mesh(part['part'])*.4@R.T+q
    axis=np.argmax(np.abs(R[:,0])); lo=np.min(T[:,:,axis]);hi=np.max(T[:,:,axis])
    axles.append([part['part'],int(axis),q.tolist(),float(lo),float(hi)])
   overlaps=[]
   for i,(p0,a,q,w,u) in enumerate(axles):
    for p1,b,r,v,t in axles[:i]:
     if a!=b:continue
     if any(abs(q[f]-r[f])>1e-6 for f in range(3) if f!=a):continue
     s=min(u,t)-max(w,v)
     if s>1e-6:overlaps.append([p0,p1,q,r,s])
   pins=[]
   for sy in [-1,1]:
    N.append(('outerMother32524',M('32524',np.eye(3),[64,32*sy,0])))
    for z in [-24,-8,8,24]:
     R=np.array([[0,0,sy],[sy,0,0],[0,1,0]])
     pins.append(('two_layer2780',M('2780',R,[64,28*sy,z])))
   OLD=[]
   fh=C.module(0,0)
   ff=D@C.m.ARM_ROT['F']
   for idx,p in enumerate(fh):
    if idx in skip or idx in (98,99,100,101,102,103,104,107,108,109,110,111,112,113,115,116,117,118,119,154,155,156,157,162): continue
    OLD.append((str(idx)+'-'+p.name,C.world(p)@ff.T@CM))
   N+=pins
   assembly_hits=[]
   cand=out+N
   for ii,(n,T) in enumerate([] if args.emit_overlay_poses or args.guide_flex_hold else cand):
    for m,V in cand[:ii]+OLD:
     if h:=G.strict(T,V):assembly_hits.append([n,m,h['world_mm']])
   chosen['fb_crossbar_hold']=dict(added_part_count=len(N),total_part_count=len(N)+len(out),
       removed_original_fb_carrier_indices=[98,99,100,101,102,103,104,107,108,109,110,111,112,113], strict_crossbar_witnesses=assembly_hits, axle_intervals=axles, coincident_axle_intervals=overlaps,
       status='HOLD: check hard axle captures, complete whole-machine geometry and physically validate reaction forces')
   if not args.guide_flex_hold:out+=N
  if args.guide_flex_hold:
    flex_by_side=[]
    placed_before_flex=len(placements)
    RUB=np.array([[0,0,1],[0,1,0],[-1,0,0]])
    for sz,sy in itertools.product([-1,1],repeat=2):
     z=sz*(32+dz)
     RR=RUB if sz>0 else C.m.rot_x(180)@RUB
     flexible_body=M('45590',RR,[56,16*sy,z])
     sho=M('32523',Q,[24,16*sy,z])
     V=M('3706',np.eye(3),[44,16*sy,z])
     QV=np.array([[0,1,0],[-1,0,0],[0,0,1]])
     U=M('6536',np.array([[1,0,0],[0,0,sz],[0,-sz,0]]),[40,16*sy,z-8*sz])
     T=M('4519',np.eye(3),[60,16*sy,z-8*sz])
     C0=np.array([[0,0,1],[1,0,0],[0,1,0]])
     XP=np.array([[0,0,1],[0,1,0],[-1,0,0]])
     extensions=[]
     for xx in [40,48]:
      inner_trial_body=M('6536',np.array([[1,0,0],[0,0,sz],[0,-sz,0]]),[xx,8*sy,z-8*sz])
      Pin=M('32062',C0,[xx,12*sy,z-16*sz])
      extensions.extend([('inner_bracket6536',inner_trial_body),('new_mediumY32062',Pin)])
     for xx in []:
      J=M('6536',np.array([[1,0,0],[0,0,sz],[0,-sz,0]]),[xx,16*sy,z-8*sz]); extensions.append(('input-6536',J))
     RY=np.array([[0,0,1],[0,1,0],[-1,0,0]])
     T0=M('32523',RY,[48,24*sy,z-16*sz])
     extP=[]
     for xx in [40,48]:
       J=M('2780',C0,[xx,20*sy,z-16*sz]); extP.append(('real_anchorY2780',J))
     extensions=[e for e in extensions if e[0] in ('input-6536',)]
     End=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
     A4=M('6536',End,[56,32*sy,z-8*sz])
     P4=M('2780',C0,[56,28*sy,z-16*sz])
     K=M('6536',np.array([[1,0,0],[0,0,-sz],[0,sz,0]]),[56,24*sy,z])
     J=M('2780',C0,[56,28*sy,z-8*sz])
     XA=M('3706',np.eye(3),[76,24*sy,z]);
     AB=M('32525',CY,[96,0,z])
     own=[('45590',flexible_body),('shoe',sho),('short32062-shoe',V),('separate4519',T),('true_outside_3L',T0)]+extensions+extP+[('branch-to-return6536',A4),('branch-pin2780',P4),('stagger6536',K),('stagger-Pin2780',J),('rear_X3706',XA),('new_wider_X96_32525',AB)]
     flex_by_side.extend(own if sy==-1 else [(nm,mm)for nm,mm in own if nm!='new_wider_X96_32525'])
    base_keep=[(n,T) for n,T in out+N if n not in ('crossbar32524','fb_integrated_X3737','innerFB3706')]
    for sz,sy in itertools.product([-1,1],repeat=2):
     z=sz*(32+dz)
     new_inner=M('3705',np.eye(3),[52,8*sy,z])
     base_keep.append(('inner_stage_only_3705',new_inner))

    out_back=[(n,mesh) for n,mesh in out+N if n not in ['fb_integrated_X3737','innerFB3706']]
    out_back=[(n,T) for n,T in out_back if not((n in ['outerFB6536','front_cross','rear6536'] and any(abs((T.min(axis=(0,1))[0]+T.max(axis=(0,1))[0])/2-x)<1 for x in [56,64])))]
    for sz,sy in itertools.product([-1,1],repeat=2):
     z=sz*(32+dz)
     r=np.array([[1,0,0],[0,0,sz],[0,-sz,0]])
     Q1=np.array([[0,0,1],[1,0,0],[0,1,0]])
     out_back.append(('new_ear_X64',M('6536',r,[64,sy*16,z-8*sz])))
     Qx=np.array([[0,0,1],[0,1,0],[-1,0,0]])
     out_back.append(('new_lane_bridge',M('32523',Qx,[68 if sz>0 else 76,16*sy,z-24*sz])))
     out_back.append(('lane_front_anchor',M('6536',r,[60 if sz>0 else 76,(8 if sz>0 else 24)*sy,z-16*sz])))
     out_back.append(('lane_front_Y_pin',M('2780',YQ,[60 if sz>0 else 76,(12 if sz>0 else 20)*sy,z-24*sz])))
     # True top- and bottom-level Y cross ends, distinct X64/X80 planes.
     for ii,xj_outer in enumerate([76 if sz>0 else 84]):
      out_back.append(('lane_front_alternateSet',M('6536',np.array([[1,0,0],[0,0,-sz],[0,sz,0]]),[xj_outer,24*sy,z-32*sz])))
      out_back.append(('lane_front_Y_cross',M('2780',YQ,[xj_outer,20*sy,z-24*sz])))
    OLD=[(nn,M('32523',Qx,[80,40*np.sign((T.min(axis=(0,1))[1]+T.max(axis=(0,1))[1])/2),8*np.sign((T.min(axis=(0,1))[2]+T.max(axis=(0,1))[2])/2)])) if nn in ('96-32526.dat','97-32526.dat','105-32526.dat','106-32526.dat') else (nn,T) for nn,T in OLD]
    for ni,(nn,Aa) in enumerate(OLD):
     if k!=0 or nn not in ('96-32526.dat','97-32526.dat','105-32526.dat','106-32526.dat'):continue
     for mm,Bb in OLD[:ni]+out_back:
      if np.any(Aa.min(axis=(0,1))>Bb.max(axis=(0,1))) or np.any(Bb.min(axis=(0,1))>Aa.max(axis=(0,1))):continue
      if hit:=G.strict(Aa,Bb):print('REBUILT_MOTHER',nn,mm,hit['world_mm'],file=sys.stderr,flush=True)
    # X80 26-piece root chain, original drive maintained.
    for y,z in itertools.product([-1,1],repeat=2):
     out_back.append(('new_root32523',M('32523',Qx,[88,24*y,8*z])))
     out_back.append(('new_root_6558',M('6558',YQ,[80,32*y,8*z])))
    for y in [-1,1]:
     out_back.append(('new_root_crossY32',M('32524',np.eye(3),[80,32*y,0])))
     for xp in [72,88]:
      out_back.append(('new_outer_Y48_post',M('32523',np.eye(3),[xp,48*y,0])))
      for zp in [-8,8]:
       out_back.append(('new_outer_post_pin',M('2780',YQ,[xp,44*y,zp])))
    for i in range(115,120): 
     pp=C.module(0,0)[i]
     OLD.append((str(i)+'-'+pp.name,C.world(pp)@ff.T@CM))
    for n,W in []:
     if n not in ['45590','short32062-shoe','separate4519']:continue
     H=[]
     for m,Vv in out_back+OLD:
      if h:=G.strict(W,Vv):H.append([m,h['world_mm']])
     print('rearward 45590 screening envelope',k,n,W.min(axis=(0,1)).tolist(),W.max(axis=(0,1)).tolist(),H,file=sys.stderr,flush=True)
    pass
    final_mesh=base_keep+flex_by_side
    QR=np.array([[0,0,1],[1,0,0],[0,1,0]])
    ZA=np.array([[0,0,1],[0,-1,0],[1,0,0]])

    G_mesh=[]
    RYn=np.array([[0,0,1],[1,0,0],[0,1,0]])
    target=[]
    for sz,sy in itertools.product([-1,1],repeat=2):
     z=sz*(32+dz)
     g= M('32523',RYn,[64,32*sy,z+8*sz])
     h= M('32523',RYn,[64,32*sy,z+24*sz])
     Rpoint=np.diag([1,sy,sy])
     first=M('6536',Rpoint,[56,24*sy,z]); 
     check=[]
     for nm,T in [('moveGuidePlateX56',g),('fixedGuidePlateX56',h),('orthoArmX48',first)]:
      rr=[]
      for n,W in []:
       if hh:=G.strict(T,W):rr.append([n,hh['world_mm']])
      pass
      target.append((nm,geom_placements[id(T)],T))


    FBtrial=[(n,T) for n,T in flex_by_side if n in ('45590','shoe','short32062-shoe','separate4519')]+[(n,m) for n,_,m in target]+out_back
    # Full local (not whole machine) 13-step moving assembly, same source. Preserve old gear train.
    existing=[(n,T) for n,T in FBtrial+OLD if not n.startswith(('new_root','new_outer'))]
    cand=[]
    for y in [-1,1]:
      cand += [('Z0-ring6558',M('6558',YQ,[96,24*y,0])),('Z0_outer32523',M('32523',Qx,[88,32*y,0])),('Z0_three_pin',M('6558',YQ,[88,40*y,0]))]
      for xp in [72,88]:
       cand.append(('new_outer_Y48',M('32523',np.eye(3),[xp,48*y,0])))
       for z in [-8,8]:cand.append(('new_outer2780',M('2780',YQ,[xp,44*y,z])))
    hits=[]
    for i,(nn,U) in enumerate(cand):
      for m,T in existing+cand[:i]:
       if h:=G.strict(U,T):hits.append([nn,geom_placements[id(U)]['position_mm'],m])
    print('FULLPOSE',k,len(cand),len(hits),json.dumps(hits),file=sys.stderr,flush=True)
    FBtrial=[(n,T) for n,T in FBtrial if not n.startswith(('new_root','new_outer'))]+cand
    # source OLD contains historical original 39793/6558, retain those and the genuine adjusted four mother beams.
    emit_local={}
    for arm in 'RLFB':
     roll=90 if arm in 'RL' else 0
     TT=D@C.m.ARM_ROT[arm]@C.m.rot_x(roll-90)@P0.T
     vals=[]
     if arm in 'RL':
      RubberZ('87083.dat')
      for raw in chosen['parts']:
       x,y,z=raw['position_mm'];n=raw['part']
       if x>=90 or raw.get('group')=='STATIC_UNMOUNTED':continue
       qq=np.array([x,y,z]);rr=np.asarray(raw['rotation'])
       if n=='3707.dat' and x==48 and abs(y)==32:
        n='87083.dat';qq[0]=35.2;qq[1]-=8*np.sign(y);rr=np.diag([-1,1,-1])
       elif abs(y)==32 and n=='32123a.dat' and x in [18,30,34,54,58,62]:continue
       vals.append((n,(C.mesh(n)*.4@rr.T+qq)@TT.T))
     else:
      vals=[(n,T@TT.T) for n,T in FBtrial]+[(n,T@TT.T) for n,T in OLD if n in ('96-32526.dat','97-32526.dat','105-32526.dat','106-32526.dat')]
     emit_local[arm]=[(n,T,T.min(axis=(0,1)),T.max(axis=(0,1))) for n,T in vals]
    if k==0:rear_trial_closed=emit_local
    nh=0; n_check=0
    for a,b in itertools.product('RL','FB'):
     for av,bv in [(a,b),(b,a)]:
      hits=[]
      for nn,U,lo,hi in emit_local[av]:
       for mm,V,ll,hh in rear_trial_closed[bv]:
        if np.any(lo>hh) or np.any(ll>hi):continue
        n_check+=1
        if h:=G.strict(U,V):hits.append([nn,mm,h['world_mm']])
      nh+=len(hits)
      if hits:print('ADJ_HIT',k,av,bv,len(hits),json.dumps(hits[:4]),file=sys.stderr,flush=True)
    print('ADJ_SUM',k,n_check,nh,file=sys.stderr,flush=True)
    if False:
     for i,(nn,V) in enumerate(FBtrial):
      if not nn.startswith(('new_lane','lane_front','new_rotor')):continue
      for j,(mm,U) in enumerate(FBtrial+OLD):
       if i==j:continue
       if np.any(U.min(axis=(0,1))>V.max(axis=(0,1))) or np.any(V.min(axis=(0,1))>U.max(axis=(0,1))):continue
       if h:=G.strict(V,U):print('LANE_ANCHOR',k,nn,mm,np.around(h['world_mm'],4).tolist(),file=sys.stderr,flush=True)
    if False:
     for deg in [-90,-75,-60,-45,-30,-15,0,15,30,45,60,75,90]:
      Bq=C.m.rot_x(deg)
      for nn,Tm in FBtrial:
       if not nn.startswith(('new_rotor','new_outer')):continue
       Tr=Tm@Bq.T
       for mm,Om in OLD:
        if mm.startswith(('114-','115-','116-','117-','118-','119-')) or mm in ('96-32526.dat','97-32526.dat','105-32526.dat','106-32526.dat'):continue
        if np.any(Tr.min(axis=(0,1))>Om.max(axis=(0,1))) or np.any(Om.min(axis=(0,1))>Tr.max(axis=(0,1))):continue
        if h:=G.strict(Tr,Om):print('ROT_STATIC_HARD',k,deg,nn,mm,h['world_mm'],file=sys.stderr,flush=True)
    if False:
     for axn,axis_mesh in FBtrial:
      if axn=='new_outer_post_pin' and k==0:print('THREE_LAYER_SPAN',axis_mesh.min(axis=(0,1)).round(4).tolist(),axis_mesh.max(axis=(0,1)).round(4).tolist(),file=sys.stderr,flush=True)
     Psel=[(n,T) for n,T in FBtrial if n.startswith(('new_rotor','new_outer'))]
     pairs=0
     for ni,(nn,Tn) in enumerate(Psel):
      if not ('pin' in nn):continue
      lo=Tn.min(axis=(0,1));hi=Tn.max(axis=(0,1));a=int(np.argmax(hi-lo));co=(lo+hi)/2
      for mm,Tm in Psel[:ni]:
       if not('pin' in mm):continue
       L=Tm.min(axis=(0,1));H=Tm.max(axis=(0,1));b=int(np.argmax(H-L));C2=(L+H)/2
       if a==b and all(abs(co[j]-C2[j])<1e-6 for j in range(3) if j!=a) and min(hi[a],H[a])-max(lo[a],L[a])>1e-6:
        pairs+=1;print('NEW_PIN_OVERLAP',k,nn,mm,co.tolist(),C2.tolist(),file=sys.stderr,flush=True)
     print('NEW_AXIS_OVERLAP_COUNT',k,pairs,file=sys.stderr,flush=True)
    continue
    emit_local={}
    for arm in 'RLFB':
     roll=90 if arm in 'RL' else 0
     TT=D@C.m.ARM_ROT[arm]@C.m.rot_x(roll-90)@P0.T
     vals=[]
     if arm in 'RL':
      for raw in chosen['parts']:
       x,y,z=raw['position_mm'];n=raw['part']
       if x>=90 or raw.get('group')=='STATIC_UNMOUNTED':continue
       qq=np.array([x,y,z]);rr=np.asarray(raw['rotation'])
       if n=='3707.dat' and x==48 and abs(y)==32:
        C.files['87083.dat']=read_part('parts/87083.dat'); n='87083.dat';qq[0]=35.2;qq[1]-=8*np.sign(y);rr=np.diag([-1,1,-1])
       elif abs(y)==32 and n=='32123a.dat' and x in [18,30,34,54,58,62]:continue
       vals.append((n,(C.mesh(n)*.4@rr.T+qq)@TT.T))
     else:
      vals=[(n,T@TT.T) for n,T in FBtrial]+[(n,T@TT.T) for n,T in OLD if n in ('96-32526.dat','97-32526.dat','105-32526.dat','106-32526.dat')]
     emit_local[arm]=[(n,T,T.min(axis=(0,1)),T.max(axis=(0,1))) for n,T in vals]
    if k==0:rear_trial_closed=emit_local
    for nn,U in FBtrial[:28]:
     if k not in [0,6,12]:continue
     Hh=[]
     for mm,V in out_back+OLD:
      if id(U)==id(V):continue
      if np.any(U.min(axis=(0,1))>V.max(axis=(0,1))) or np.any(V.min(axis=(0,1))>U.max(axis=(0,1))):continue
      if h:=G.strict(U,V): Hh.append(mm)
     if Hh:print('local retained cross',k,nn,Hh,file=sys.stderr,flush=True)
    for a,b in itertools.product('RL','FB'):
     for av,bv in [(a,b),(b,a)]:
      hits=[]
      for nn,U,lo,hi in emit_local[av]:
       for mm,V,ll,hh in rear_trial_closed[bv]:
        if np.any(lo>hh) or np.any(ll>hi):continue
        if h:=G.strict(U,V):hits.append([nn,mm,h['world_mm']])
      print('rear X56 rebuilt near-carrier trial',k,av,bv,len(hits),json.dumps(hits),file=sys.stderr,flush=True)
    continue

    allv=final_mesh+G_mesh
    rails=[]
    for n,T in allv:
     if n not in ('new4519output','new4519input','inner_stage_only_3705','actual_shoe_X32062','short32062-shoe','separate4519','rear_X3706','ZrailA','ZrailB','key-long','short-to-X96','join_Z2780','second-axialpin-Y','transfer-pin','fixedJoin40','fixedJoin48','fastenerZ2780-offset','real_anchorY2780','branch-pin2780','stagger-Pin2780'):continue
     lo=T.min(axis=(0,1));hi=T.max(axis=(0,1));a=int(np.argmax(hi-lo)); center=(hi+lo)*0.5
     rails.append([n,a,center,lo[a],hi[a]])
    xb=[]
    for j,(n,a,c,l,h) in enumerate(rails):
     for m,b,o,v,w in rails[:j]:
      if a!=b or any(abs(c[s]-o[s])>1e-6 for s in range(3) if s!=a):continue
      if min(h,w)-max(l,v)>1e-6:xb.append([n,m,c.tolist(),o.tolist(),float(min(h,w)-max(l,v))])
    chosen['guide_flex_hold']=dict(status='HOLD',part_count=len(allv),material_rigid_axis_overlap_count=len(xb),axis_overlap=xb)
    pairs=[]
    bounds=[(l,T,T.min(axis=(0,1)),T.max(axis=(0,1))) for l,T in allv]
    posts=[(l,T,T.min(axis=(0,1)),T.max(axis=(0,1))) for l,T in OLD]
    for jj,(n,V,lo,hi) in enumerate([] if args.emit_overlay_poses else bounds):
     for m,other_mesh,L,H in bounds[:jj]+posts:
      if np.any(lo>H) or np.any(L>hi):continue
      if a:=G.strict(V,other_mesh):pairs.append([n,m,a['world_mm']])
    chosen['guide_flex_hold']['parts']=[dict(geom_placements[id(mesh)],role=name) for name,mesh in allv]
    chosen['guide_flex_hold']['strict_witnesses']=pairs
    chosen['guide_flex_hold']['required']=['independent bidirectional captures','full moving vs fixed guides','actual elastic load measurement','whole robot roll and loaded handoff','real solve']
    print(json.dumps(chosen,ensure_ascii=False,separators=(',',':') if args.emit_overlay_poses else None))
    continue
  pairs=[]
  for i,(n,V) in enumerate([] if args.emit_overlay_poses else out):
   for m,T in out[:i]:
    if h:=G.strict(V,T):pairs.append([n,m,h['world_mm']])
  chosen['fb_open_13_hold']=dict(parts=placements[n0:].copy(),stroke_mm=dz,input_x_mm=xb,local_strict_pairs=pairs,
          warning='Experimental geometry only; verify guided static mount, independent axle capture, complete machine and hardware.')
 if args.emit_overlay_poses:
  print(json.dumps(chosen,ensure_ascii=False,separators=(',',':')))
  continue
 if not args.scan: continue
 for i,(n,V) in enumerate(ll):
  hit=[]
  for m,T in news+out+ll[:i]+head+[('newguide',guide)]:
   if h:=G.strict(V,T): hit.append((m,h['world_mm']))
  for a in C.m.ARMS:
   P=D@C.m.ARM_ROT[a]; call=C.module(min(C.m.OPEN_S,(71.750716-x)/.4) if a=='R' else 0,90 if a in 'RL' else 0)
   for j,p in enumerate(call):
    if a=='R' and (j in skip or j in (115,154,155,156,157,162)):continue
    if h:=G.strict(V,C.world(p)@P.T):hit.append((a,j,p.name,h['world_mm']))
  print_lines.append(dict(pose=k,link=i,hits=hit))
if args.scan:chosen['link_scan']=print_lines
if not args.emit_overlay_poses and not args.guide_flex_hold: print(json.dumps(chosen,ensure_ascii=False,indent=2))