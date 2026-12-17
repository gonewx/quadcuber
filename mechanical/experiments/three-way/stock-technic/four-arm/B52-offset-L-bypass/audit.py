"""Native CAD veto of one offset 32056 bypass from the exterior B52 root."""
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


ROT=M.orient('-x','+y','-z')
POSE=np.array([-32.,46.,-120.])
PRIOR_ARCHIVE_SHA='0a0a0fba221b335f88fe62a96f172432de038706'
def blade(center=POSE):
 return body('offset-thin-L','32056',center,ROT)
A=blade()
assert np.allclose(A[3],[-51.6,44.,-139.6]) and np.allclose(A[4],[-28.4,48.,-116.4])
ORIGIN_PORTS=[POSE+ROT@loc for loc in (np.array([0.,0.,8.]),np.array([0.,0.,16.]),np.array([16.,0.,0.]))]
assert np.allclose(ORIGIN_PORTS,[[-32.,46.,-128.],[-32.,46.,-136.],[-48.,46.,-120.]])
DIRECTIONS=[(f'{sign}{axis}',np.eye(3)[i]*(1 if sign=='+' else -1))
            for i,axis in enumerate('XYZ')for sign in '-+']
OPEN=(0.,M.OPEN_S/2.,M.OPEN_S)
states=[]
seat=pressure(A,short,44.)
assert np.isclose(seat['area_mm2'],46.4127346420)
base_obstruction=None
for s in OPEN:
 raw=with_pose(s);bg=raw+[short]
 brace=select(bg,'B85')
 hs=hit(A,bg)
 assert_nom(hs,['B85'])
 if base_obstruction is None:base_obstruction=brace
 assert np.array_equal(base_obstruction[2],brace[2])
 assert not hit(short,raw)
 key=[]
 for name,z,y in (('3705',-128.,44.),('32062',-136.,44.)):
  q=body('key:'+name,name,[-32.,y,z],QY)
  h=hit(q,bg+[A]);assert not h
  key.append(dict(stock=q[1],orientation=QY.tolist(),center_mm=[-32.,y,z],
     nominal_Y_limits_mm=[q[3][1],q[4][1]],strict_hits_model_only=h,axial_anti_withdrawal_not_proved=True))
 entries=[]
 for name,u in DIRECTIONS:
  previous=None
  for d0 in np.arange(0.,32.25,.25):
   d=float(d0);pos=POSE+u*(32.-d)
   h=hit(blade(pos),bg)
   if h:break
   previous=d
  # Prior stock 24316 stays outside these exact full translation envelopes.
  shaft_lo=np.array([-83.201,20.799,-92.8]);shaft_hi=np.array([-76.799,27.201,-69.])
  sweep_lo=A[3]+np.minimum(0.,u*32.);sweep_hi=A[4]+np.maximum(0.,u*32.)
  assert np.any(sweep_hi<shaft_lo) or np.any(shaft_hi<sweep_lo)
  assert h and previous is not None
  entries.append(dict(start_outside_along_axis=name,motion_direction=(-u).tolist(),start_pos_mm=(POSE+32*u).tolist(),
      end_pos_mm=POSE.tolist(),last_clear_sample_movement_mm=previous,first_strict_sample_movement_mm=d,
      part_origin_at_first_hit_mm=pos.tolist(),first_strict_crossing=h))
 assert [row['first_strict_sample_movement_mm']for row in entries]==[16.5,16.5,4.25,27.,25.25,1.]
 same_Y=[]
 for y,n in ((51.15,['B85']),(51.20,[])):
  trial=blade([-32.,y,-120.]);hits=hit(trial,bg);assert_nom(hits,n)
  same_Y.append(dict(center_Y_mm=y,additional_gap_to_unchanged_short_carrier_face_Y44_mm=y-46.,strict_hits=hits))
 short_to_work={}
 for n in ('B40','outer-frame','wall-three-layer-pin-24','rail-24','rail--24','shoe-24','shoe--24'):
  q=select(bg,n);g=dvec(A,q);assert np.linalg.norm(g)>0.
  short_to_work[n]=dict(part=q[1],axiswise_AABB_gap_mm=g.tolist(),nominal_lower_bound_mm=float(np.linalg.norm(g)))
 signed=[]
 for roll,chosen in ((-.1,'shoe--24'),(.1,'shoe-24')):
  t=next(q for q,h in obs(s,roll)if q[0]=='B100')
  old_h={n:hit(select(bg,n),[t])for n in ('shoe--24','shoe-24')}
  assert [n for n,x in old_h.items()if x]==[chosen]
  signed.append(dict(roll_deg=roll,strict_original_shoe_contacts=old_h,
   new_bypass_part_not_coupled_to_this_load_even_if_float=True))
 states.append(dict(B_open_native_LDU=s,B0_poses_old_RLF_full_open_plus50=True,nominal_bad_final_hits=hs,
   axle_gauges=key,straight_approaches_0p25_mm_grid=entries,B85_y_clipping_step=same_Y,
   distances_from_proposed_32056_to_old_work_return=short_to_work,old_signed_contacts=signed))

