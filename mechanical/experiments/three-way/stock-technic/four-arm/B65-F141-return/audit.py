"""Same-version continuous F return and one-sided shoulder. Offline geometry, not a controller."""

import importlib.util,sys,math,numpy as np,json
from pathlib import Path
from hashlib import sha256
src=Path(__file__).resolve().parent
dep=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else src.parent/'B65-FB-custody-geometry/audit.py'
dep_sha='0d6fa394e6fcdea30e3656c77c615aa3a3ed0c01c15ced5b8450644d3fe608fc'
assert sha256(dep.read_bytes()).hexdigest()==dep_sha
s=importlib.util.spec_from_file_location('closure',dep)
u=importlib.util.module_from_spec(s)
s.loader.exec_module(u)
M,C=u.M,u.C;O=u.O
base=tuple(u.S0)+u.arm('B',O,0)
A=M.ARM_ROT['F'];axis=A[:,0]
assert tuple(axis.astype(int))==(0,0,-1)
xy=np.abs(axis)<.5
def roll(angle):return A@M.rot_x(angle)@A.T
F0=u.module('F',O,0)
moving=[r for i,r in enumerate(u.arm('F',O,0))if F0[i].head]
oldpin=next(r for r in moving if r[0]=='F:141')
p=F0[141];Q=np.diag([-1.,-1.,1.]);t=p.pos.copy();t[0]*=-1.
newpin=oldpin[:3]+((C.mesh(p.name)@(p.rot@Q).T+t)*.4,)
assert len(moving)==73 and len(base)==826
fixedF=[r for i,r in enumerate(u.arm('F',O,0))if not F0[i].head]
assert len(fixedF)==94
assert np.allclose(newpin[3].min((0,1))[0],-8.)and np.allclose(newpin[3].max((0,1))[0],16.)
def all_bounds():
 Plo,Phi=u.packed(base)
 by_pair={};results=[];own=[]
 for lo in range(60,-1,-5):
  hi=lo+5;m=(lo+hi)/2.; mid=roll(m)
  record={};other=[];tol_lo=[];tol_hi=[]
  for A0 in moving+[newpin]:
   n=A0[0]
   oldnew='new' if A0 is newpin else 'old' if A0 is oldpin else 'unchanged'
   g=A0[3];a,b=u.box(g@mid.T)
   r=float(np.linalg.norm(g[...,xy],axis=-1).max())
   h=2*r*math.sin(math.radians((hi-lo)/4.))*xy
   d=u.dist(a-h,b+h,Plo,Phi)
   j=int(np.argmin(d))
   one=dict(lower_mm=float(d[j]),moving=u.idm(A0),target=u.idm(base[j]),radius=r,midpoint_chord_max_mm=float(h.max()))
   if oldnew!='unchanged':record[oldnew]=one
   else:
    for k in np.flatnonzero(d<2.5):
     item=(n, base[k][0])
     by_pair[item]=min(by_pair.get(item,2.5),float(d[k]))
    other.append(one)
   if oldnew=='new':
    xx,yy=u.packed(fixedF)
    z=u.dist(a-h,b+h,xx,yy)
    for j in np.flatnonzero(z<1.e-9):own.append((lo,hi,fixedF[j][:3]))
  record['limiting_unchanged_AABB']=min(other,key=lambda p:p['lower_mm'])
  results.append(dict(bounds_angle_deg=[lo,hi],old_new_changed_pin=record))
 return results,by_pair,own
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


def threshold_pair(F,G,K=2.):
 def sig(T):return (T[...,2].min(1),T[...,2].max(1),radialmin(T),np.linalg.norm(T[...,:2],axis=-1).max(1))
 def gap(s,t):
  l,h,p,q=s;L,H,P,Q=t
  return np.hypot(np.maximum(0.,np.maximum(L-h,l-H)),np.maximum(0.,np.maximum(P-q,p-Q)))
 # Work in indexed triangular cells. If an enclosure isn't enough, replace the
 # pair by the 4x4 child pairs only. No distance estimated by time samples.
 def keep(F,G,pairs):
  f,g=sig(F),sig(G)
  d=gap(tuple(t[pairs[:,0]]for t in f),tuple(t[pairs[:,1]]for t in g))
  return pairs[d<K+1e-10]
 Fs,Gs=sig(F),sig(G);cc=[]
 for i in range(0,len(F),64):
  d=gap(tuple(t[i:i+64,None]for t in Fs),tuple(t[None]for t in Gs))
  a,b=np.nonzero(d<K+1e-10)
  cc.extend(zip(i+a,b))
 pairs=np.asarray(cc,int).reshape(-1,2)
 result=[len(pairs)]
 i=0
 while len(pairs) and i<7:
  f,re=np.unique(pairs[:,0],return_inverse=True);g,ri=np.unique(pairs[:,1],return_inverse=True)
  F=split4(F[f]);G=split4(G[g])
  E=np.array([re+k*len(f) for k in range(4)]).T;J=np.array([ri+k*len(g) for k in range(4)]).T
  pp=np.stack(np.broadcast_arrays(E[:,:,None],J[:,None,:]),axis=-1).reshape(-1,2)
  pairs=keep(F,G,pp)
  result.append(len(pairs))
  if len(pairs)>500000:break
  i+=1
 return result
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


