"""Read-only nominal CAD: exterior B52 two-port root does not close a B0 torque path."""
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
fix=[p for p in ref if p[0]!='rail-24-80']
Z=M.orient('+z','+y','-x')
Q=M.rot_z(np.pi)@Z
cases=[('stator','64179',[-60.,0.,-96.],M.orient('+z','+x','+y'))]
for y in (-8.,8.):
 cases.extend([(f'return-axis{y:g}','23948',[-76.,y,-80.],I),(f'spacer{y:g}','3713',[-48.,y,-80.],M.orient('+y','+z','+x')),
               (f'short-spacer{y:g}','32123a',[-54.,y,-80.],M.orient('+y','+z','+x'))])
cases.extend([
 ('near32526','32526',[-88.,-16.,-80.],M.orient('+z','+x')),
 ('far32526','32526',[-96.,-16.,-80.],M.orient('-z','-x')),
 ('near2780','2780',[-84.,16.,-72.],I),
 ('far6558','6558',[-88.,16.,-88.],I),
 ('near6536','6536',[-80.,24.,-72.],Q),
 ('far6536','6536',[-80.,24.,-88.],Q)])
old=[body(*a)for a in cases]+fix
def obs(opening,angle):
 n={};a=[]
 for p in C.state_parts({arm:(opening if arm=='B' else M.OPEN_S,angle if arm=='B' else 50.)for arm in M.ARMS},True):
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

QY=M.orient('+y','+z','+x')
S=(0.,M.OPEN_S)
ZROOT=(-160.,-128.)
PORT_X=-32.
short=body('32524-root-local','32524',[-32.,40.,-144.])
long=body('32524-bridge-to-old-Z112','32524',[-32.,40.,-136.])
assert np.allclose(short[3],[-35.6,36.,-171.6]) and np.allclose(short[4],[-28.4,44.,-116.4])
def select(bg,n):
 return next(x for x in bg if x[0]==n)
def dvec(a,b):
 return np.maximum(np.maximum(b[3]-a[4],a[3]-b[4]),0.)
def with_pose(o,a=0):
 return F+[q[0] for q in obs(o,a)]+old
def assert_nom(collection,names):
 assert [v['other'] for v in collection]==names,collection
def witness_x(a,b,x):
 def q(o):return o[0],o[1],o[2][:,:,[1,0,2]],o[3][[1,0,2]],o[4][[1,0,2]]
 r=pressure(q(a),q(b),x)
 if r['witness_mm'] is not None:
  y,x,z=r['witness_mm'];r['witness_mm']=[x,y,z]
 return r

