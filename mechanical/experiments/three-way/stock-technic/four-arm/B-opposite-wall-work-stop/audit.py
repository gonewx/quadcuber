"""One +X rigid B0 replacement: contact is real, existing drivetrain blocks assembly."""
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


XREF=np.diag([-1.,1.,1.])
INFLIP_Y=np.diag([1.,-1.,1.])
INFLIP_Z=np.diag([1.,1.,-1.])
additions=[];setup=[]
for row in frozen['new']:
 n=row['id'];part=row['part'].removesuffix('.dat')
 rotation=XREF@np.array(row['rotation'])@(INFLIP_Z if part in ('2780','6558') else INFLIP_Y)
 xyz=XREF@np.array(row['xyz'])
 assert np.isclose(np.linalg.det(rotation),1.)
 setup.append(dict(id=n,part=part+'.dat',origin_mm=xyz.tolist(),rotation=rotation.tolist()))
 additions.append(body('plus-X-'+n,part,xyz,rotation))
assert len(additions)==14
carrier=select(additions,'plus-X-outer-frame')
loose=[g for g in additions if 'plus-X-wall-' not in g[0]]
assert len(loose)==12
ref0=with_pose(0.,0.)
old_3713=select(ref0,'B26'); old_44294=select(ref0,'B23')
assert old_3713[1]=='3713.dat' and old_44294[1]=='44294.dat'
basis_pairs=(np.array([.371,.582,.727]),np.array([-.763,.419,-.496]),np.array([.430,-.311,.847]))
def xy_slice_radial_intervals(g,z,center):
 result=[]
 for t in g[2]:
  if not (t[:,2].min()<=z<=t[:,2].max()):continue
  assert not (abs(t[:,2]-z)<1e-7).any()
  line=[]
  for a,b in zip(t,np.roll(t,-1,axis=0)):
   if (a[2]-z)*(b[2]-z)<0:
    line.append((a+(b-a)*((z-a[2])/(b[2]-a[2])))[:2]-center)
  assert len(line)==2
  a,b=line;d=b-a;norm=np.dot(d,d)
  k=0. if norm<1e-15 else float(np.clip(-np.dot(a,d)/norm,0.,1.))
  result.append((float(np.linalg.norm(a+k*d)),float(max(np.linalg.norm(a),np.linalg.norm(b)))))
 return result
# A perfect annulus is NOT assumed. Native section boundaries stay away from
# the selected entire circle; one true interior seed then fixes the parity
# on that entire circle. The frame witness therefore survives any clock of
# the original coaxial bush, not just the nominal gear phase.
z=-115.11;R=2.75;cx=np.array([40.,0.])
ranges=xy_slice_radial_intervals(old_3713,z,cx)
assert ranges and all(not l<=R<=h for l,h in ranges)
rmargin=min(min(abs(n-R)for n in q)for q in ranges)
assert rmargin>.34
t=np.deg2rad(3.);pt=np.array([40.+R*np.cos(t),R*np.sin(t),z])
parity={}
for g in (old_3713,carrier):
 rays=[ray_cross(g[2],pt,d)for d in basis_pairs]
 assert all(len(r)%2==1 for r in rays)
 parity[g[0]]=rays
reserve=[]
for o in (0.,M.OPEN_S):
 bg=with_pose(o,0.)
 h=select(bg,'B162')
 assert h[1]=='3708.dat'
 check=[ray_cross(h[2],np.array([.2,.2,-109.]),d)for d in basis_pairs]
 assert all(len(w)%2==1 for w in check)
 ports=[]
 for y in (16.,24.):
  q=body('static-B44-geometric-through-probe','32062',[36.,y,-112.])
  assert not hit(q,bg)
  p1=select(bg,'B44');r=ray_cross(p1[2],np.array([26.,y,-112.]),np.array([1.,0.,0.]))
  assert not r
  ports.append(dict(center_axis_YZ_mm=[y,-112.],true_B44_X_depth_mm=[28.,36.],
    ray_on_axis_through_station_absent_physical_wall=True,stock_32062_part_sample_X_mm=[28.,44.],
    no_strict_native_hits_with_alignment_only=True))
 reserve.append(dict(B_jaw_native_LDU=o,fixed_B44_two_reaction_ports=ports,
    existing_axially_sliding_3708_Z_limits_mm=[h[3][2],h[4][2]],
    its_shared_center_material_at_mm=[.2,.2,-109.],same_point_positive_odd_exit_rays=check))