def x_sections(T,yz):
 a=T[:,0,1:];v=T[:,1,1:]-a;w=T[:,2,1:]-a;d=np.asarray(yz)-a
 det=v[:,0]*w[:,1]-v[:,1]*w[:,0]
 fit=np.abs(det)>1e-12
 e=np.divide(d[:,0]*w[:,1]-d[:,1]*w[:,0],det,out=np.zeros_like(det),where=fit)
 f=np.divide(v[:,0]*d[:,1]-v[:,1]*d[:,0],det,out=np.zeros_like(det),where=fit)
 fit&=(e>=-1e-10)&(f>=-1e-10)&(e+f<=1+1e-10)
 return np.unique(np.round((T[:,0,0]+e*(T[:,1,0]-T[:,0,0])+f*(T[:,2,0]-T[:,0,0]))[fit],9)).tolist()

def shift_study(angle):
 R=roll(angle);d=np.array([1.,0.,0.])@R.T
 g=newpin[3]@R.T
 fs=[(n,na,nt,x@R.T if F0[i].head else x)for i,(n,na,nt,x) in enumerate(u.arm('F',O,0)) if i!=141]
 obs=fs+list(base)+[('CUBE:0','ideal 56 box','hypothetical stationary',u.CUBE)]
 xL,xU=u.packed(obs)
 out={}
 for start,stop in [(0.,24.),(8.,24.),(8.,0.),(0.,-0.5),(24.,25.)]:
  cur=g+start*d;delta=(stop-start)*d
  l,h=u.box(cur)
  L=l+np.minimum(delta,0.);H=h+np.maximum(delta,0.)
  candidates=[]
  for i in np.flatnonzero(u.dist(L,H,xL,xU)<=1e-9):
   hit=u.swept_strict(cur,obs[i][3],delta)
   if hit:candidates.append((u.idm(obs[i]),hit))
  out[f'{start:g}_to_{stop:g}']=candidates
 return out


def shoulder_stop():
 fork=u.arm('F',O,0)[137]
 count,w,n,m=facepair(newpin[3],fork[3],8.)
 assert count==64 and w is not None
 o=(p.pos*.4).copy();o[0]=8.
 r=float(np.linalg.norm((np.asarray(w)-o)[1:]))
 assert r>2.4
 L=x_sections(fork[3],w[1:]);T=x_sections(newpin[3],w[1:])
 assert L==[4.,8.] and T[0]==8. and T[-1]==16.
 # Inward shift takes the real shoulder face at x8 to x7.98, inside the
 # fork solid interval bounded by the two native crossings at the same yz.
 assert L[0]<7.98<L[-1]
 return dict(witness_xyz_local_roll_zero_mm=w,radial_distance_from_real_bore_center_mm=r,
   registered_bore_radius_mm=2.4,matching_native_plane_centroid_count=count,original_and_new_world_rotations_at_zero=[p.rot.tolist(),(p.rot@Q).tolist()],
   original_and_new_center_mm=[(p.pos*.4).tolist(),(t*.4).tolist()],
   fixed_fork_axial_surface_crossings_mm=L, stock_shoulder_axial_surface_crossings_mm=T,
   hypothetical_inward_0p02mm_would_intrude_fork_solid=True)

