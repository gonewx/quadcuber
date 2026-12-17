"""The removable B0 split-gap index proves passage, not registered closure."""
from pathlib import Path
from hashlib import sha256
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
assert len(sys.argv) in (2,3),'usage: audit.py /explicit/LDraw/24316.dat [frozen repo root]'
root=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else here.parents[5]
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
# Existing affine translation kernel, also used by B-fixed-manual-side-cap.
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

asset=Path(sys.argv[1]);digest=sha256(asset.read_bytes()).hexdigest()
assert digest=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
assert '24316.dat' not in C.files
C.files['24316.dat']=asset.read_text().splitlines()
L=M.orient('+z','+x','+y')
carrier=body('stationary-32526-side-guide','32526',[-40.,0.,-112.],L)
key=body('manual-index-24316','24316',[-33.,0.,-96.])
pins=[body('local-2780:'+str(y),'2780',[-36.,y,-112.])for y in (16.,24.)]
D=np.array([-32.,0.,0.])
def affine(g,d,bg):
 lo=g[3]+np.minimum(d,0);hi=g[4]+np.maximum(d,0)
 out=[]
 for a in bg:
  if gap(lo,hi,a)>1e-8:continue
  out.append(dict(other=a[0],part=a[1],continuous_strict_edge_face_witness=swept_strict(g[2],a[2],d)))
 return out
def section_ray(m,x,z):
 return [i-40. for i in ray_cross(m[2],np.array([x,-40.,z]),np.array([0.,1.,0.]))]
def rotate(g,deg):
 m=g[2]@M.rot_z(np.deg2rad(deg)).T
 return g[0],g[1],m,m.min((0,1)),m.max((0,1))
def poly(t,z,sign):
 out=[]
 for p,n in zip(t,list(t[1:])+[t[0]]):
  a=(p[2]-z)*sign;b=(n[2]-z)*sign
  if a<=0:out.append(p)
  if a*b<0:out.append(p+(n-p)*a/(a-b))
 return out
def slab_rho(rotors,z1,z2):
 rows=[]
 for g in rotors:
  if max(z1,g[3][2])>min(z2,g[4][2])+1e-8:continue
  vert=[]
  for t in g[2]:
   if t[:,2].max()<z1 or t[:,2].min()>z2:continue
   h=poly(t,z1,-1)
   if h:vert.extend(poly(h,z2,1))
  if vert:
   r=float(np.linalg.norm(np.array(vert)[:,:2],axis=1).max())
   rows.append((r,g[0]))
 return max(rows)

at0=with_pose(0.,0.,65.)
B96=select(at0,'B96');B97=select(at0,'B97')
hole_evidence=(section_ray(B96,-24.,-96.),section_ray(B97,-24.,-96.))
assert np.allclose(hole_evidence,[[-11.6,-10.4,-5.6,-4.4],[4.4,5.6,10.4,11.6]])
assert np.allclose(key[3],[-44.8,-3.2,-99.2]) and np.allclose(key[4],[-21.,3.2,-92.8])
assert witness_x(carrier,key,-44.)['area_mm2']==0.
angles=[]
withopen=[q for q,h in obs(M.OPEN_S,0.,65.)if h]
allrot=[q for q in withopen if max(q[3][2],key[3][2])<=min(q[4][2],key[4][2])]
# Verify that explicit signed Z rotation agrees with the frozen mechanical model.
row=select(with_pose(M.OPEN_S,23.,65.),'B96')
assert np.allclose(rotate(B96,23.)[2],row[2])
for sign,part in ((-1.,'B96'),(1.,'B97')):
 last=None
 for cd in range(0,326):
  d=cd/100.
  rr=[rotate(g,d*sign)for g in allrot if gap(g[3]-[13,13,0],g[4]+[13,13,0],key)<1e-8]
  hh=hit(key,rr)
  if hh:break
  last=d
 assert_nom(hh,[part])
 assert (last,d)==(3.16,3.17)
 angles.append(dict(sign=sign,last_clear_sample_deg=last*sign,first_strict_sample_deg=d*sign,
   witness=hh,angle_step_deg=.01,sign_convention='old B model degree about native world +Z'))
push=[]
for k in range(0,41):
 dx=k*.05
 z=hit(body('positive-X-manual-key-travel','24316',[-33.+dx,0.,-96.]),[carrier,select(at0,'B114')])
 if z:break
 push.append(dx)
assert np.isclose(dx,1.85)and np.isclose(push[-1],1.8)
assert_nom(z,['B114'])
travel=dict(nominal_head_stationary_YZ_face_overlap_at_X_minus44_mm2=0.,
 key_can_push_into_the_rotating_ring_at_forward_dX_mm=dx,last_forward_sample_with_no_crossing_mm=push[-1],
 first_forward_witness=z,closure_on_a_fixed_shouldered_working_surface=False,
 key_nominal_outside_flange_extent_mm=[key[3][0],-44.],key_nominal_tip_X_mm=key[4][0],
 axial_outbound_minimum_from_nominal_for_entire_key_left_of_guide_mm_strictly_more_than=23.,
 key_at_tested_plus32_outward_distance_X_interval=[key[3][0]+D[0],key[4][0]+D[0]],
 vacant_axial_gap_to_guide_after_full_extraction_mm=carrier[3][0]-key[4][0]-D[0])
