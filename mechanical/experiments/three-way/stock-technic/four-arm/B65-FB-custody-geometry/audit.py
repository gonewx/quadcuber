"""Same-version F/B closing and stationary-hold slab for fixed B65. No controller."""

from functools import cache,lru_cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import sys,importlib.util,math,json,numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
base=root/'mechanical/experiments/three-way'
lock=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base/'stock-technic/four-arm/fixed-B-cheek-stop/report.json'
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
 h,rel=row.split('  ',1)
 path=lock if rel.endswith('fixed-B-cheek-stop/report.json') else root/rel
 assert sha256(path.read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
assert sha256(lock.read_bytes()).hexdigest()=='5f9dc95ed1b82ef959b08cfc8ecbe8a2a8323fad46ccdd5f3d0c51b666861c40'
sp=importlib.util.spec_from_file_location('build_frozen',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sp);sp.loader.exec_module(B); C,M=B.C,B.M
k={};exec((base/'stock-technic/turntable/correction/native_check.py').read_text(),k); native=k['crossing']
def box(x):return x.min((0,1)),x.max((0,1))
def nmle(j,part):return dict(id=j,native=part.name,note=part.note)
D0=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(D0)==311
W=np.diag([-1.,1.,-1.])
inward=dict(seat_column_16_16=(0.,np.eye(3)),seat_support15100_16_16=(8.,W),seat_column_pin_16_16_56=(4.,np.eye(3)),seat_column_pin_16_16_64=(4.,np.eye(3)))
for j,p in enumerate(D0):
 if p.note in inward:
  Z,R=inward[p.note];c=p.pos*.4;c[2]=Z;D0[j]=B.native(p.name,c,R@p.rot,p.note)
for i,n,id0,old in [
 (284,'18654.dat','x_locator_middle_spacer',[40,24,16]),
 (285,'2780.dat','x_locator_left_lower_longpin',[44,32,8]),
 (288,'6558.dat','x_locator_bar_to_thinLs_pin',[40,24,16]),
 (291,'32140.dat','x_locator_native32140',[48,32,-8])]:
 p=D0[i];assert (p.name,p.note)==(n,id0) and np.allclose(p.pos*.4,old)
 D0[i]=B.native(n,[old[0],old[1],-old[2]],W@p.rot if i==291 else p.rot,id0)
assets=base/'stock-technic/turntable/correction/ldraw'
ext={'50951.dat':'8f97782a8af019882df7c439b4d6bcd703b9f1157a37e65929efc89811adf05d',
 '4-4ring7.dat':'5599c51cfd4e26ca17174bec38de75403cee7d66387d6585aa05f6aebffca40f',
 't01o0556.dat':'c783993d34a4658f4a4fdee94cff3e04e92c36403209841953017f61395420e2'}
built={'4-4con6.dat','4-4edge.dat','4-4cyli.dat','4-4ring8.dat'}
used=set()
@cache
def tire(n):
 name=Path(n).name.lower()
 if name in ext:
  f=assets/name
  assert sha256(f.read_bytes()).hexdigest()==ext[name]
  lines=f.read_text(encoding='utf-8-sig').splitlines()
 else:
  name=C.resolve(n);assert name in built,name;lines=C.files[name]
 used.add(name);out=[]
 for l in lines:
  t=l.split()
  if not t:continue
  if t[0]=='1':
   v=np.array(t[2:14],float);out.extend(tire(t[14])@v[3:].reshape(3,3).T+v[:3])
  if t[0]=='3':out.append(np.array(t[2:11],float).reshape(3,3))
  if t[0]=='4':
   v=np.array(t[2:14],float).reshape(4,3);out.extend([v[[0,1,2]],v[[0,2,3]]])
 return np.array(out).reshape(-1,3,3)
T=tire('50951.dat');assert used==set(ext)|built
def world(p):
 return (T@p.rot.T+p.pos)*.4 if p.name=='50945_nominal.dat' else C.world(p)
def name(p):return '50951.dat' if p.name=='50945_nominal.dat' else p.name
@cache
def module(a,q,deg):
 return tuple(p.moved(M.ARM_ROT[a]) for p in C.module(q,deg))
@lru_cache(maxsize=12)
def arm(a,q,deg):
 return tuple((f'{a}:{i}',name(p),p.note,world(p)) for i,p in enumerate(module(a,q,deg)))
S0=[(f'BASE:{i}',p.name,p.note,C.world(p))for i,p in enumerate(D0)]
for p in json.loads(lock.read_text())['new']:
 S0.append(('B-LOCK:'+p['id'],p['part'],p['id'],C.mesh(p['part'])@np.asarray(p['rotation']).T*.4+p['xyz']))
S0+=arm('L',M.OPEN_S,65)+arm('R',M.OPEN_S,65)
O=M.OPEN_S
changes=set()
for j,(p,w) in enumerate(zip(module('F',0,0),module('F',O,0))):
 if not(np.allclose(p.pos,w.pos)and np.allclose(p.rot,w.rot)):changes.add(j)
trans=set(range(86,92))|set(range(154,158))|{162}
srot={92,93,94}
jaw={120,128}|set(range(136,154))|{159,161}
links={95,158,160}
assert changes==trans|srot|jaw|links
assert len(changes)==39
stable=[]
for a in 'FB':stable+=[t for i,t in enumerate(arm(a,O,0))if i not in changes]
S=S0+stable
def packed(rows):
 v=[box(r[3]) for r in rows];return np.asarray([x[0]for x in v]),np.asarray([x[1]for x in v])
def dist(l,h,b,t):
 return np.linalg.norm(np.maximum(0.,np.maximum(l-t,b-h)),axis=-1)

ranges=[('simultaneous','FB',O,O),('F-first F','F',O,O),('F-first B','B',0.,O),('B-first B','B',O,O),('B-first F','F',0.,O)]
assert abs(M.jaw_beta(0)-M.CLAMP_BETA)<1e-10 and abs(M.jaw_beta(O)-M.OPEN_BETA)<1e-10
tb=M.servo_theta_for(O)[0];ta=M.servo_theta_for(0)[0]
assert 0<tb<ta<math.pi
# x'(theta)<0 for whole servo branch: correction <=30*20/sqrt(120^2-30^2)
assert M.CRANK_R*min(math.sin(ta),math.sin(tb))>30*M.CRANK_R/math.sqrt(M.LINK2_L**2-30**2)
def chord(r,x):return 2*r*math.sin(x/2.)
@cache
def swing(lo,hi):
 m=(lo+hi)*.5
 beta=M.jaw_beta(m);angle=max(beta-M.jaw_beta(lo),M.jaw_beta(hi)-beta)
 theta=M.servo_theta_for(m)[0]
 ang=max(abs(M.servo_theta_for(x)[0]-theta) for x in (lo,hi))
 return angle,ang

def delta(a,i,row,lo,hi):
 m=(lo+hi)*.5;p=module(a,m,0)[i];t=row[3]
 q=(hi-lo)*.2
 angle,ang=swing(lo,hi)
 if i in trans: return np.array([0.,0.,q])
 if i in jaw:
  k=120 if (i==120 or 136<=i<=144 or i==159)else 128
  root=module(a,m,0)[k].pos*.4
  d=chord(float(np.linalg.norm((t-root)[...,1:],axis=-1).max()),angle)
  return np.array([0.,d,d])
 if i in srot:
  r=8. if i!=92 else float(np.linalg.norm((t-p.pos*.4)[...,1:],axis=-1).max())
  d=chord(r,ang)
  return np.array([0.,d,d])
 assert i in links
 dc=q
 dp=chord(8. if i==95 else 16.,ang if i==95 else angle)
 L=48. if i==95 else 32.
 rad=float(np.linalg.norm((t-p.pos*.4)[...,1:],axis=-1).max())
 d=(dp+dc)*(.5+rad/L)
 return np.array([0.,d,d])
@cache
def rows(a,lo,hi):
 m=(lo+hi)*.5;out=[]
 for i in sorted(changes):
  r=arm(a,m,0)[i];l,h=box(r[3]);dd=delta(a,i,r,lo,hi)
  # direct endpoints and a quarter point validate class/world registration
  for at in (lo,lo+(hi-lo)/4.,hi):
   tr=arm(a,at,0)[i][3]
   assert np.all((np.abs(tr-r[3]) <= dd[None,None,:]+1e-8)),(a,i,lo,hi,dd)
  out.append((r[:3],l-dd,h+dd))
 return tuple(out)

cubeL=np.array([-28.]*3);cubeH=-cubeL
layers={'F': (np.array([-28.,-28.,-28.]),np.array([28.,28.,28./3.])),
        'B': (np.array([-28.,-28.,-28./3.]),np.array([28.,28.,28.]))}
def idm(r):return dict(id=r[0],part=r[1],role=r[2])
def boxat(r,division):return (r[1],r[2])if division else box(r[3])
def classify(r):
 i=int(r[0].split(':')[1])
 if i<=95:return 'servo_tail_linkage'
 if 154<=i<=162:return 'front_axial_linkage'
 if i==120 or i==128 or r[1]=='32449.dat':return 'jaw_main_and_fork'
 if r[1]=='50951.dat':return 'OEM_tire'
 if r[1]=='42610.dat':return 'hard_hub'
 return 'jaw_pin_keeper_and_wheel_axle'

def closure(n=128):
 lens={}
 PU={a:([r for r in S if not r[0].startswith(a+':')],packed([r for r in S if not r[0].startswith(a+':')]))for a in 'FB'}
 for title,sides,fixed,_ in ranges:
  best={};cat={};unresolved=set()
  X={}
  for lo,hi in zip(np.linspace(0,O,n+1)[:-1],np.linspace(0,O,n+1)[1:]):
   RR={a:rows(a,float(lo),float(hi))if a in sides else rows(a,fixed,fixed)for a in 'FB'}
   for a in sides:
    other='B' if a=='F'else'F'
    ss0,(Q,P)=PU[a];ss=ss0.copy()
    QQ=np.array([r[1]for r in RR[other]]);PP=np.array([r[2]for r in RR[other]])
    Q=np.concatenate([Q,QQ]);P=np.concatenate([P,PP]);ss+= [r[0]for r in RR[other]]
    mask={z:np.array([i for i,r in enumerate(ss)if r[0].split(':')[0] in g])for z,g in
      [('tray_and_high_keys',{'BASE'}),('B_cage',{'B-LOCK'}),('other_arm',set('FBLR'))]}
    for r,l,h in RR[a]:
     label=classify(r)
     d=dist(l,h,Q,P)
     for z,indices in mask.items():
      ii=indices[np.argmin(d[indices])]
      y=(float(d[ii]),[lo*.4,hi*.4],idm(r),idm(ss[ii]))
      key=(a,label,z)
      if key not in cat or y[0]<cat[key][0]:cat[key]=y
     ell,eh=layers[a]
     aLayer=float(dist(l,h,ell,eh))
     key=(a,label,'ideal_cube_other_layers')
     y=(aLayer,[lo*.4,hi*.4],idm(r),a+' forbidden cube interval')
     if key not in cat or y[0]<cat[key][0]:cat[key]=y
     if r[1]!='50951.dat':
      aAll=float(dist(l,h,cubeL,cubeH))
      key=(a,label,'ideal_cube_any_hard')
      y=(aAll,[lo*.4,hi*.4],idm(r),'56 mm ideal cube')
      if key not in cat or y[0]<cat[key][0]:cat[key]=y
     for j in np.flatnonzero(d<=1e-10):unresolved.add((r[0],ss[j][0]))
  assert not unresolved and all(c[0]>0. for c in cat.values()),(title,unresolved)
  lens[title]=dict(moving_arms=sides,minimum_over_all_nongear_categories_mm=min(c[0] for c in cat.values()),
    minimum_hard_to_ideal_cube_mm=min(v[0]for k,v in cat.items()if k[2]=='ideal_cube_any_hard'),
    minimum_part_to_other_ideal_layers_mm=min(v[0]for k,v in cat.items()if k[2]=='ideal_cube_other_layers'))
  if title=='simultaneous':lens[title]['minimum_per_arm_native_category']={':'.join(kk):cat[kk] for kk in sorted(cat)}
 return lens

def approach():
 res={}
 for a in 'FB':
  for i in (144,153):
   sense=1 if i==144 else -1
   def p(q):
    t=arm(a,q,0)[i][3].reshape(-1,3)
    mm=t[np.argmin(sense*t[:,1])]
    assert abs(mm[0])<28 and 28./3.<(1 if a=='F'else-1)*mm[2]<28.
    return float(sense*mm[1]-28),mm
   assert p(O)[0]>0 and p(0)[0]<0
   # Every point has positive arm-local forward x through the full motion;
   # the nearest top/bottom signed plane height is therefore monotone in beta.
   pp=module(a,0.,0)[120 if i==144 else 128]
   g=arm(a,0.,0)[i][3]
   sign=-1 if a=='F'else 1
   u=sign*(g[...,2]-pp.pos[2]*.4);v=sense*(g[...,1]-pp.pos[1]*.4)
   change=M.OPEN_BETA-M.CLAMP_BETA
   direct_lower=float(u.min()*math.cos(change)-float(np.max(np.abs(v)))*math.sin(change))
   assert direct_lower>0
   l,h=0.,O
   for _ in range(36):
    m=(l+h)*.5
    if p(m)[0]<0:l=m
    else:h=m
   res[f'{a}:{i}']=dict(root_bracket_remaining_open_stroke_mm=[l*.4,h*.4],
       nominal_uncompressed_closed_plane_mm=p(0.)[0],closed_native_point_xyz_mm=p(0.)[1].tolist(),
       first_plane_point_xyz_mm=p((l+h)*.5)[1].tolist(),
       monotone_arm_local_forward_bound_mm=direct_lower)
 return res
def edg(T):
    return np.concatenate([T[:,0],T[:,1],T[:,2]]),np.concatenate([T[:,1],T[:,2],T[:,0]])
def broadfaces(A,H,d):
    la,ha=box(A);lh,hh=box(H)
    low=np.minimum(la,la+d);high=np.maximum(ha,ha+d)
    mo=((A.max(1)>=np.minimum(lh,lh-d)-1e-8)&(A.min(1)<=np.maximum(hh,hh-d)+1e-8)).all(1)
    st=((H.max(1)>=low-1e-8)&(H.min(1)<=high+1e-8)).all(1)
    return A[mo],H[st]
def movingedge(T,faces,d,tol=.0002,reverse=False):
    p,q=edg(T);l,r=faces.min(1),faces.max(1)
    loedge=np.minimum(np.minimum(p,q),np.minimum(p+d,q+d))
    hiedge=np.maximum(np.maximum(p,q),np.maximum(p+d,q+d))
    candidates=[]
    for i in range(0,len(p),64):
        sel,j=np.where(((loedge[i:i+64,None]<=r[None]+1e-8)&(hiedge[i:i+64,None]>=l[None]-1e-8)).all(2))
        if not len(sel):continue
        I=i+sel
        P=p[I];V=q[I]-P; U=faces[j];a=U[:,1]-U[:,0];b=U[:,2]-U[:,0]
        h=np.cross(V,b);det=(a*h).sum(1);OK=np.abs(det)>1e-9
        inv=np.divide(1.,det,out=np.zeros_like(det),where=OK)
        w=P-U[:,0]
        c=np.cross(w,a);f=np.cross(d,a)
        u0=(w*h).sum(1)*inv;u1=(d*h).sum(1)*inv
        v0=(c*V).sum(1)*inv;v1=(f*V).sum(1)*inv
        k0=(c*b).sum(1)*inv;k1=(f*b).sum(1)*inv
        l0=np.stack([u0,v0,1-u0-v0,k0,1-k0],axis=1)
        v=np.stack([u1,v1,-u1-v1,k1,-k1],axis=1)
        P0=np.abs(v)<=1e-12
        good=OK & ((~P0)|(l0>tol)).all(1)
        t=np.divide(tol-l0,v,out=np.zeros_like(l0),where=~P0)
        tl=np.maximum(0,np.where(v>1e-12,t,-np.inf).max(1))
        tr=np.minimum(1,np.where(v<-1e-12,t,np.inf).min(1))
        idx=np.flatnonzero(good&(tl<tr-1e-10))
        if not len(idx):continue
        j0=int(idx[np.argmin(tl[idx])])
        t0=float(tl[j0]);r0=float(tr[j0]);m=t0+min(.0001,(r0-t0)*.5)
        w0=P[j0]+(np.zeros(3)if reverse else d*m)+V[j0]*(k0[j0]+k1[j0]*m)
        candidates.append(dict(strictIntervalStarts=t0,strictIntervalEnds=r0,
             exampleParameter=m,exampleXYZ_mm=w0.round(6).tolist(),direction='stationary-edge' if reverse else 'moving-edge'))
    return min(candidates,key=lambda q:q['strictIntervalStarts'])if candidates else None
def swept_strict(A,H,d):
    A,H=broadfaces(A,H,d)
    if not len(A)or not len(H):return None
    m=movingedge(A,H,d)
    n=movingedge(H,A,-d,reverse=True)
    if m and n:return min([m,n],key=lambda q:q['strictIntervalStarts'])
    return m or n


mock=np.asarray(list(product((-28.,28.),repeat=3)))
CUBE=np.asarray([mock[list(js)] for js in (
 (0,1,3),(0,3,2),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,3,7),(2,7,6),
 (0,2,6),(0,6,4),(1,3,7),(1,7,5))])