old_bilateral=[]
for s in (0.,M.OPEN_S):
 for roll in (-.1,0.,.1):
  bg=with_pose(s,roll)
  for n in ('shoe--24','shoe-24'):
   g=select(ref,n);point=witness_x(g,select(ref0,'B100'),-36.)
   assert 11.5<point['area_mm2']<11.6
   w=hit(g,[select(bg,'B100')]);yes=roll!=0 and n==('shoe--24' if roll<0 else 'shoe-24')
   assert bool(w)==yes
   old_bilateral.append(dict(B_jaw_native_LDU=s,roll_deg=roll,old_shoe=n,plane_X_minus36=point,strict_hit=w))
def shifted(g,x):
 d=np.array([x,0.,0.])
 return g[0],g[1],g[2]+d,g[3]+d,g[4]+d
def scope_for_X(g,bg):
 lo,hi=g[3],g[4]+[32.,0.,0.]
 return [a for a in bg if np.all(lo<=a[4]+1e-8)and np.all(a[3]<=hi+1e-8)]
cases=[]
for other in (-65.,65.):
 for op in (0.,M.OPEN_S):
  bg=with_pose(op,0.,other)
  seated=[dict(candidate=g[0],hits=h)for g in additions if (h:=hit(g,bg))]
  assert [a['candidate']for a in seated]==['plus-X-outer-frame','plus-X-wall-pin-16','plus-X-wall-three-layer-pin-24']
  assert_nom(seated[0]['hits'],['B26'])
  assert all([h['other']for h in a['hits']]==['B44'] for a in seated[1:])
  scope=[(g,scope_for_X(g,bg))for g in loose]
  last=None
  for step in range(128,-1,-1):
   x=.25*step
   hit_x=[dict(candidate=g[0],hits=h)for g,cur in scope if (h:=hit(shifted(g,x),cur))]
   if hit_x:break
   last=x
  assert hit_x and (last,x)==(7.75,7.5)
  assert hit_x[0]['candidate']=='plus-X-outer-frame'
  second_block=hit(shifted(carrier,.05),[select(bg,'B23')])
  assert_nom(second_block,['B23'])
  state=[]
  for roll in (-.1,0.,.1):
   b=select(with_pose(op,roll,other),'B109')
   for n in ('shoe--24','shoe-24'):
    g=select(additions,'plus-X-'+n);face=witness_x(g,select(ref0,'B109'),36.)
    assert 11.5<face['area_mm2']<11.6
    h=hit(g,[b]);assert bool(h)==(roll!=0 and n==('shoe-24' if roll<0 else 'shoe--24'))
    state.append(dict(B_roll_deg=roll,claimed_candidate_shoe_only=n,real_B109_face_x36=face,strict_hit=h))
  cases.append(dict(other_arm_open_park_deg=other,B_open_native_LDU=op,seated_hard_stator_and_intended_pin_fits=seated,
    detached_plus_X_path_sample_stride_mm=.25,last_clear_separation_from_nominal_mm=last,
    first_strict_separation_from_nominal_mm=x,first_strict_approach_hit=hit_x,
    independent_near_seat_plus_X0p05_44294_pair=second_block,pin_fits_not_measured_elastic=True,
    conditional_statically_interfering_candidate_shoes=state))

