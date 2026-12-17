"""Mirror original X locator spacer stack without altering the supported floor."""
from functools import cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import math
import importlib.util
import sys,json,numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
lock_rel='mechanical/experiments/three-way/stock-technic/four-arm/fixed-B-cheek-stop/report.json'
lock_path=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root/lock_rel
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    path=lock_path if rel==lock_rel else root/rel
    assert sha256(path.read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=root/'mechanical/experiments/three-way'
sc=importlib.util.spec_from_file_location('frozen_B',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sc);sc.loader.exec_module(B)
C,M=B.C,B.M
nk=base/'stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(nk.read_text(),'native_check.py','exec'),kern)
box,strict=kern['bounds'],kern['crossing']
prev=json.loads(lock_path.read_text())['new']
cage=[(row['id'],row['part'],(C.mesh(row['part'])@np.asarray(row['rotation']).T)*.4+row['xyz']) for row in prev]
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311 and len(cage)==14

def arming(f):
 D={}; st=C.state_parts({a:(M.OPEN_S,{'F':f,'B':0,'L':65,'R':65}[a]) for a in M.ARMS},True)
 ct={}
 for j,p in enumerate(st):
  k=ct.get(p.arm,0); ct[p.arm]=k+1;D[p.arm,k]=p
 return D
static=arming(0); test=arming(17.31)
moving=[]; st=[]
for k,p in static.items():
 q=test[k]
 varies=not (np.allclose(p.pos,q.pos,rtol=0,atol=1e-8) and np.allclose(p.rot,q.rot,rtol=0,atol=1e-8))
 assert varies == (k[0]=='F' and bool(p.head)),(k,p.name,p.head)
 if varies:moving.append((k,p.name,p.note,C.world(p)))
 else:st.append((k,p.name,p.note,C.world(p)))
for j,p in enumerate(seat):
 k=(('KEY' if 'working_key' in p.note else 'BASE'),j);st.append((k,p.name,p.note,C.world(p)))
for n,p,g in cage:st.append((('LOCK',n),p,n,g))

Y=M.ARM_ROT['F']; axis=Y[:,0]
def roll(theta):return Y@M.rot_x(theta)@Y.T
xy=np.abs(axis)<.5

# Correct roll-axis registration is checked against the original module builder,
# including the part-specific pose matrices at an off-grid angle.
A=M.ARM_ROT['F']; PIVOT=(static['F',114].pos*.4)
for k,n,note,mesh in moving:
 p=static[k]; q=test[k];R=roll(17.31)
 assert np.allclose(C.world(q),mesh@R.T,rtol=0,atol=3e-10),k
 assert np.allclose(q.rot,R@p.rot,rtol=0,atol=3e-10)
assert tuple(axis.astype(int))==(0,0,-1)
assert len(moving)==73 and len(st)==920
assert sum(k[0]!='F'for k,*_ in st)==826
assert sum(k[0]=='KEY'for k,*_ in st)==2

assets=base/'stock-technic/turntable/correction/ldraw'
oem_external={
 '50951.dat':'8f97782a8af019882df7c439b4d6bcd703b9f1157a37e65929efc89811adf05d',
 '4-4ring7.dat':'5599c51cfd4e26ca17174bec38de75403cee7d66387d6585aa05f6aebffca40f',
 't01o0556.dat':'c783993d34a4658f4a4fdee94cff3e04e92c36403209841953017f61395420e2',
}
oem_builtin={'4-4con6.dat','4-4edge.dat','4-4cyli.dat','4-4ring8.dat'}
used=set()
@cache
def oem(n):
  name=Path(n).name.lower()
  if name in oem_external:
    f=assets/name
    assert sha256(f.read_bytes()).hexdigest()==oem_external[name],name
    lines=f.read_text(encoding='utf-8-sig').splitlines()
    used.add(name)
  else:
    k=C.resolve(n)
    assert k in oem_builtin,k
    lines=C.files[k]
    used.add(k)
  o=[]
  for row in lines:
   s=row.split()
   if not s:continue
   if s[0]=='1':
     v=np.asarray(s[2:14],float);o.extend(oem(s[14])@v[3:].reshape(3,3).T+v[:3])
   elif s[0]=='3':o.append(np.array(s[2:11],float).reshape(3,3))
   elif s[0]=='4':
     z=np.array(s[2:14],float).reshape(4,3);o.extend([z[[0,1,2]],z[[0,2,3]]])
  return np.asarray(o).reshape(-1,3,3)
OM=oem('50951.dat')
assert used==set(oem_external)|oem_builtin
def with_stock_tire(rows):
 out=[]
 for k,n,note,t in rows:
  if n=='50945_nominal.dat':
   p=static[k]; out.append((k,'50951.dat',note,(OM@p.rot.T+p.pos)*.4))
  else:out.append((k,n,note,t))
 return out
stock_move,stock_stationary=with_stock_tire(moving),with_stock_tire(st)
assert sum(row[1]=='50951.dat' for row in stock_move+stock_stationary)==8

def ident(k,n):
 return dict(group=k[0],original_index0_or_id=k[1],native=n)
def target(a,b):
 return a['moving']['group']=='F' and a['moving']['original_index0_or_id']==b[0] and a['fixed']['group']=='BASE' and a['fixed']['original_index0_or_id']==b[1]
def boxes_at(a,b,H,S):
 theta=(a+b)*.5
 M0=roll(theta)
 data=[]
 staticL=np.array([box(t)[0]for _,_,_,t in S])
 staticH=np.array([box(t)[1]for _,_,_,t in S])
 grouping=sorted(set(k[0] for k,_,_,_ in S)-{'F'})
 groups={c:[]for c in grouping}; ext=[]; hard=[]; own=set()
 all_index=np.array([j for j,(k,_,_,_) in enumerate(S) if k[0]!='F'])
 hard_index=np.array([j for j,(k,n,_,_) in enumerate(S) if k[0]!='F'and n not in ('50945_nominal.dat','50951.dat')])
 bygroup={k:np.array([j for j,(k2,n,_,_) in enumerate(S)if k2[0]==k])for k in grouping}
 for k,n,nt,t in H:
   l,h=box(t@M0.T); radius=float(np.linalg.norm(t[...,xy],axis=-1).max())
   md=2*radius*math.sin(math.radians((b-a)/4.0))
   D=md*xy
   g=np.maximum(staticL-h-D,l-D-staticH)
   # Proved gap for entire underlying continuous interval, not sample clearance.
   d=np.linalg.norm(np.maximum(g,0),axis=1)
   def row(j):
    s,np_,_,_=S[j]
    return dict(lower_bound_mm=float(d[j]),moving=ident(k,n),fixed=ident(s,np_),
                xyz_axis_gap_mm=g[j].tolist(),interval_angle_deg=[a,b],angular_mid_to_end_bound_mm=md)
   ji=all_index[np.argmin(d[all_index])]; ext.append(row(ji))
   if n not in ('50945_nominal.dat','50951.dat'):
    jh=hard_index[np.argmin(d[hard_index])]; hard.append(row(jh))
   for G in grouping:
    I=bygroup[G];J=I[np.argmin(d[I])];groups[G].append(row(J))
   for j,z in enumerate(d):
    if z<=1e-9 and S[j][0][0]=='F':
     x,np_,_,_=S[j]
     own.add((k[1],n,x[1],np_))
 return dict(interval_angle_deg=[a,b],external=sm(ext),hard_hard_non_tire=sm(hard),
          external_by_group={k:sm(v) for k,v in groups.items()}),own

def sm(L):
 return min(L,key=lambda r:(r['lower_bound_mm'],r['moving']['original_index0_or_id'],r['fixed']['group'],str(r['fixed']['original_index0_or_id'])))
def batch(H,S):
 out=[];c=set()
 for a in range(0,65,5):
  row,o=boxes_at(a,a+5,H,S)
  out.append(row);c|=o
 return out,c
def record_intervals(rows,x):
 w=sm([r[x]for r in rows]); z=w['lower_bound_mm']
 assert z>0
 return dict(lowest=w,ties=[r['interval_angle_deg'] for r in rows if abs(r[x]['lower_bound_mm']-z)<1e-9])

W=np.diag([-1.,1.,-1.])
trans=[('seat_column_16_16',0.,np.eye(3)),
       ('seat_support15100_16_16',8.,W),
       ('seat_column_pin_16_16_56',4.,np.eye(3)),
       ('seat_column_pin_16_16_64',4.,np.eye(3))]
change={}
for nm,z,R in trans:
 k,n,nt,g=next(r for r in st if r[2]==nm)
 p=next(p for p in seat if p.note==nm)
 centre=p.pos*.4;centre[2]=z
 Q=R@p.rot
 change[k]=(k,n,nm,C.world(B.native(n,centre,Q,nm)))
modified_stationary=[change.get(x[0],x)for x in stock_stationary]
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
             exampleParameter=m,exampleXYZ_mm=w0.round(6).tolist(),direction='stationary-edge' if reverse else 'toe-edge'))
    return min(candidates,key=lambda q:q['strictIntervalStarts'])if candidates else None