H=[(f'BASE:{i}',p.name,p.note,C.world(p))for i,p in enumerate(D0)if B.ROLE.get(p.note)=='moving']
K=[(f'BASE:{i}',p.name,p.note,C.world(p))for i,p in enumerate(D0)if 'working_key' in p.note]
assert len(K)==2
ARM=arm('F',0.,0)+arm('B',0.,0)+arm('R',O,65)+arm('L',O,65)
CAGE=[r for r in S0 if r[0].startswith('B-LOCK:')]
def drop():
 d=np.array([0.,40.8,0.])
 objs=list(ARM)+CAGE+[('CUBE:', '56 mm ideal box', 'stationary only as hypothesis', CUBE)]+K
 P,Q=packed(objs); minmax={};near={}; broad={}; by_contact=[]
 for r in H:
  l,h=box(r[3]);g=dist(l,h+d,P,Q)
  for j in range(len(objs)):
   n=objs[j];grp=n[0].split(':')[0]
   if g[j]==0:
    broad.setdefault(grp,[]).append((r[:3],n[:3]))
    x=swept_strict(r[3],n[3],d)
    if x:near.setdefault(grp,[]).append((r[:3],n[:3],x))
   old=minmax.get(grp)
   if old is None or g[j]<old[0]:minmax[grp]=(float(g[j]),r[:3],n[:3])
 return dict(included_original_100_tray_moving_items=len(H),minimum_AABB_over_each_family_mm=minmax,non_separated_broad_candidates=broad,strict_intersections=near)


