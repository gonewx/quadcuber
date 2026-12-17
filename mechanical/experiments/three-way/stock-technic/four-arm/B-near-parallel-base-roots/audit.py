"""Near B38 versus inboard adjacent original double-deck true roots, HOLD."""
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
def model(n,xyz,R,note):
 return with_bounds(B.native(n+'.dat',xyz,R,note))
R=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
K=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
B38,B44,B58=[next(p for p in F if p[0]==f'R5 frame {name}') for name in ('B38','B44','B58')]
work_path=three/'stock-technic/four-arm/fixed-B-cheek-stop/report.json'
work=json.loads((root/work_path).read_text())
work_stock=[with_bounds(B.native(p['part'],p['xyz'],p['rotation'],p['id'])) for p in work['new']]
assert len(work_stock)==14
def poses(f):
 n={};arms=[]
 for p in C.state_parts({a:(f*C.m.OPEN_S,0. if a=='B' else 65.) for a in C.m.ARMS},True):
  i=n.get(p.arm,0);n[p.arm]=i+1;q=with_bounds(p);arms.append((f'{p.arm}{i}',*q[1:]))
 assert len(arms)==668
 return F+arms+work_stock
def plate(n,x,y,z,note):
 return model(n,[x,y,z],K,note)
wide=[plate('11478',16.,y,-112.,note)for y,note in ((98.,'B38-top-11478'),(110.,'B38-bottom-11478'))]
near=[plate('41677',-80.,y,-48.,note)for y,note in ((106.,'B44-top-41677'),(134.,'B58-bottom-41677'))]
def approach(p,bg,allow,faces,travel=40.):
 lo,hi=p[3],p[4]+[0.,0.,travel]
 possible=[q for q in bg if gap(lo,hi,q)<1e-8]
 assert [q[0]for q in possible]==allow
 yp,proof=faces
 for q in possible:
  if proof=='below':
   assert abs(lo[1]-yp)<1e-8 and q[4][1]<=yp+1e-8
  else:
   assert abs(hi[1]-yp)<1e-8 and q[3][1]>=yp-1e-8
 return dict(straight_Z_travel_mm=travel,from_plus_Z=True,reversible_geometric_path=True,
             candidate_swept_AABB_mm=[lo.tolist(),hi.tolist()],broad_phase_boundary_parts=allow,
             separating_shared_Y_plane_mm=yp,press_same_plane_not_measured_clearance=True)
snapshots=[]
for f in (0.,.5,1.):
 bg=poses(f)
 wide_hits=[hit(l,bg)for l in wide]
 assert [r['other']for r in wide_hits[0]]==['B2','B48'] and wide_hits[1]==[]
 near_hits=[hit(l,bg)for l in near];assert near_hits==[[],[]]
 slide_w=approach(wide[1],bg,[B38[0],'B48'],(108.,'below'))
 paths=[approach(near[0],bg,[B44[0]],(108.,'above')),approach(near[1],bg,[B58[0]],(132.,'below'))]
 # Test standalone axle and the two proposed shaped plates as distinct gates.
 p=[]
 for x in [-80.,-72.]:
  rod=model('3706',[x,120.,-48.],R,'3706 paired rooted stem')
  no_plate=hit(rod,bg);shaft_hits=hit(rod,bg+near)
  assert not no_plate and [a['other']for a in shaft_hits]==[z[0]for z in near]
  p.append(dict(X=x,seated_world_bounds_mm=[rod[3].tolist(),rod[4].tolist()],
       bare_old_stack_hard_checks=no_plate,exact_native_41677_expected_axle_mate_crossing=shaft_hits))
 snapshots.append(dict(open_fraction=f,baseline_machine_parts=979,retained_work_stop_parts=14,
                  B38_upper_end_hit=wide_hits[0],B38_lower_40mm_side_approach=slide_w,
                  siblings_41677_40mm_side_approaches=paths,paired_stem_checks=p))
bg=poses(1.)
near_z112=[]
for x in range(-32,49,8):
 q=model('4519',[x,104.,-112.],R,'gauge proof only')
 near_z112.append(dict(X=x,Y=104.,Z=-112.,seat_hits=hit(q,bg)))
assert [r['X']for r in near_z112 if not r['seat_hits']]==[0,32]
root_comparison=[]
for x,z in ((-32,-104),(-32,-96),(-32,-88),(-32,-80),(-32,-72),(-80,-48),(-72,-48),(-64,-48),(-56,-48)):
 g=model('3706',[x,120.,z],R,'root diagnostic')
 possible=[p for p in bg if gap(g[3]-[0,60,0],g[4]+[0,60,0],p)<1e-8]
 root_comparison.append(dict(X=x,Y=120.,Z=z,coarse_Y_corridor_contributors=[(p[0],p[1])for p in possible],
                      seat_hits=hit(g,bg)))