# B model rolls all actual B.head geometry about global Z. Max radius is
# invariant through the angle arc when the tested opening remains fixed.
Bmax=max((float(np.linalg.norm(g[2][...,:2],axis=2).max()),g[0])for g,h in obs(M.OPEN_S,0.)if h)
candidate_min_x=min(g[3][0] for g in loose)
detached_x=24.
rad_lower=candidate_min_x+detached_x-Bmax[0]
assert rad_lower>4.
windows=[]
for other in (-65.,65.):
 for roll in (-65.,65.):
  bg=with_pose(M.OPEN_S,roll,other)
  b=select(bg,'B109')
  nominal=[]
  for n in ('shoe--24','shoe-24'):
   h=hit(select(additions,'plus-X-'+n),[b])
   if h:nominal.append(dict(candidate='plus-X-'+n,hits=h))
  assert [r['candidate']for r in nominal]==['plus-X-shoe--24' if roll<0 else 'plus-X-shoe-24']
  snapshot_h=[dict(candidate=g[0],hits=h)for g in loose if (h:=hit(shifted(g,detached_x),bg))]
  assert not snapshot_h
  windows.append(dict(B_open_native_LDU=M.OPEN_S,B_static_roll_deg=roll,RLF_open_park_deg=other,
    mounted_counterfactual_strict_shoe_hits=nominal,disconnected_bare_carrier_at_plus_X24_nominal_endpoint_hits=snapshot_h))
stats=dict(status='HOLD: TRUE OPPOSITE WORK SHOE CONTACT, NO ASSEMBLABLE +X RETURN; DO NOT REPLACE OR RELEASE THE EXISTING B LOCK',
    scope='979 original native stock/proxy background parts, high original tray, original motor train and collars retained. Use proper stock orientation and stock original coordinates. No current equipment, disassembly, worn fit or user instructions.',
    two_root_functions=dict(chosen='Stationary B44 +X two-hole rail, X28–36 at Y16 and 24/Z−112. Static angular reaction candidate for positive-X B109 shoes.',
      comparison_only='Central mold line of original stationary turntable B33 (Z−116..−102) is already traversed by a real B162 sliding 3708; not a spare fixed axis or a rigorously retained drive mount.'),
    existing_motor_guide=dict(original_44294_part_id='44294.dat',axis_XY_mm=[40.,0.],native_Z_mm=[old_44294[3][2],old_44294[4][2]],
      adjacent_3713_B26_Z_mm=[old_3713[3][2],old_3713[4][2]],not_free_anchorage=True),
    shafts_and_fixed_roots=reserve,old_minus_X_shoes_true_nominal_controls=old_bilateral,one_proper_plus_X_counterpart_stock_poses=setup,
    independent_clock_invariant_B26_block=dict(collision_interior_XYZ_mm=pt.tolist(),stock_collar_original_Z_section_mm=z,
      B26_complete_section_radii_min_gap_to_r2p75_mm=rmargin,
      cross_section_segments_count=len(ranges),both_bodies_three_true_odd_rays=parity,
      holds_for_any_B26_clock_as_long_as_axial_seat_preserved=True,
      caveat='B26 phase invariant under native rotation about its original Z axis; does not assume arbitrary axial movement or account for removing any original piece.'),
    seated_and_approach=cases,
    high_tray_plus_minus65_stationary_windows=windows,
    analytic_detached_plus_X24_geometric_head_envelope_only=dict(B_old_full_open_head_native_max_radius_mm=Bmax[0],limiting_part=Bmax[1],
      new_12_part_detached_inner_X_mm=candidate_min_x+detached_x,single_axis_lower_separation_mm=rad_lower,
      model_scope='Continuous against all old B head angles with jaws held at the original full-open pose; other arms evaluated only in the two ±65 parks, not asserted continuous. Anchor pins are absent only in detached clearance comparison; no built slider, parked hold, anti-pull or passage through the gear-side obstruction.'),
      conclusion='Neither the nearby solid pinholes nor an opposite torque sign is enough. B26 rejects the real installed frame even at true B0; during approach nearby B23 can independently obstruct. Opposite shoes left installed also obstruct both ±65 windows. Keep old project HOLD, do not delete the drivetrain or add a speculative gate.')
print(json.dumps(stats,indent=2,allow_nan=False))