def lever_in_air():
 ss=list(ARM)+CAGE+[('CUBE:', '56 mm ideal box', 'stationary only as hypothesis', CUBE)]
 LL,UU=packed(ss)
 def nx(d):return 64-math.sqrt(64.**2-(71.2+d-80)**2)
 zs=np.linspace(0.,40.8,103);lim={}
 for l,h in zip(zs[:-1],zs[1:]):
  m=(l+h)*.5
  begin,middle,end=B.lever(l),B.lever(m),B.lever(h)
  for i,p in enumerate(middle):
   t=C.world(p);lo,hi=box(t)
   if i<3:
    angle=max(abs(B.lever_angle(a)-B.lever_angle(m))for a in (l,h))
    rr=np.linalg.norm((t-B.PIVOT)[...,:2],axis=-1).max()
    d=chord(rr,math.radians(angle));ll=lo-[d,d,0];hh=hi+[d,d,0]
   else:
    k={3:8.,4:16.}.get(i,64.)
    x=[nx(l),nx(h)]+([0.]if l<=8.8<=h else [])
    dc=np.asarray([min(x)-nx(m),(l-m),0.])*k/64.
    du=np.asarray([max(x)-nx(m),(h-m),0.])*k/64.
    ll=lo+dc;hh=hi+du
   for pi in (begin[i],end[i]):
    wt=C.world(pi);assert np.all(wt>=ll-2e-8) and np.all(wt<=hh+2e-8),i
   d=dist(ll,hh,LL,UU)
   for j in range(len(ss)):
    g=ss[j][0].split(':')[0]
    if g not in lim or d[j]<lim[g][0]:lim[g]=(float(d[j]),[float(l),float(h)],p.name,p.note,idm(ss[j]))
 return lim