def swept_strict(A,H,d):
    A,H=broadfaces(A,H,d)
    if not len(A)or not len(H):return None
    m=movingedge(A,H,d)
    n=movingedge(H,A,-d,reverse=True)
    if m and n:return min([m,n],key=lambda q:q['strictIntervalStarts'])
    return m or n

def arc_vertex_pair(f,g):
 F=np.unique(f.reshape(-1,3),axis=0);G=np.unique(g.reshape(-1,3),axis=0)
 best=(2.,None)
 for P0 in F:
  good=np.abs(G[:,2]-P0[2])<best[0]
  H=G[good]
  al=np.rad2deg(np.arctan2(P0[1],P0[0])-np.arctan2(H[:,1],H[:,0]))
  al=np.mod(al+180,360)-180
  al=np.maximum(0,np.minimum(65,al))
  T=np.deg2rad(al)
  P=np.array([P0[0]*np.cos(T)+P0[1]*np.sin(T),-P0[0]*np.sin(T)+P0[1]*np.cos(T),np.full(len(T),P0[2])]).T
  d=np.linalg.norm(P-H,axis=1)
  if len(d):
   i=np.argmin(d)
   if d[i]<best[0]:
    assert np.allclose(P[i],P0@roll(al[i]).T,atol=1e-9)
    best=(float(d[i]),(float(al[i]),P[i].tolist(),H[i].tolist()))
 return best