local=[];signed=[]
for opening in S:
 bg=with_pose(opening)
 B50=select(bg,'B50');B52=select(bg,'B52')
 assert B50[1]=='64179.dat' and np.isclose(B50[4][1],28.) and B52[1]=='32278.dat'
 assert np.allclose([B52[3][1],B52[4][1]],[28.,36.])
 # The last excluded original transverse shaft stays well outside all tested
 # additions: its actual Z in the prior frozen source is [-92.8,-69].
 assert max(long[4][2],short[4][2]) < -92.8
 bore=[]
 for z in ZROOT:
  seated=body('32062','32062',[PORT_X,36.,z],QY)
  over=body('32062','32062',[PORT_X,35.95,z],QY)
  assert np.isclose(seated[3][1],28.) and not hit(seated,bg)
  hard=hit(over,bg);assert_nom(hard,['B50'])
  pad=pressure(seated,B50,28.);assert pad['area_mm2']>1.
  bray=ray_cross(B50[2],np.array([-32.,29.,z]),np.array([0.,-1.,0.]))
  assert np.allclose(bray,[1.4,2.6,7.4,8.6])
  # A pulled square key may be geometrically removable, but no inner or outer
  # flange on the real 3705 can stop withdrawal. Do not equate samples to CCD.
  key_steps=np.arange(44.,68.25,.25)
  for y in key_steps:
   assert not hit(body('local stock 4L gauge','3705',[PORT_X,float(y),z],QY),bg+[short])
  bolt={}
  for part,y in (('2780',36.),('32054',40.),('6558',40.)):
   g=body(part,part,[PORT_X,y,z],QY)
   v=hit(g,bg+[short]);assert v
   bolt[part]=dict(Y_span_mm=[g[3][1],g[4][1]],true_hits=v)
  bore.append(dict(port=[PORT_X,32.,z],B52_Y_passage_mm=[28.,36.],original_64179_normal_ray_from_Y29_to_minus_Y_world_intersections_mm=[29.-a for a in bray],
                   face_at_Y28=pad,target_32062_seated_at_Y36_no_strict_crossing=True,overtravel_minus_Y_0p05=hard,
                   key_3705_reversible_samples=dict(axis=[0,1,0],center_Y_mm=[44.,68.],stride_mm=.25,count=len(key_steps),
                   outward_suggested_local_geometric_test_only=True,positive_outward_retention_proved=False,no_approach_from_inner_side_of_B50=True),
                   one_clock_stock_snap_pin_nominal_geometry_only=bolt))
 swept=[a for a in bg if gap(short[3],short[4]+[0.,24.,0.],a)<1e-8]
 assert {a[0]for a in swept}=={'B52','B53','B54','B55','B56'}
 assert all(a[4][1]<=36.+1e-8 for a in swept)
 assert not hit(short,bg)
 # The swept broad-phase solids can meet the candidate only at Y36; protected
 # against between-sample collisions by the strict inequality for every Y>40.
 pad=pressure(short,B52,36.);assert pad['area_mm2']>100.
 terminal={}
 for n in ('B40','B42','wall-three-layer-pin-24','outer-frame','rail-24','rail--24','shoe-24','shoe--24'):
  q=select(bg,n);v=dvec(short,q)
  assert np.linalg.norm(v)>0.
  terminal[n]=dict(part=q[1],axiswise_bounding_separation_mm=v.tolist(),gap_lower_bound_mm=float(np.linalg.norm(v)))
 assert np.isclose(terminal['B40']['gap_lower_bound_mm'],.8)
 oldwall=[]
 for y,n in ((32.,'B41'),(40.,'B42'),(48.,'B43'),(56.,'B1')):
  g=body('32062 old X access probe','32062',[-28.,y,-112.])
  h=hit(g,bg);assert_nom(h,[n])
  oldwall.append(dict(original_X_port_YZ=[y,-112.],gauge_center=[-28.,y,-112.],hits=h))
 previous=None
 for d0 in np.arange(0.,24.25,.25):
  d=float(d0);b=body('extended-32524','32524',[-32.,64.-d,-136.])
  h=hit(b,bg)
  if h:break
  previous=d
 assert previous==.25 and d==.5;assert_nom(h,['B40'])
 finish=hit(long,bg);assert_nom(finish,['B40','B42'])
 local.append(dict(B_open_native_LDU=opening,ports=bore,terminal_Y36_real_bearing=pad,
                   local_32524_centers_for_removal_Y_mm=[40.,64.],approach_from_plus_Y_originals_continuously_SEPARATED_for_Y_center_greater_than_40=True,
                   local_swept_AABB_candidates_only_at_terminal_Y36=[x[0]for x in swept],
                   positive_gaps_before_fixed_or_working_shoes=terminal,old_B40_X_hole_click_gauges=oldwall,
                   attempted_longer_reindex=dict(bridge_centroid_Z_mm=-136.,retains_both_B52_axes=True,
                   terminal_center_Y_mm=40.,approach_start_center_Y_mm=64.,
                   last_clear_sample_movement_mm=previous,first_strict_sample_movement_mm=d,sample_stride_mm=.25,
                   first_hit=h,final_obstructions=finish)))
 B100=select(bg,'B100')
 for sho in ('shoe--24','shoe-24'):
  s=select(bg,sho);pr=witness_x(B100,s,-36.);assert 11.5<pr['area_mm2']<11.6
  for roll in (-.1,0.,.1):
   state=obs(opening,roll)
   v=hit(s,[p for p,_ in state if p[0]=='B100'])
   chosen=(roll<0 and sho=='shoe--24')or(roll>0 and sho=='shoe-24')
   assert bool(v)==chosen
   assert not hit(short,[x for x,_ in state])
   signed.append(dict(B_open_native_LDU=opening,B_roll_displacement_deg=roll,old_shoe=sho,
                      B100_true_face_at_X_minus36=pr,zero_pose_shoe_Y_bounds_mm=[s[3][1],s[4][1]],strict_hit=v,
                      new_short_carrier_not_in_this_force_chain=True))

# Continuous isolation of the parked local beam from the original arm motion.
# In the native B frame the axial direction is Z. Axial rotation preserves Z
# and perpendicular norm; the same bounds rotate to the other arm families.
ref0={g[0]:g for g,_ in obs(0.,0.)}
ref1={g[0]:g for g,_ in obs(M.OPEN_S,0.)}
i_bodies=set(range(96,167))|{87,88}
assert {int(g[0][1:]) for g,h in obs(0.,0.) if h}==i_bodies
move_translation={87,88,154,155,156,157,162}
move_pivot={120,128,*range(136,154),159,161}
move_angled={158,160}
piv_z=(M.PIVOT_X+M.MODULE_DX)*.4
piv_y=M.JAW_Y*.4
joint=(abs(M.JOINT_X-M.PIVOT_X))*.4
cl=(M.CROSS_CLOSED_X+M.MODULE_DX)*.4
shaft_s=M.OPEN_S*.4
delta_beta=M.jaw_beta(M.OPEN_S)-M.jaw_beta(0.)
assert 0.<delta_beta<.4 # monotonic branch of frozen jaw_beta
tube={}
for i in sorted(i_bodies):
 g=ref0['B'+str(i)]; p=g[2].reshape(-1,3)
 zlo,zhi=g[3][2],g[4][2]
 rho=float(np.linalg.norm(p[:,:2],axis=1).max())
 if i in move_translation:
  zhi+=shaft_s
 elif i in move_pivot:
  sign=1. if p[:,1].mean()>0 else -1.
  r=np.linalg.norm(p[:,1:]-[sign*piv_y,piv_z],axis=1).max()
  d=2.*r*np.sin(delta_beta/2.)
  zlo-=d;zhi+=d;rho+=d
 elif i in move_angled:
  # Real center at the mean of rotating pivot point and sliding crosshead;
  # local 5L link mesh is enclosed by its true centroid-origin radius.
  r=.4*np.linalg.norm(C.mesh('32316.dat'),axis=2).max()
  zlo=.5*(piv_z-joint+cl)-r
  zhi=.5*(piv_z+joint+cl+shaft_s)+r
  rho=np.hypot(8.,.5*(piv_y+joint))+r
 g1=ref1['B'+str(i)]
 assert g1[3][2]>=zlo-1e-7 and g1[4][2]<=zhi+1e-7 and np.linalg.norm(g1[2][...,:2],axis=2).max()<=rho+1e-7,i
 tube[str(i)]=[float(zlo),float(zhi),float(rho)]