def retro():
 intervals,pairs,own=all_bounds()
 ident=('F:144','BASE:283')
 F=next(z[3]for z in moving if z[0]==ident[0])
 L=next(z[3]for z in base if z[0]==ident[1])
 levels=threshold_pair(F,L,2.05)
 assert levels==[539,1081,782,0]
 up,wp=closest_arcs(F,L)
 assert abs(up-2.6123000581749585)<1.e-9 and abs(up-np.linalg.norm(np.asarray(wp[1])-wp[2]))<1e-9
 rest=min((v,k)for k,v in pairs.items()if k!=ident)
 before=min([x for x in intervals],key=lambda r:r['old_new_changed_pin']['old']['lower_mm'])
 after=min([x for x in intervals],key=lambda r:r['old_new_changed_pin']['new']['lower_mm'])
 a=before['old_new_changed_pin']['old'];b=after['old_new_changed_pin']['new']
 assert abs(a['lower_mm']-2.651947527559628)<1.e-9
 assert abs(b['lower_mm']-3.2816829814876884)<1.e-9
 assert a['lower_mm']>up and b['lower_mm']>up
 same_min=min(float(rest[0]),2.05)
 assert same_min>2 and abs(same_min-2.027671678510069)<1e-9
 assert b['target']['id']=='R:150' and not own
 assert [x['bounds_angle_deg'] for x in intervals]==[[i,i+5]for i in range(60,-1,-5)]
 # Check relative registration at an off-grid 17.31 degrees; full rigid
 # path follows exact original rotation transform, not tile interpolation.
 rot=u.module('F',O,17.31)
 for i,p0 in enumerate(F0):
  if not p0.head:continue
  assert np.allclose(u.world(rot[i]),u.world(p0)@roll(17.31).T,atol=2.e-10)
 # New pin keeps 36+ in roll-zero z for all rolls; analytically all its
 # vertices keep this z because the old head turns around -Z.
 cube_signed=float(newpin[3][...,2].min()-28.)
 assert cube_signed>0.
 halfS={}
 for theta in (0.,32.5,65.):
  obs=shift_study(theta); ext=[]
  for row,x in obs['0_to_24']:
   if row['id'].startswith('F:'):continue
   ext.append((x['strictIntervalStarts']*24,row,x['exampleParameter']*24,x['exampleXYZ_mm']))
  ext.sort(key=lambda y:y[0])
  d=np.array([1.,0.,0.])@roll(theta).T
  halfS[str(theta)]=dict(insertion_and_escape_axis_material_positive_X_world_xyz=d.tolist(),
     relative_gravity_component_along_escape_axis_g=float(d[1]),all_external_witnesses_sorted=ext,
     complete_outward_shift_and_near_shoulder=obs)
 assert not halfS['32.5']['all_external_witnesses_sorted']
 ex=halfS['65.0']['all_external_witnesses_sorted'][0]
 assert ex[1]['id']=='R:150' and abs(ex[0]-4.07044941154)<1e-8 and ex[2]>ex[0]
 diag=shoulder_stop()
 a32=np.asarray(halfS['32.5']['insertion_and_escape_axis_material_positive_X_world_xyz'])
 diag['at_32p5_same_witness_rotated_xyz_mm']=(np.array(diag['witness_xyz_local_roll_zero_mm'])@roll(32.5).T).tolist()
 diag['half_withdrawn_example_from_plus8_to_plus24_mm']=dict(tip_X_mm_at_start=0.,remaining_possible_axial_stack_overlap_mm_at_start=8.,
    tip_X_mm_at_stop=16.,original_bore_stack_X_limits_mm=[-8,8],escaped_side='material positive X (the exposed collar end)',
    gravity_dot_g=float(a32[1]),independent_mechanical_catch=False)
 rm=boxes_for_opponent_at_end()
 return dict(status='NOMINAL EXTERNAL F RETURN >=2MM; AXIAL POSITIVE RETENTION HOLD',
   pinned_closure_audit_sha256=dep_sha,
   original_support_revision='c38ebe5 mirror; inward Z0 32523; fixed B cage; eight unscaled OEM 50951; no other geometry delta',
   local_pose='F jaw at original fully open q; phi returns 65 to 0; B held at roll 0 and open; R/L roll +65 and open; tray high, both keys in place',
   moving_count=73,external_count=826,part_changed_id='F:141',relative_roll_dir_from_branch='65→0 around physical F axis, with signed coordinate rotation along -Z',
   closed_intervals_in_schedule_order=intervals,
   changed_pin_old_minimum_lower=a,changed_pin_reversed_minimum_lower=b,
   unchanged_external_limited_broad_phase_pair_lower=dict(ids=rest[1],distance_mm=rest[0]),
   unchanged_OEM_tire_and_higher_bar_independent_radial_axial_bound=dict(ids=list(ident),threshold_mm=2.05,
       surviving_original_triangle_pairs_and_three_unfiltered_cell_subdivision_counts=levels),
   full_scope_nominal_common_lower_mm=same_min, full_scope_real_native_original_vertex_pair_upper_mm=up,
   at_native_upper_bound=dict(roll_deg=wp[0],tire_xyz_mm=wp[1],fixed_bar_xyz_mm=wp[2]),
   old_and_new_pin_both_certifiably_outside_the_common_minimum_set=True,exact_minimum_value_or_pair_identification_not_claimed=True,
   changed_F141_to_fixed_F_same_arm_boxes_have_no_unresolved_interval=True,changed_pin_to_frozen_ideal_cube_axial_lower_mm=cube_signed,
   local_axis_mating_and_anti_pullout=diag,current_roll_axes_signed_fault_injection=halfS,unintended_near65_counterexample_at_native_pin=rm,
   scope_limitations=['Only F65 to 0 at nominal fully open and same high tray. Range is not an allowance for backlash, deformation or weight.', 'Escape cases lock the mathematical angle; no power-loss dynamics, friction, actual angle, preload, acceleration or stops are inferred.', 'Existing intermediate hole crossings are nominal round-hole clip fits. Nearby R interference is a fault, not a safe catcher.', 'No right to grip, release keys or rotate layers; real loaded retention, F/B transfer, old gear phase and other maneuvers remain independent.'],
   hardware_writes=0,controller_writes=0,remote_writes=0)

def boxes_for_opponent_at_end():
 fixed=next(x for x in base if x[0]=='R:150')
 R=roll(65.);d=np.array([1.,0,0])@R.T;g=newpin[3]@R.T
 esp=4.07136463755
 w=u.native(g+esp*d,fixed[3])
 assert w is not None,esp
 return dict(angle_deg=65.,outward_travel_mm=esp,witness_xyz_mm=w,contact='R:150 vs F:141. Not a deliberate retention feature.')

if __name__=='__main__':
 print(json.dumps(retro(),indent=2,allow_nan=False))