def scan(item, dd, ss, allow):
 a,i,k,n,g,p=item;d=np.asarray(dd,float);g=g-d
 l,h=box(g);l,h=np.minimum(l,l+d),np.maximum(h,h+d)
 sol=[]
 for a2,i2,k2,n2,t,p2 in ss:
  if (a,i)==(a2,i2):continue
  q,w=box(t)
  if np.any(l>w+1e-8)or np.any(h<q-1e-8):continue
  result=swept_strict(g,t,d)
  if result:sol.append((result['strictIntervalStarts'],(a2,i2,k2,n2),(a2,i2)in allow,result['exampleXYZ_mm']))
 return sorted(sol,key=lambda x:x[0])


NAMES=['x_locator_middle_spacer','x_locator_left_lower_longpin','x_locator_bar_to_thinLs_pin','x_locator_native32140']
WMIR=np.diag([-1.,1.,-1.])
new={}
for nm in NAMES:
 p=next(p for p in seat if p.note==nm); i=next(i for i,p in enumerate(seat)if p.note==nm)
 P=p.pos*.4;P[2]*=-1.
 R=WMIR@p.rot if nm=='x_locator_native32140' else p.rot
 Q=B.native(p.name,P,R,p.note)
 new[i]=('BASE',i,p.name,nm,C.world(Q),Q)