def split4(T):
 a,b,c=T[:,0],T[:,1],T[:,2];d=(a+b)/2;e=(b+c)/2;f=(c+a)/2
 return np.concatenate((np.stack((a,d,f),1),np.stack((d,b,e),1),np.stack((f,e,c),1),np.stack((d,e,f),1)),axis=0)

def lower_linear(T,Q,d,cap=100):
 # Supports separate translations by comparing conservative swept triangular
 # prisms in Y with stationary triangles' actual coordinate boxes.
 lo=Q.min(1);hi=Q.max(1); low=T.min(1);high=T.max(1)
 low=low+np.minimum(0.,d);high=high+np.maximum(0.,d)
 I=((low <= hi.max(0)+cap)&(high >= lo.min(0)-cap)).all(1)
 J=((lo <= high.max(0)+cap)&(hi >= low.min(0)-cap)).all(1)
 lo,hi,low,high=lo[J],hi[J],low[I],high[I]
 v=cap
 for i in range(0,len(low),64):
  z=dist(low[i:i+64,None],high[i:i+64,None],lo[None],hi[None])
  if z.size:v=min(v,float(z.min()))
  if v<=0.:break
 return float(v)

def narrow_after_assembly():
 out={}
 for i,j in [(268,('L',136)),(284,('R',120)),(288,('R',120)),(291,('R',120))]:
  a=S0[i];b=arm(j[0],O,65)[j[1]]
  A,Q=a[3],b[3]; vals=[]
  for dep in range(3):
   vals.append(lower_linear(A,Q,np.array([0.,40.8,0.]),cap=2.))
   if dep<2:A=split4(A);Q=split4(Q)
  out[a[0]+'-'+b[0]]=dict(moving=idm(a),stationary=idm(b),clearance_lower_by_subdivision_mm=vals)
 return out