# Analyst-selected line away from triangulated edge seams. Exact pairs of
# shell intersections define line segments of material by odd-even parity.
# Intervals [Llo+y,Lhi+y] and [Blo,Bhi] overlap iff
# y is in (Blo-Lhi,Bhi-Llo). Their shared interior gives a negative witness
# at EVERY plate center in the reported interval, not just at the samples.
xz=np.array([-43.937,-116.447]);v=np.array([0.,1.,0.])
def ray_y(q,y):
 return [a+y for a in ray_cross(q[2],np.array([xz[0],y,xz[1]]),v)]
th=ray_y(blade([-32.,0.,-120.]),-10.)
all_brace_y=ray_y(base_obstruction,0.)
assert len(all_brace_y)==6 and len(all_brace_y)%2==0
bb=all_brace_y[-2:]
assert np.allclose(th,[-2.,2.]) and np.allclose(bb,[47.8467,49.16475],atol=1e-7,rtol=0.)
qa,qb=bb[0]-th[1],bb[1]-th[0]
assert qa<46. and qb>51.15
for y in (46.,51.15):
 line_a,line_b=th[0]+y,th[1]+y
 w=np.array([xz[0],.5*(max(bb[0],line_a)+min(bb[1],line_b)),xz[1]])
 b=blade([-32.,y,-120.])
 for d in (np.array([.83,.41,.35]),np.array([-.83,.41,.35]),np.array([.19,-.71,.61])):
  assert len(ray_cross(b[2],w,d))%2==1 and len(ray_cross(base_obstruction[2],w,d))%2==1
out=dict(status='HOLD: REAL B52 ROOT FRAGMENT ONLY; SINGLE OFFSET 32056 CANNOT SEAT, REACH THE OLD TWO STOP SHOES, OR PROVIDE POSITIVE RETENTION',
 units='native X/Y/Z millimetres; +Y down; rigid unloaded polygons',
 source_collection_reference=PRIOR_ARCHIVE_SHA,
 original_assembly_and_high_tray_changed=False,only_one_part_variant_attempted='native 32056, flat along XZ, pins parallel Y; not another 32524 straight extension',
 frozen_original_root_carrier=[-32.,40.,-144.],carrier_original_B52_port_Z_mm=[-160.,-128.],
 plate_native_orientation=ROT.tolist(),plate_placement_origin=POSE.tolist(),
 origins_for_two_key_gauges_and_one_outboard_OEM_hole_mm=[p.tolist() for p in ORIGIN_PORTS],
 hypothetical_Y44_interface=seat,approach_or_retreat_at_fixed_same_orientation_states=states,
 continuous_collision_over_raised_plane_center_Y_interval=dict(world_line_XZ_mm=xz.tolist(),
  plate_material_intersection_at_local_center_Y0_mm=th,old_B85_material_Y_mm=bb,all_old_B85_Y_shell_intersections_mm=all_brace_y,
  strict_intersecting_parameter_interval_open_mm=[qa,qb],certified_closed_subset_mm=[46.,51.15],
  explanation='The real stock plate and original brace share interior on a fixed line throughout this interval. Listed bracket is an exact line witness for the native polygons, not machine tolerance or the global first collision.'),
 frame_change_boundary=dict(first_clear_y_sample_on_this_local_frame_z_line_mm=51.20,
  old_short_root_upper_seat_Y_mm=44.,at_clear_sample_lift_off_the_root_pad_mm=5.20,
  old_side_sag_member_kept='B85 original 32524',outboard_32056_truth='A real Y bore, not a rooted torque support',
  new_part_Z_extent_limit_toward_work_mm=-116.4,closest_two_true_stop_shoe_Z_outer_edge_mm=-75.6,
  minimum_axial_separation_in_this_folded_geometry_mm=40.8,
  necessary_for_other_architecture='A rigid offset return must preserve B85 and provide at least an independent captured station or hard opposed Y reaction; it must separately connect from that outboard Y layer across the real height/axial gaps to the two existing shoe load paths. The bare stock keys and one-sided pad do not do so.'),
 conclusion='Reject this mounted end shape independent of all six approach tests. Raising a rendering, relying on friction or removing the brace is not a functional workaround. The prior bare B52 root fragment is unchanged; neither original shoe sign uses the candidate. No physical operation, stock-fit, or new bracket approval.')
print(json.dumps(out,indent=2,allow_nan=False))