current=[]
for k,n,nt,t in modified_stationary:
 i=k[1]
 if k[0] not in ('BASE','KEY'):
  if k[0]=='B' and n=='50951.dat':pass
 if k[0] in ('BASE','KEY')and isinstance(i,int):p=seat[i]
 else:p=None
 current.append((k[0],k[1],n,nt,t,p))
for k,n,nt,t in stock_move:current.append((k[0],k[1],n,nt,t@roll(65.).T,None))
rest=[x for x in current if not(x[0]=='BASE' and x[1]in new)]

finalS=[(x[0],x[1],x[2],x[3]) for x in modified_stationary if x[0][0]!='F' and not(x[0][0]=='BASE'and x[0][1]in new)]
finalS+=[(('BASE',i),p[2],p[3],p[4]) for i,p in new.items()]
assert len(finalS)==826
out,ownmod=batch(stock_move,finalS)
def radialmin(T):
    p=T[...,:2];q=np.roll(p,-1,axis=1);v=q-p
    dot=(v*v).sum(-1);u=np.divide(-(p*v).sum(-1),dot,where=dot>1e-14,out=np.zeros_like(dot))
    u=np.maximum(0,np.minimum(1,u))
    g=(v[:,:,0]*(-p[:,:,1])-v[:,:,1]*(-p[:,:,0]))
    z=(v[:,0,0]*v[:,1,1]-v[:,0,1]*v[:,1,0])
    inside=((g>=-1e-12).all(1)|(g<=1e-12).all(1))&(np.abs(z)>1e-9)
    d=np.linalg.norm(p+u[...,None]*v,axis=-1).min(1)
    d[inside]=0
    return d
def radial_pair(F,G):
 F=np.asarray(F);G=np.asarray(G);
 FL=F[:,:,2].min(1);FH=F[:,:,2].max(1)
 GL=G[:,:,2].min(1);GH=G[:,:,2].max(1)
 fs=(FL<=GH.max()+3.)&(FH>=GL.min()-3.)
 gs=(GL<=FH.max()+3.)&(GH>=FL.min()-3.)
 F=F[fs];G=G[gs];FL=FL[fs];FH=FH[fs];GL=GL[gs];GH=GH[gs]
 if not len(F)or not len(G):return (3.,None)
 fr=radialmin(F);Fr=np.linalg.norm(F[...,:2],axis=-1).max(1)
 gr=radialmin(G);Gr=np.linalg.norm(G[...,:2],axis=-1).max(1)
 zr=np.maximum(0,np.maximum(GL[None]-FH[:,None], FL[:,None]-GH[None]))
 rr=np.maximum(0,np.maximum(gr[None]-Fr[:,None], fr[:,None]-Gr[None]))
 d=np.hypot(zr,rr);i,j=np.unravel_index(np.argmin(d),d.shape)
 return (min(3.,float(d[i,j])),[float(zr[i,j]),float(rr[i,j]),len(F),len(G)])
def split4(T):
 a,b,c=T[:,0],T[:,1],T[:,2]
 ab=(a+b)*.5;bc=(b+c)*.5;ca=(c+a)*.5
 return np.concatenate([np.stack([a,ab,ca],axis=1),np.stack([b,bc,ab],axis=1),np.stack([c,ca,bc],axis=1),np.stack([ab,bc,ca],axis=1)])
def closest_arcs(f,g,cap=5.):
 F=np.unique(f.reshape(-1,3),axis=0);G=np.unique(g.reshape(-1,3),axis=0)
 best=(cap,None)
 for P0 in F:
  good=np.abs(G[:,2]-P0[2])<best[0]
  H=G[good]
  if not len(H):continue
  al=np.rad2deg(np.arctan2(P0[1],P0[0])-np.arctan2(H[:,1],H[:,0]))
  al=np.mod(al+180,360)-180
  al=np.maximum(0,np.minimum(65,al)); T=np.deg2rad(al)
  P=np.array([P0[0]*np.cos(T)+P0[1]*np.sin(T),-P0[0]*np.sin(T)+P0[1]*np.cos(T),np.full(len(T),P0[2])]).T
  d=np.linalg.norm(P-H,axis=1)
  i=np.argmin(d)
  if d[i]<best[0]:
   assert np.allclose(P[i],P0@roll(al[i]).T,atol=1e-9)
   best=(float(d[i]),(float(al[i]),P[i].tolist(),H[i].tolist()))
 return best