def independent_timing(n):
 eq=np.linspace(0.,O,n+1);hull={}
 for a in 'FB':
  P=[r for u,v in zip(eq[:-1],eq[1:]) for r in rows(a,float(u),float(v))]
  hull[a]=(min(float(x[1][2])for x in P),max(float(x[2][2])for x in P))
 gap=hull['F'][0]-hull['B'][1]
 assert gap>0.
 return dict(min_Z_motion_union_of_active_F_mm=hull['F'][0],max_Z_motion_union_of_active_B_mm=hull['B'][1],non_timed_separation_mm=gap)

def sensitivity():
 from scipy.spatial import cKDTree
 A=arm('F',0.,0)[141];J=S0[268]
 U=np.unique(J[3].reshape(-1,3),axis=0);P=np.unique(A[3].reshape(-1,3),axis=0)
 d,j=cKDTree(U).query(P);i=int(np.argmin(d))
 v=U[j[i]]-P[i];unit=v/np.linalg.norm(v);d0=float(d[i])
 assert abs(d0-.827687590985)<1e-8
 probe={}
 for k in (.7,.8):
  tx=k*unit;w=native(A[3]+tx,J[3])
  probe[str(k)]=dict(relative_shift_XYZ_mm=tx.tolist(),strict_triangle_witness_XYZ_mm=w)
 assert probe['0.7']['strict_triangle_witness_XYZ_mm'] is None
 assert probe['0.8']['strict_triangle_witness_XYZ_mm'] is not None
 return dict(closed_pair=[idm(A),idm(J)],exact_vertex_pair_upper_distance_mm=d0,original_native_vertices_XYZ_mm=[P[i].tolist(),U[j[i]].tolist()],
  purely_hypothetical_signed_relative_shift_not_LEGO_tolerance=probe,
  closed_pose_no_global_variable_motion_implied=True)