windows=[]
for other in (-65.,65.):
 for opening in (0.,M.OPEN_S):
  bg=with_pose(opening,0.,other)
  assert not hit(carrier,bg)
  rail_h=affine(carrier,D,bg)
  assert all(r['continuous_strict_edge_face_witness'] is None for r in rail_h)
  seats=[]
  for p in pins:
   nominal=hit(p,bg+[carrier]);assert_nom(nominal,['B40',carrier[0]])
   zt=affine(p,D,bg+[carrier])
   assert {w['other']for w in zt if w['continuous_strict_edge_face_witness']is not None}<={carrier[0],'B40'}
   seats.append(dict(gauge=p[0],nominal_pin_mesh_fit=nominal,
    swept_X_pin_stock_fit_only=zt,retention_or_force_not_inferred=True))
  keys=[]
  for a in (0.,-65.,65.,180.):
   rest=with_pose(opening,a,other)+[carrier]+pins
   assert not hit(key,rest)
   k=affine(key,D,rest)
   assert not[k0 for k0 in k if k0['continuous_strict_edge_face_witness']is not None],k
   keys.append(dict(B_roll_deg=a,key_same_engagement_position_nominal_clear=True,
      continuous_strict_edge_face_no_hit_axial_translation_mm=D.tolist(),retreat_candidates=k,
      this_not_permissive_index_if_wrong_angle=(a!=0.)))
  windows.append(dict(B_jaw_native_LDU=opening,adjacent_arms_full_open_park_deg=other,
    bare_32526_installation_is_reverse_of_linear_outward32_mm=rail_h,
    two_2780_snap_fits=seats,empty_key_slide_or_false_seat=keys))

bounded=[]
for g in [carrier,*pins,(key[0],key[1],key[2]+D,key[3]+D,key[4]+D)]:
 radius,part=slab_rho(withopen,g[3][2],g[4][2])
 lower=-g[4][0]-radius
 assert lower>5.2
 bounded.append(dict(new_component=g[0],native_Z_slab_mm=[g[3][2],g[4][2]],
   maximum_original_B_rotor_native_radius_mm=radius,limiting_original_radius_part=part,
   whole_B_roll_single_axis_clearance_lower_bound_mm=lower))
out=dict(status='HOLD: EXTRACTABLE OEM INDEX TRIAL DOES NOT PROVE B0 OR POSITIVE HANDS-FREE HOLD',
 scope='Rigid native LDraw coordinates X/Y/Z mm (Y down), original high tray and 979 nominal old parts retained; competitor B0 cheeks referenced, not installed with the alternative. No rig assembled or hardware operated.',
 stock_sha256_24316=digest,
 original_ground_two_X_roots=dict(part='B40 40490',YZ_mm=[[16.,-112.],[24.,-112.]],overlapping_stock_pin_operations_are_named_elastic_mates_only=True),
 nominee=dict(new_fixed_32526_pose_mm=[-40.,0.,-112.],new_fixed_32526_rotation=L.tolist(),
  one_exterior_outward_X_pull_stock_24316_nominal_origin_mm=[-33.,0.,-96.],
  actual_moving_passage_not_a_bore=dict(XZ_of_ray_mm=[-24.,-96.],
      negative_and_positive_original_32526_Y_boundary_intersections_mm=hole_evidence,
      two_opposing_moving_edges_mm=[-4.4,4.4],
      main_key_shaft_width_mm=4.8,
      nominal_centerline_half_clearance_to_original_edges_mm=2.0,
      note='This is one nominal fixed-coordinate material ray, not a loaded gap, tolerance, or shoe contact model.')),
 effective_retreat_and_false_seats=windows,
 angle_reaction_negative_and_positive=angles,axial_closed_side_and_retraction=travel,
 continuous_clearance_when_fully_retracted_and_B_held_full_open=bounded,
 operating_boundary=dict(prestart_manual_load='A separate positively retained, verified B0 restraint could be fitted only before a solve in a design where B remains fixed thereafter. A human hand must not maintain the latch or interact during any automated solve.',
   if_any_solve_move_requires_unlock='A manually removable key cannot deliver unattended solve under that motion contract; use an existing-actuator driven verified captive latch or a truly fixed B topology instead. Both alternatives need separate physical proof.',
   setup_and_unload='Not an operating instruction. Real load and tray custody, safe stopped state, a verified open path, true B0 and its actual positive key retention must be distinct evidence, never inferred from key travel, a captured screenshot or events.',
   tested_candidate_not_approved=True),
 conclusion='This alternative can be removed as a rigid nominal test and has sampled bilateral stops, but fully inserted does not imply B0, carrier-side flange has no true closed bearing, no outward capture is present, and overtravel strikes the moving 18938. Do not extend to full automatic operation or another transverse-cap variation.')
print(json.dumps(out,indent=2,allow_nan=False))