def inside(a,b):
 p=b[:,0];v=b[:,1]-p;w=b[:,2]-p;d=a-p
 det=v[:,0]*w[:,1]-v[:,1]*w[:,0]
 ok=np.abs(det)>1e-11
 u=np.divide(d[:,0]*w[:,1]-d[:,1]*w[:,0],det,out=np.zeros_like(det),where=ok)
 vv=np.divide(v[:,0]*d[:,1]-v[:,1]*d[:,0],det,out=np.zeros_like(det),where=ok)
 return ok&(u>1e-7)&(vv>1e-7)&(u+vv<1-1e-7)
def facepair(A,B,x):
 l=A[(np.abs(A[:,:,0]-x)<1e-9).all(1)];r=B[(np.abs(B[:,:,0]-x)<1e-9).all(1)]
 count=0;w=None
 for t0,t1 in ((l,r),(r,l)):
  for p in t0.mean(1):
   hi=np.flatnonzero(inside(p[1:],t1[:,:,1:]))
   if len(hi):
    count+=1
    if w is None:w=p.round(8).tolist()
 return count,w,len(l),len(r)

registered=[]
for i,p in new.items():
 oldp=seat[i]
 registered.append(dict(old_index0=i,native=p[2],meaning=p[3],original_center_mm=(oldp.pos*.4).tolist(),
                        candidate_center_mm=(p[-1].pos*.4).tolist(),candidate_rotation=p[-1].rot.tolist()))
ground=rest[:]
bare_local=[]; external_retrofit=[]
moves=[(288,[-8,0,0],{('BASE',283)}),(284,[-16,0,0],{('BASE',288)}),
       (285,[-8,0,0],{('BASE',277)}),(291,[-8,0,0],{('BASE',288),('BASE',285)})]
for i,d,al in moves:
 p=new[i];short=scan(p,d,ground,al);long=scan(p,[-32,0,0],ground,al)
 assert len(short)>0 and all(r[2]for r in short)
 assert any(not r[2]for r in long)
 bare_local.append(dict(index=i,delta=d,strict_pin_mates_only=short))
 external_retrofit.append(dict(index=i,delta=[-32,0,0],first_nonmating=next(r for r in long if not r[2])))
 ground.append(p)

members={x[1]for x in current if x[0]=='BASE' and x[3].startswith('x_locator_')}
assert len(members)==15
wider=[x for x in current if not(x[0]=='BASE'and x[1] in members)]
whole={}
for variant in ('old','mirror'):
 h=[]
 for p in current:
  if p[0]!='BASE'or p[1]not in members:continue
  if variant=='mirror':p=new.get(p[1],p)
  h += [(p[1],p[3],*q)for q in scan(p,[0,-8,0],wider, {('BASE',259),('BASE',261)} if p[3].startswith('x_locator_deck_root_') else set())]
 assert len(h)==2 and all(r[-2]for r in h)
 whole[variant]=h
face_hold={}
go={p[1]:p for p in current if p[0]=='BASE'}
for variant,layout in [('old',go),('mirror',go|new)]:
 rec=[]
 for a,b,x in [(283,284,36.),(284,291,44.),(280 if variant=='old' else 277,291,44.)]:
  nn,w,triangA,triangB=facepair(layout[a][4],layout[b][4],x)
  assert nn>0
  rec.append(dict(first=a,second=b,fixed_X_plane_mm=x,strict_native_interior_witness_count=nn,first_overlap_point_mm=w,
       triangles_at_interface=[triangA,triangB],
       caveat='witness counts not areas, no force or insertion qualification'))
 face_hold[variant]=rec