def support():
 b=[r for r in H if 'seat_deck_' in r[2]]
 assert len(b)==3 and all(abs(box(r[3])[0][1]-28)<1e-10 for r in b)
 cube_open_gap={}
 for a in 'FB':
  for i in (144,153):
   r=arm(a,O,0)[i];l,h=box(r[3])
   gap=float(dist(l,h,cubeL,cubeH));assert gap>0.
   cube_open_gap[r[0]]=gap
 return dict(three_named_decks=[idm(r)for r in b],nominal_initial_top_of_each_deck_and_cube_bottom_Y_mm=28.0,
   steady_cube_and_low_deck_plane_separation_mm_expression='drop_mm, strictly positive for any drop_mm > 0',
   open_opposite_tire_to_ideal_cube_lower_bound_mm=cube_open_gap, contact_pressure_or_custody_proved=False)


def ideal_cube_no_hidden_surface():
 # Every tray vertex starts below the centre. The ideal box is convex:
 # clip whole triangles so inscribed faces aren't missed by a vertex-only test.
 e=1e-5;boundary=28.-e
 assert min(float(x[3][...,1].min())for x in H)>0.
 def clip(T,k,s):
  out=[]
  for a,b in zip(T,np.roll(T,-1,axis=0)):
   x=boundary-s*a[k];y=boundary-s*b[k]
   if x>=0:out.append(a)
   if (x<0<y)or(y<0<x):out.append((y*a-x*b)/(y-x))
  return np.asarray(out).reshape(-1,3)
 cases=0
 for r in H:
  T=r[3]
  flags=((T.min(1)<=boundary)&(T.max(1)>=-boundary)).all(1)
  for tri in T[flags]:
   cases+=1
   for dim in range(3):
    tri=clip(clip(tri,dim,1),dim,-1)
    if not len(tri):break
   assert not len(tri),r[:3]
 return dict(interior_trim_each_face_mm=e,candidate_triangles_clipped_at_start=cases,
    no_surface_inside_trimmed_ideal_cube_at_any_downstroke=True,
    proof='all vertices start positive Y; downward translation increases Y without X/Z movement')