assert not root_comparison[5]['seat_hits'] and not root_comparison[6]['seat_hits']
samples=[]
for s0 in np.arange(0.,40.25,.25):
 q=plate('11478',16.,98.,-72.-float(s0),'B38 top trial from +Z')
 hits=hit(q,bg)
 if hits:break
 samples.append(float(s0))
assert s0==32.5 and samples[-1]==32.25 and hits[0]['other']=='B2'
press=[pressure(wide[1],B38,108.),pressure(near[0],B44,108.),pressure(near[1],B58,132.)]
assert all(abs(p['area_mm2']-v)<1e-8 for p,v in zip(press,[67.69444301809662,26.32770802981804,26.32770802981736]))
# The candidate stem is 6L, with only bevels at physical ends: no shoulders
# between the flat plates' external planes, and neither plate is blind.
stem_local=C.mesh('3706.dat').reshape(-1,3)*.4
assert np.allclose(stem_local[:,0].min(),-23.8) and np.allclose(stem_local[:,0].max(),23.8)
assert np.all(np.linalg.norm(stem_local[:,1:],axis=1)<=2.400001)
out=dict(status='HOLD: NEAR TWO-POINT REACTION GEOMETRY FOUND; NO TRUE AXIAL RETENTION OR RETURN LINK TO THE LOCK',
 scope='Original B0 with R/L/F at +65 and original high platform and keys, three fixed open fractions. Fixed-B-cheek-stop stock reference preserved. No actual load/closures/new root rail, no continuous jaw sweep.',
 axes='original native millimetres, positive Y down; B rotation axis Z',
 old_near_B38_Y_gauge_row_Zminus112=near_z112,
 adjacent_original_base_survey=root_comparison,
 working_reference=dict(report=str(work_path),shoe_native_nominal_contact_area_mm2=work['nominalProjectedStopContact_mm2'],rotor_private_force_values_unknown=True,
    transverse_NA='Not clamped by the below plates; the work latch still needs independent positive Z rest/retention and shaft overlap.',
    candidate_transverse_axis_reference_mm=[-80.,24.,-80.],
    nearest_adjacent_probe_upper_plane_reference_mm=[-80.,108.,-48.],
    direct_distance_mm=float(np.hypot(84.,32.)),
    note='Point-to-point lower bound only, no bridging part or motion; not mapped to physical push/torque capacity.'),
 pure_Z_root_pairs=dict(B38_near_plate_axis_points_XYZ_mm=[[0.,104.,-112.],[32.,104.,-112.]],
    B38_vertical_force_lever_mm=32.,B38_ideal_equal_opposed_vertical_force_per_Nmm=1/32,
    adjacent_axis_points_XYZ_mm=[[-80.,120.,-48.],[-72.,120.,-48.]],
    adjacent_vertical_force_lever_mm=8.,adjacent_ideal_equal_opposed_vertical_force_per_Nmm=1/8,
    diagonal_mixed_pair_note='An example B39(-32,*, -88) and B44(-72,*, -48) under a vertical force couple produces |Tx|=|Tz|, not pure B torque. An independently retained third reaction or interface patch couple would have to close that component.'),
 B38_upper_report=dict(first_plus_Z_sample_HIT_after_mm=float(s0),last_without_strict_hit_on_sample_grid_mm=samples[-1],first_hits=hits,
                      boundary_not_continuous_min=True,end_hold_independent_of_approach=True),
 lower_B38_stated_contact=press[0],adjacent_upper_lower_contacts=press[1:],native_3706_shaft_end_bounds_local_axis_mm=[-23.8,23.8],snapshots=snapshots,
 final_independent_checks=['B38 closer 32-mm paired shoulders reject at stock B2 and B48 even at the final intended assembly pose.',
   'Adjacent original B44/B58 provides two same-Z holes and opposing real face patches. Native two-plate path does not require shifting the old frame. The stock 3706s have no positive Y shoulders; expected mating facet overlap at 41677 must not be relabelled a rigid assembly pass or a hard stop.',
   'Neither proximal proof provides a physical, independently anchored return to the real B working cheeks or a captured transverse Z wheel/stop axle. No automatic stage advanced.'])
print(json.dumps(out,indent=2,allow_nan=False))