J=[row for row in finalS if row[0]==('BASE',283)]
assert len(J)==1
F=next(t for k,n,nt,t in stock_move if k==('F',144));G=J[0][3]
lowB=[]; best_exception=[]
ci=next(i for i,(k,n,nt,t)in enumerate(finalS)if k==('BASE',283))
lo0=np.array([box(g)[0]for _,_,_,g in finalS]);hi0=np.array([box(g)[1]for _,_,_,g in finalS])
for a in range(0,65,5):
 for k,n,nt,g in stock_move:
  v=g@roll(a+2.5).T;l,h=box(v)
  D=(2*float(np.linalg.norm(g[...,xy],axis=-1).max())*math.sin(math.radians(1.25)))*xy
  d=np.linalg.norm(np.maximum(0,np.maximum(lo0-h-D,l-D-hi0)),axis=1)
  if k==('F',144):
   best_exception.append((float(d[ci]),a))
   d[ci]=np.inf
  i=int(np.argmin(d))
  lowB.append((float(d[i]),a,k[1],finalS[i][0][0],finalS[i][0][1]))
bound_other=min(lowB)
assert abs(bound_other[0]-2.02767167851)<1e-8
ff,gg=F,G
rz=[]
for i in range(3):
 q=radial_pair(ff,gg);rz.append(dict(depth=i,bound_mm=q[0],axial_radial_component_min_sample=q[1]))
 if i<2:ff,gg=split4(ff),split4(gg)
assert abs(rz[-1]['bound_mm']-1.8569925793268)<1e-9 and rz[-1]['bound_mm']<bound_other[0]
upper_F_distance,pair=closest_arcs(F,G)
assert abs(upper_F_distance-2.6123000581749585)<1e-8
assert abs(upper_F_distance-np.linalg.norm(np.asarray(pair[1])-pair[2]))<1e-9
assert abs(min(best_exception)[0]-.5547278421279)<1e-9


D=np.array([0.,40.8,0.])
depot=[]
for a,i,k,n,t,p in current:
 if a=='BASE' and not (B.ROLE.get(n)=='moving' or n.startswith('working_key')or n in {o.note for o in B.lever(0.)}):
  depot.append((a,i,k,n,t,p))
 if a=='LOCK':depot.append((a,i,k,n,t,p))
aa=C.state_parts(dict(F=(0.,0),B=(0.,0),R=(M.OPEN_S,65),L=(M.OPEN_S,65)),True)
counts={}
for p in aa:
 i=counts.get(p.arm,0);counts[p.arm]=i+1;depot.append((p.arm,i,p.name,p.note,C.world(p),p))
low_linear=[]
for i,p in new.items():
 a,j,k,n,t,q=p;h=scan((a,j,k,n,t+D,q),D,depot,set())
 assert not h
 low_linear.append(dict(part_index0=i,strict_original_static_hits=len(h)))

def bounds_solid(g):
 return g.min((0,1)),g.max((0,1))
bbs=[]
# By omitting world tray motion from all candidate triangles and subtracting d
# from lever reference, this checks the relative slope/bow through the full throw.
raw0=B.lever(0.)
def noseX(d):return 64-math.sqrt(64**2-(71.2+d-80)**2)
def gapDistance(A,B):
 return float(np.linalg.norm(np.maximum(0,np.maximum(A[0]-B[1],B[0]-A[1]))))