def main():
 N=48;a=approach();b=closure(N);i=independent_timing(N)
 cc=drop();bb=narrow_after_assembly();dd=lever_in_air();ee=sensitivity();ff=support()
 v=b['simultaneous']['minimum_over_all_nongear_categories_mm']
 assert abs(v-.4039615687604723)<1e-9 and v<ee['exact_vertex_pair_upper_distance_mm']
 assert b['simultaneous']['minimum_hard_to_ideal_cube_mm']>1.
 assert b['simultaneous']['minimum_part_to_other_ideal_layers_mm']>0.
 assert not set(cc['strict_intersections'])-{'BASE'} and len(cc['strict_intersections']['BASE'])==2
 assert all(w[2]['strictIntervalStarts']==0 and w[2]['exampleParameter']*40.8<.005 for w in cc['strict_intersections']['BASE'])
 assert sum(len(cc['non_separated_broad_candidates'][g])for g in ('L','R'))==len(bb)==4
 assert all(item['clearance_lower_by_subdivision_mm'][-1]>0. for item in bb.values())
 assert min(z[0]for z in dd.values())>0.
 print(json.dumps(dict(
  status='HOLD_REAL_CUSTODY_AND_KEY_RELEASE_NOT_ESTABLISHED; BOTH CLOSURE ORDERS NOMINALLY SCREENED ONLY',
  high_variant_provenance='c38ebe5 mirror; earlier inward Z0 post retained; same frozen fixed B cheek cage',
  poses='F/B roll 0, R/L full-open roll +65, original registered ideal 56 mm cube, high tray, two original top keys during closing. Drop conditioned on both keys already removed and actual F/B custody, neither established.',
  closure_continuous_bins=N, moving_parts_per_closing_arm=len(changes), closure=b,
  active_opposing_heads_arbitrary_phase_nominal_separation=i, contact_4_vertices_undistorted_OEM_in_ideal_target_layers=a,
  nominal_drop_tray_motion=cc, ideal_cube_no_hidden_tray_surface=ideal_cube_no_hidden_surface(), nominal_drop_narrow_original_tray_vs_RL_cases=bb,
  nominal_drop_lever_body_vs_four_arms_fixed_B_cage_and_nominal_cube=dd,
  close_end_native_minimum_upper_and_signed_sensitivity=ee, support_loss_predicate=ff,
  excluded=['own-arm q dependent assembly fits and gear phase','withdrawal motion of each 32054 key and actual lock retention','whole old tray-guide tolerance and deformable load transfer','real LEGO/cube tolerances, sensors, force, compression, friction and both signs of reaction'],
  recommendation='If later corroborated physically, separately observe F then B while both high keys remain inserted. Synchrony does not improve these clearances. Do not release either key or lower the tray based on these nominal coordinates.',
  machine_commands=0, actual_state_changes=0, remote_changes=0),indent=2,allow_nan=False))

if __name__=='__main__':main()
