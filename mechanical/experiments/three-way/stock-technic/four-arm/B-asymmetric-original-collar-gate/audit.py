"""A real front asymmetry, tested by one stock directional bar; no accessible B0 interlock."""
from pathlib import Path
from hashlib import sha256
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for l in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
 h,p=l.split('  ',1);assert sha256((root/p).read_bytes()).hexdigest()==h,p
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
three=Path('mechanical/experiments/three-way')
spec=importlib.util.spec_from_file_location('old_high_tray',root/three/'four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C
path=root/three/'stock-technic/turntable/correction/native_check.py'
ns={};exec(compile(path.read_text(),path.name,'exec'),ns)
strict=ns['crossing']
H=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(H)==311
def with_bounds(p):
 t=C.world(p);return (p.note,p.name,t,t.min((0,1)),t.max((0,1)))
F=[with_bounds(p)for p in H]
def hit(g,bg):
 n,pa,t,lo,hi=g;hs=[]
 for j,k,q,a,b in bg:
  if np.any(lo>b+1e-8) or np.any(a>hi+1e-8):continue
  w=strict(t,q)
  if w is not None:hs.append(dict(other=j,part=k,true_strict_point_mm=np.asarray(w).tolist()))
 return hs
def xyarea(p):
 return .5*sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(p,list(p[1:])+[p[0]]))
def fclip(p,q):
 if xyarea(q)<0:q=q[::-1]
 p=list(p)
 for a,b in zip(q,list(q[1:])+[q[0]]):
  now=[];d=b-a
  for x,y in zip(p,p[1:]+p[:1]):
   v=d[0]*(x[1]-a[1])-d[1]*(x[0]-a[0]);w=d[0]*(y[1]-a[1])-d[1]*(y[0]-a[0])
   if v>=-1e-8:now.append(x)
   if (v < -1e-8 and w >1e-8) or (w < -1e-8 and v >1e-8):now.append(x+(y-x)*v/(v-w))
  p=now
  if not p:break
 return p
def pressure(g1,g2,y):
 def face(g):
  t=g[2]
  return t[(abs(t[:,:,1]-y)<1e-7).all(1)][:,:,[0,2]]
 aa,bb=map(face,(g1,g2))
 if not (len(aa) and len(bb)):
  return dict(area_mm2=0.,area_triangle_pairs=0,witness_mm=None)
 lo,hi=bb.min(1),bb.max(1)
 total=0.;count=0;point=None
 for a in aa:
  for b in bb[(a.min(0)<=hi+1e-8).all(1)&(lo<=a.max(0)+1e-8).all(1)]:
   c=fclip(a,b)
   if len(c)<3:continue
   v=abs(xyarea(c))
   if v<=1e-8:continue
   total+=v;count+=1
   if point is None:
    x,z=np.mean(c,axis=0).tolist();point=[x,y,z]
 return dict(area_mm2=total,area_triangle_pairs=count,witness_mm=point)
def gap(lo,hi,other):
 return float(np.linalg.norm(np.maximum(np.maximum(other[3]-hi,lo-other[4]),0.)))
M=B.M;I=np.eye(3)
def body(n,part,p,r=I):
 return with_bounds(B.native(part+'.dat',p,r,n))
up=three/'stock-technic/four-arm/fixed-B-cheek-stop/report.json'
frozen=json.loads((root/up).read_text())
ref=[with_bounds(B.native(r['part'],r['xyz'],r['rotation'],r['id']))for r in frozen['new']]
assert len(ref)==14
# Frozen outside-latch configuration: no reinstatement of folding wing's original second pin.
def obs(opening,angle,other=65.):
 n={};a=[]
 for p in C.state_parts({arm:(opening if arm=='B' else M.OPEN_S,angle if arm=='B' else other)for arm in M.ARMS},True):
  i=n.get(p.arm,0);n[p.arm]=i+1;w=with_bounds(p)
  a.append(((p.arm+str(i),*w[1:]),p.arm=='B' and p.head))
 assert len(a)+len(F)==979
 return a
def ray_cross(t,p,v):
 a=t[:,0];u=t[:,1]-a;w=t[:,2]-a
 f=np.cross(v,w);det=(u*f).sum(1);q=p-a;g=np.cross(q,u);m=abs(det)>1e-10
 b=np.divide((q*f).sum(1),det,out=np.zeros_like(det),where=m)
 c=np.divide((v*g).sum(1),det,out=np.zeros_like(det),where=m)
 d=np.divide((w*g).sum(1),det,out=np.zeros_like(det),where=m)
 return np.unique(np.round(d[m&(b>=-1e-10)&(c>=-1e-10)&(b+c<=1.+1e-10)&(d>1e-9)],8)).tolist()