for lo,hi in zip(np.linspace(0,40.8,103)[:-1],np.linspace(0,40.8,103)[1:]):
 md=(lo+hi)*.5
 lever=B.lever(md)
 for j,p in enumerate(lever):
  t=C.world(p);q=t-[0.,md,0.]
  if j>=3:
   k={3:8.,4:16.}.get(j,64.)
   xs=[noseX(lo),noseX(hi)]
   if lo<=8.8<=hi:xs+=[noseX(8.8)]
   arr=(np.asarray(xs)-noseX(md))*k/64.
   dy=(k/64.-1.)*(hi-lo)/2.
   X0,X1=np.min(arr),np.max(arr)
   DD=[X0,-abs(dy),0];UU=[X1,abs(dy),0]
   assert np.allclose(C.world(B.lever(lo)[j])-t,[(xs[0]-noseX(md))*k/64.,(lo-md)*k/64.,0],atol=2e-8),j
   assert np.allclose(C.world(B.lever(hi)[j])-t,[(xs[1]-noseX(md))*k/64.,(hi-md)*k/64.,0],atol=2e-8),j
  else:
   dd=max(abs(B.lever_angle(lo)-B.lever_angle(md)),abs(B.lever_angle(hi)-B.lever_angle(md)))
   RR=float(np.linalg.norm((t-B.PIVOT)[...,:2],axis=-1).max())
   dh=2*RR*math.sin(math.radians(dd)/2)
   DLL=np.array([dh,dh+(hi-lo)/2,0.]);DD=-DLL;UU=DLL
   for dc in (lo,hi):
    u=math.radians(-(B.lever_angle(dc)-B.lever_angle(md)))
    A=M.rot_z(u)
    # Exact continuous local rotation agrees at bin edges for each stock mover.
    check=(t-B.PIVOT)@A.T+B.PIVOT
    assert np.allclose(check,C.world(B.lever(dc)[j]),atol=2e-8),j
  l,h=box(q);l=l+DD;h=h+UU
  for key,bundle in new.items():
   mat=((bundle[0],bundle[1]),bundle[2],bundle[3],bundle[4])
   ml,mh=box(mat[3])
   AABB=gapDistance((l,h),(ml,mh))
   radial=None
   if j>=5:
     pc=p.pos*.4-[0.,md,0.]
     # These axle/bush pieces keep fixed orientation, and their cylinder centres
     # follow the known relative X interval with relative Y exactly constant.
     rad=np.linalg.norm((q-pc)[...,:2],axis=-1).max()
     dist=gapDistance((pc[:2]+np.asarray(DD)[:2],pc[:2]+np.asarray(UU)[:2]),(ml[:2],mh[:2]))
     axial=max(0.0,float(ml[2]-h[2]),float(l[2]-mh[2]))
     radial=math.hypot(max(0.,dist-rad),axial)
   planar0=0.
   # In midpoint lever-local directions a true separating projection need not be
   # limited by the much looser world axis-aligned lever envelope.
   if j<3:
    for ax in (p.rot[:,0],p.rot[:,2]):
     assert abs(np.linalg.norm(ax)-1.)<1e-10
     def proj(arr):
      S=np.einsum('nsi,i->ns',arr,ax);return float(S.min()),float(S.max())
     b0,b1=proj(mat[3]);a0,a1=proj(q)
     bb=dh*float(np.linalg.norm(ax[:2]))+(hi-lo)/2*abs(float(ax[1]))
     planar0=max(planar0,b0-a1-bb,a0-bb-b1)
   bbs.append((max(AABB,radial or 0.,planar0),lo,hi,key,mat[1],p.note,AABB,radial,planar0))
v=min(bbs)
assert abs(v[0]-5.24298231957867)<1e-8
from scipy.spatial import cKDTree
Dlimit=40.8
vp=np.unique((new[291][4]+[0.,Dlimit,0.]).reshape(-1,3),axis=0)
qv=np.unique(C.world(B.lever(Dlimit)[0]).reshape(-1,3),axis=0)
qd,qi=cKDTree(qv).query(vp,k=1)
jj=int(np.argmin(qd))
lever_upper=dict(at_drop_mm=Dlimit,mirror_32140_vertex_xyz_mm=vp[jj].tolist(),
  still_original_40490_vertex_xyz_mm=qv[int(qi[jj])].tolist(),distance_mm=float(qd[jj]))