# Simpler direct alternative to axial separation: a tube of radius r has
# X >= -r; the local beam has X <= -28.4 (and all tested keys lie inside).
Xgap=min(max(a-short[4][2],short[3][2]-b,28.4-r)for a,b,r in tube.values())
RLgap=min(-short[4][2]-r for a,b,r in tube.values())
Fgap=min(-b-short[4][2] for a,b,r in tube.values())
assert Xgap>0 and RLgap>0 and Fgap>0
# The servo-only rows do not roll. Frozen source moves in the canonical XY
# plane; their perpendicular side coordinates remain fixed for whole stroke.
servo=[86,89,90,91,92,93,94,95]
working_servo_separation={}
for arm,axis in (('B',0),('F',0),('R',2),('L',2)):
 edge=short[4][axis]
 gmin=[]
 for j in servo:
  t=ref0[arm+str(j)];u=ref1[arm+str(j)]
  assert np.isclose(t[3][axis],u[3][axis])
  gmin.append(t[3][axis]-edge)
 assert min(gmin)>0
 working_servo_separation[arm]=float(min(gmin))
out=dict(status='HOLD: TWO REAL SHALLOW B52 PORTS AND ONE LOCAL PLACEABLE 32524; NO POSITIVE HOLD OR CONNECTION TO THE EXISTING DUAL-SIGN WORK STOPS',
 scope='Rigid native millimetres X/Y/Z (Y down), original high tray; states for quoted rigid assembly and signed hits: B0, R/L/F fully open +50, original folded-work bracket retained. No hardware, load, fit tolerance, guarding or operating permit.',
 local_short_stock_32524_true_nominal_origin=[-32.,40.,-144.],
 latest_transverse_shaft_kept_no_mesh_check_here='Prior source native 24316 global Z [-92.8,-69] stays completely apart from new shell or gauges behind Z=-108.4. No rerun / changed axial variant.',
 ports_and_assembly=local,original_bilateral_work_stops=signed,
 separate_continuous_moving_arm_bound=dict(method='Radial tubes about each old work axis, using the native vertices; pivot-chord upper, direct axial slider, or exact real link bounding radius about the source center.',
   local_carrier_or_y_key_versus_all_B_roll_and_jaw_lower_mm=Xgap,
   local_carrier_or_y_key_versus_all_R_L_roll_and_jaw_lower_mm=RLgap,
   local_carrier_or_y_key_versus_all_F_roll_and_jaw_lower_mm=Fgap,
   isolated_servo_plane_bound_mm=working_servo_separation,
   adjacent_static_positions_and_high_tray_scope='Pass only for the short carrier, not the rejected forward reindex or a hypothetical new torque link; no parked hardware inspection at other tray poses.',
   native_B_rotor_bounds_Zlow_Zhigh_Rmax_mm=tube),
 mechanical_return=dict(B100_lateral_normal_from_either_original_shoe=[1,0,0],
   opposite_torque_signs_because_B100_contact_Y_bands_mm=[[-27.6,-20.4],[20.4,27.6]],
   two_new_root_axes_force_positions_on_a_Z_parallel_line=True,
   pure_Mz_of_two_point_reactions_about_that_line_zero=True,
   needed='Another independent torque interface: opposite-Y hold at the attachment plus an off-X pressure patch, or a non-collinear captured station. Present pad compression is only +Y; the plain shafts can be withdrawn +Y. Neither old B0 impact transfers through the new bracket.',
   conditional_ideal_pure_Mz_min_total_Y_tension_N_per_Nmm=1./3.6,
   math_scope='Conditional model only: two pin tensions act on X=-32, distributed compression patch has |X+32|<=3.6 and net Y force is zero; no component strength, stiffness or shaft load assigned.'),
 conclusion='The exact same-row reach to Z=-112 collides with two original parts. The nearest local workable 32524 ends at Z=-116.4 before the wall and does not structurally close either working sign. No safe assembled withdrawal/retention claim; a different non-collinear/positively captured interface is needed.')
print(json.dumps(out,indent=2,allow_nan=False))