def select(bg,n):
 return next(x for x in bg if x[0]==n)
def dvec(a,b):
 return np.maximum(np.maximum(b[3]-a[4],a[3]-b[4]),0.)
def with_pose(o,a=0,other=65.):
 return F+[q[0] for q in obs(o,a,other)]
def assert_nom(collection,names):
 assert [v['other'] for v in collection]==names,collection
def witness_x(a,b,x):
 def q(o):return o[0],o[1],o[2][:,:,[1,0,2]],o[3][[1,0,2]],o[4][[1,0,2]]
 r=pressure(q(a),q(b),x)
 if r['witness_mm'] is not None:
  y,x,z=r['witness_mm'];r['witness_mm']=[x,y,z]
 return r



box=ns['bounds']
# Existing native affine translation kernel, also used by B-fixed-manual-side-cap.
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

ORI=M.orient('+z','+x','+y')
G=body('stock-40490-directional-bar','40490',[-16.,16.,-40.],ORI)
D=np.array([48.,0.,0.])
start=G[2]-D
whole_lo=G[3]-D
whole_hi=G[4]
assert np.allclose(G[3],[-20.,-19.6,-43.6]) and np.allclose(G[4],[-12.,51.6,-36.4])
def ccd(bg):
 out=[]
 for g in bg:
  if not (np.all(whole_lo<=g[4]+1e-8)and np.all(g[3]<=whole_hi+1e-8)):continue
  w=swept_strict(start,g[2],D)
  if w is None:continue
  out.append(dict(part=g[1],hit=g[0],**w))
 return sorted(out,key=lambda r:r['strictIntervalStarts'])
def nearest_bounds(a,b):
 v=dvec(a,b)
 return float(np.linalg.norm(v))
def sig(g):
 # Rigid 180 degree signs are integral; round away floating-point sin(pi).
 return {tuple(sorted(tuple(p) for p in t))for t in np.round(g[2],6)}
LOCAL_LO=np.array([-80.,-4.5,-99.6])
LOCAL_HI=np.array([-20.01,4.5,-92.4])
def in_window(q):
 return np.all(LOCAL_LO<=q[4]+1e-8)and np.all(q[3]<=LOCAL_HI+1e-8)
halfturn=[];states=[];protocol=[]
all_angles=[0.,-65.,65.,180.]
for opening in (0.,M.OPEN_S):
 fixed_obstructions={}
 bphase={}
 for angle in all_angles:
  bphase[angle]=with_pose(opening,angle,65.)
 ref0=bphase[0.]
 r0=[g for g,h in obs(opening,0.,65.)if h and in_window(g)]
 r180=[g for g,h in obs(opening,180.,65.)if h and in_window(g)]
 assert sorted(g[0]for g in r0)==['B114','B96','B97']
 assert sorted(g[0]for g in r180)==['B105','B106','B114']
 pairs={g0[0]:[g1[0]for g1 in r180 if g0[1]==g1[1] and sig(g0)==sig(g1)]for g0 in r0}
 assert pairs=={'B96':['B106'],'B97':['B105'],'B114':['B114']}
 halfturn.append(dict(B_open_native_LDU=opening,local_window_Lo_mm=LOCAL_LO.tolist(),local_window_Hi_mm=LOCAL_HI.tolist(),
  all_old_B_rotating_meshes_intersecting_window_have_unordered_surface_triangle_match_at_1e_minus6_mm=pairs,
  fixed_background_unchanged_for_B0_vs_B180=True,
  theorem='Any rigid profile staying entirely in this window has the same intersections with B at 0 and 180. This is not global symmetry of the original head.'))
 for angle in all_angles:
  orig=bphase[angle]
  key_vs_Bonly=ccd([p for p in orig if len(p[0])>1 and p[0][0]=='B' and p[0][1:].isdigit()])
  end=hit(G,orig)
  if angle==0.:
   assert not end and not key_vs_Bonly
   for other in (-65.,65.):
    bg=with_pose(opening,0.,other)
    assert not hit(G,bg)
    scene=ccd(bg)
    assert scene and all(not g['hit'].startswith('B') for g in scene)
    assert scene[0]['hit'].startswith('L')
    fixed_obstructions[str(other)]=dict(earliest_strict_example=scene[0],
      first_strict_travel_parameter_mm=48.*scene[0]['strictIntervalStarts'],
      scoped_linear_route_only=True,number_of_individual_native_hits=len(scene))
  else:
   assert key_vs_Bonly
   if angle==180.:
    assert_nom(end,['B150'])
   else:
    assert not end
  states.append(dict(old_B_jaw_native_LDU=opening,old_B_roll_deg=angle,
    proposed_bar_terminal_true_hits=end,actual_B_only_plus_X_entry_first_strict_example=(key_vs_Bonly[0]if key_vs_Bonly else None),
    axial_entry_start_mm=[-64.,16.,-40.],axial_entry_finish_mm=[-16.,16.,-40.],
    same_intended_pose_states_are_not_permission=angle in (-65.,65.),
    original_neighbor_obstructions_even_at_true_B0=fixed_obstructions if angle==0. else None))
 c0=select(ref0,'B141');c180=select(bphase[180.],'B150')
 assert c0[1]==c180[1]=='32054.dat'
 assert np.allclose([c0[3][0],c0[4][0],c180[3][0],c180[4][0]],[-8.,16.,-16.,8.])
 protocol.append(dict(B_open_native_LDU=opening,
  positive_Y_original_32054_at_B0=dict(original=c0[0],XYZ_bounds_mm=[c0[3].tolist(),c0[4].tolist()]),
  positive_Y_original_32054_at_B180=dict(original=c180[0],XYZ_bounds_mm=[c180[3].tolist(),c180[4].tolist()])))
 no_hold=[]
 for a in (-.1,0.,.1):
  bg=with_pose(opening,a,65.)
  assert not hit(G,[q for q in bg if q[0].startswith('B') and q[0][1:].isdigit()])
  no_hold.append(dict(B_roll_deg=a,bar_no_B_solid_interference=True))
 protocol[-1]['bar_does_not_support_either_small_sign']=no_hold