assert lever_upper['distance_mm']>=v[0]-1e-8
support_steps=root/'mechanical/assembly/support-steps.json'
step_sha='d66941f894141787aea01b4501f558f34d2150caabb97f3c6dd1ab884d686306'
assert sha256(support_steps.read_bytes()).hexdigest()==step_sha
steps={v['id']:v for v in json.loads(support_steps.read_text())['steps']}
assert 'x_locator_middle_spacer' in [r['id']for r in steps['D132-075']['new_parts']]
assert 'x_locator_native32140' in [r['id']for r in steps['D132-076']['new_parts']]
assert any('名义入孔8毫米' in v for v in steps['D132-077']['instructions_zh'])
report=dict(
 status='NOMINAL EXTERNAL F RETURN >=1MM SCREEN PASSED; PHYSICAL AND WHOLE-SEQUENCE RELEASE HOLD',
 source='original 9b1bc6115f4940d5227bad8dd282f9b5c32c9e27 + pinned B work lock + earlier BASE254 inward candidate unchanged',
 original_assembly_notes_source_sha256=step_sha, prior_inward_column_numeric_report_sha256="f64c75e033db03f92fe82ae92b8d9cb1d6f84c2f758ceab30dfac85209bef12d",
 namedOriginalFunction='D132-073/075/076/077: original 18654 supports original 6558 over 8 mm plane x36 to44; original second transverse 2780 into existing x-locator post at Y32; retaining top 6558 shoulders, load route through face spacer to native32140.',
 alternate_registry=registered,full_original_deck_anchor_assy_is_in_both_cases=whole,
 candidate_local_minimum_staged_translations=bare_local,
 counterfactual_installed_from_far_outside_first_hard=external_retrofit,
 face_overlap_witness=face_hold,
 scope=dict(real_oem_tire='same untuned 50951 roots from previous accepted geometry audit, all 8 at their frozen stock centre and pose',
            F_move='all 73 fixed-open F pieces, full original high latch and both keys, static open R and L +65, B 0 that includes fixed work lock; only X corner mirror plus prior inward column.',
            unchanged='original 3 decks, two lower 15100 roots, stock gauge faces, B lock and keys, original short lever and F jaws. No setpoint change.'),
 high_F65to0_nominal_external_whole_motion=dict(
     interval_count=13,moving_pieces=73,static_external_pieces=len(finalS),all_interval_pair_count=13*73*len(finalS),
     rough_old_box_for_third_pair_lowest_mm=min(best_exception)[0],other_external_all_intervals_lower_bound_mm=bound_other[0],
     limiting_pair='F144 original OEM 50951 vs BASE283 stock X locator 32316, no material overlap implied by loose box',
     third_pair_two_dimensional_axial_radial_subdivision_certificates=rz,
     global_minimum_proved_lower_bound_mm=min(rz[-1]['bound_mm'],bound_other[0]),
     global_distance_upper_bound_mm=upper_F_distance,upper_witness=dict(roll_deg=pair[0],tire_native_vertex_mm=pair[1],upper_bar_native_vertex_mm=pair[2]),
     not_an_exact_global_clearance=True),
 same_tray_linear_other_original_fixed_parts=low_linear,
 preserved_lever_independent_full_travel=dict(
   conservative_min_new_mirror_vs_lever_lower_bound_mm=v[0],minimum_bin_mm=[float(v[1]),float(v[2])],
   name=v[5],clearance_target_1mm_for_this_lower_action_not_equated_to_high_F_return=True,
   lever_local_plane_lower_bound_mm=float(v[8]), native_vertex_distance_upper_example=lever_upper,
   scope='102 contiguous exact bounded subintervals; short lever and decks kept. Linear down stage only after a hypothetical safe high-tray release; neither loads nor key removal qualified.'),
 no_retest_ideal_56_cube_or_drive_phase=True,
 measured_hardware=False, hardware_commands=0, remote_updates=0)
print(json.dumps(report,indent=2,allow_nan=False))