fixed0=with_pose(0.,0.)
old_shoe=[]
for o in (0.,M.OPEN_S):
 for dt in (-.1,0.,.1):
  orig,b180=with_pose(o,dt,65.),with_pose(o,180.+dt,65.)
  s0={};s180={}
  for n in ('shoe--24','shoe-24'):
   shoe=select(ref,n);s0[n]=hit(shoe,[select(orig,'B100')]);s180[n]=hit(shoe,[select(b180,'B109')])
   assert [x['true_strict_point_mm']for x in s0[n]]==[x['true_strict_point_mm']for x in s180[n]]
  old_shoe.append(dict(B_jaw_native_LDU=o,B_roll_delta_deg=dt,normal_B0_B100=s0,half_turn_B109=s180,old_shoes_have_same_hit_sign_and_point=True))
out=dict(status='HOLD: EXISTING FRONT COLLAR DISTINGUISHES HALF TURN LOCALLY, BUT NO REACHABLE ANCHORED DUAL-SIGN B0 LOCK',
 scope='Native original 979 rigid instances with original high tray. Comparator stock old minus-X shoes only referenced separately, not added to tested directional bar background. No loaded proof, human operation, manufacture, or tolerances.',
 closed_rear_original_two_hole_aperture_slab_symmetry=halfturn,
 explicit_asymmetry_away_from_two_hole_approach=protocol,
 only_trial=dict(stock='40490.dat',orientation=ORI.tolist(),final_XYZ_mm=[-16.,16.,-40.],
   approach_all_contacts=states,datum_box_original_B40_nominal_axial_Z_gap_mm=dvec(G,select(fixed0,'B40'))[2],
   old_root_and_new_Y16_Y24_nearest_aligned_hole_Z_center_distance_mm=72.,
   no_built_stationary_mount=True,clearance_from_each_old_shoe_in_nominal_final_pose_mm={
    n:nearest_bounds(G,select(ref,n))for n in ('shoe--24','shoe-24')}),
 original_shoe_agrees_with_wrong_half_turn=old_shoe,
 decision=dict(B_only_discriminator_in_limited_planned_travel='true shoulder collision at 180, native entry crossing at both ±65 (same final pose may be free), no B interference at 0.',
  cannot_accept=True,independent_actual_good_state_route='Rejected by existing L-arm mesh even at true B0 with original high tray and parked ±65 other arms.',
  cannot_back_up_old_shoes='No physically reached frame mount and no small-angle bilateral return, despite terminal CAD separation between the parts; old shoes themselves have a true 180-degree alias.',
  necessary_different_architecture='Carry an unambiguous asymmetric feature to a physically accessible fixed datum/guide, or use an independently retained and positively sensed orientation stop with a proven assembly path. Directional proof, dual reaction, anti-withdrawal and cube custody are independent.',
  no_full_machine_symmetry_claim=True))
print(json.dumps(out,indent=2,allow_nan=False))
