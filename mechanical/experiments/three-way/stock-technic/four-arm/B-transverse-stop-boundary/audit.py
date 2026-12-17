"""Terminate existing B transverse axis family, then inspect independent exterior lock-root port."""
from pathlib import Path
from hashlib import sha256
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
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
assert len(sys.argv) in (2,3),'usage: audit.py /explicit/legal/24316.dat [frozen-repo-root]'
asset=Path(sys.argv[1]).resolve()
assert sha256(asset.read_bytes()).hexdigest()=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
assert '24316.dat' not in C.files
C.files['24316.dat']=asset.read_text().splitlines()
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
far=next(q for q in old if q[0]=='far6536')
near=next(q for q in old if q[0]=='near6536')
SH=M.orient('-z','+y','+x')
shaft=body('seated-transverse-24316','24316',[-80.,24.,-80.8],SH)
def obs(opening,angle):
 n={};a=[]
 for p in C.state_parts({arm:(opening if arm=='B' else M.OPEN_S,angle if arm=='B' else 50.)for arm in M.ARMS},True):
  i=n.get(p.arm,0);n[p.arm]=i+1;w=with_bounds(p)
  a.append(((p.arm+str(i),*w[1:]),p.arm=='B' and p.head))
 assert len(a)+len(F)==979
 return a
def polygon_clip(t,i,k,keep_low=True):
 ans=[]
 for p,n in zip(t,list(t[1:])+[t[0]]):
  a=p[i]-k;b=n[i]-k
  if not keep_low:a,b=-a,-b
  if a<=0:ans.append(p)
  if a*b<0:ans.append(p+(n-p)*a/(a-b))
 return ans
def strip(t,i,k,l):
 a=[]
 for u in t:
  p=polygon_clip(u,i,k,False)
  if p:a.extend(polygon_clip(p,i,l))
 return np.asarray(a)
def orient_z(k):
 return (k[0],k[1],k[2][:,:,[0,2,1]],k[3][[0,2,1]],k[4][[0,2,1]])
def bearing(a,b,z):
 r=pressure(orient_z(a),orient_z(b),z)
 x,z,y=r['witness_mm'];r['witness_mm']=[x,y,z]
 return r
def ray_cross(t,p,v):
 a=t[:,0];u=t[:,1]-a;w=t[:,2]-a
 f=np.cross(v,w);det=(u*f).sum(1);q=p-a;g=np.cross(q,u);m=abs(det)>1e-10
 b=np.divide((q*f).sum(1),det,out=np.zeros_like(det),where=m)
 c=np.divide((v*g).sum(1),det,out=np.zeros_like(det),where=m)
 d=np.divide((w*g).sum(1),det,out=np.zeros_like(det),where=m)
 return np.unique(np.round(d[m&(b>=-1e-10)&(c>=-1e-10)&(b+c<=1.+1e-10)&(d>1e-9)],8)).tolist()
from scipy.spatial import ConvexHull
Q=M.orient('+y','-x','+z')
J=M.orient('+y','+z','+x')
carrier=body('two-real-X-root-flat-32056','32056',[-80.,16.,-96.],Q)
X0=next(p for p in old if p[0]=='return-axis8')
X1=next(p for p in old if p[0]=='far6558')
legacy_spare=next(p for p in old if p[0]=='far32526')
Yaxis=np.array([0.,1.,0.]);Zaxis=np.array([0.,0.,1.])
occ_point=np.array([-96.,8.,-80.])
hypothetical=body('not-a-free-anchor-3705','3705',[-88.,8.,-80.])
occ=[]
for u in (Yaxis,Zaxis,np.array([.37,.63,.4])):
 a=ray_cross(X0[2],occ_point,u);b=ray_cross(hypothetical[2],occ_point,u)
 assert len(a)%2==1 and len(b)%2==1
 occ.append(dict(direction=u.tolist(),original_exit_parameters=a,probe_exit_parameters=b))
t1=body('not-a-free-anchor-3705','3705',[-88.,16.,-88.])
t1_hit=hit(t1,[X1]);assert len(t1_hit)==1
assert np.allclose(far[3],[-84.,12.4,-92.]) and np.allclose(far[4],[-76.,27.6,-84.])
for i,z in ((0.,-96.),(16.,-80.)):
 assert np.allclose(np.array([-80.,16.,-96.])+Q@np.array([0.,0.,i]),[-80.,16.,z])
snap=[]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old+[shaft]
 spare=[]
 for z in (-96.,-80.):
  p=body('spare-probe-3705','3705',[-88.,16.,z])
  q=hit(p,bg+[carrier]);assert not q
  spare.append(dict(working_XYZ_axis=[-88.,16.,z],span_X_mm=[p[3][0],p[4][0]],strict_in_original_and_proposed_thin_piece=q))
 end=hit(carrier,bg)
 assert {h['other']for h in end}=={far[0],shaft[0]}
 prior=[]
 for s in np.arange(0.,32.25,.25):
  p=body('two-root-flat-feeding-minus-Z-side','32056',[-80.,16.,-128.+s],Q)
  h=hit(p,bg)
  if h:break
  prior.append(float(s))
 assert s==17. and prior[-1]==16.75 and h[0]['other']==far[0]
 snap.append(dict(B_opening_native_LDU=o,stock_true_spare_X_port_probes=spare,final_two_root_piece_strict_hits=end,
  feed_from_Z_minus128_mm_last_clear_step_mm=prior[-1],feed_first_strict_step_mm=float(s),feed_first_hit=h))
hs=shaft[2].reshape(-1,3)
r=float(np.linalg.norm(hs[:,:2]-[-80.,24.],axis=1).max())
assert 3.2<r<3.201
def reach(y):
 d=float(np.sqrt(r*r-(24-y)**2))
 return dict(capture_point_Y_mm=y,X_half_span_at_most_mm=d,from_far_rail_X_minus92_min_plus_X_reach_mm=12.-d,
  from_edge_X_minus84_min_extra_plus_X_projection_mm=4.-d)
boundary=dict(native_head_Rmax_mm=r,far6536_OEM_bbox_mm=[far[3].tolist(),far[4].tolist()],
  previously_preserved_axis_Z_segments_mm=[[-92.,-84.],[-76.,-68.]],
  positive_existing_cap_local_Z_planes_mm=[-92.8,-92.],
  axial_external_working_face_window_mm=[-97.8,-92.8],
  max_inward_Z_depth_from_a_Z_minus96_reference_mm=3.2,
  head_reach_projection=[reach(y)for y in (24.,21.6)],
  annular_previous_42610_bound_referenced=[-86.1168835139,-73.8831164861],
  warning='Necessary positive-area geometry, not machining distances. Off-axis bodies behind the local front, clearance at other surfaces and installation are not determined by the radial outline. A usable pressure face must cover material, not just touch an outer bound.')
def segment_enters_hull(t,h):
 lo,hi=0.,1.;i,j=np.unravel_index(((t[:,None,:]-t)**2).sum(2).argmax(),(3,3))
 a=t[i];d=t[j]-a;s=np.roll(h,-1,axis=0)-h
 def cross(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]
 for off,inc in zip(cross(s,a-h)-1e-8,cross(s,d)):
  if abs(inc)<1e-12:
   if off<=0:return False
  elif inc>0:lo=max(lo,-off/inc)
  else:hi=min(hi,-off/inc)
 return hi>=lo
# Separate larger-lock target. B52 rear rail remains exactly original.
outer=[]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old+[shaft]
 orig=next(p for p in bg if p[0]=='B52')
 br=next(p for p in bg if p[0]=='B50')
 assert np.isclose(orig[4][1],36.) and np.isclose(orig[3][1],28.) and np.isclose(br[4][1],28.)
 for z in (-128.,-160.):
  m=body('independent exterior gauge 32062','32062',[-32.,36.,z],J)
  b1=m[3]+[0.,8.,0.];b2=m[4]+[0.,24.,0.]
  first_stage=[p for p in bg if gap(b1,b2,p)<1e-8]
  assert [p[0]for p in first_stage]==['B52']
  assert np.isclose(b1[1],orig[4][1])
  swept=[p[0]for p in bg if gap(m[3],b2,p)<1e-8]
  assert swept==['B50','B52']
  hits=[]
  for y in np.arange(44.,35.75,-.25):
   r=body('sampled 32062 mating entry','32062',[-32.,y,z],J)
   hits+=hit(r,bg)
  assert not hits
  pts=m[2].reshape(-1,3)[:,[0,2]]
  h=pts[ConvexHull(pts).vertices]
  ta=orig[2][:,:,[0,2]];lo,hi=ta.min(1),ta.max(1)
  ca=ta[((h.min(0)<=hi+1e-8)&(lo<=h.max(0)+1e-8)).all(1)]
  area_pos=0.;deg=0
  for t in ca:
   if abs(xyarea(t))<1e-10:
    deg+=int(segment_enters_hull(t,h));continue
   p=fclip(h,t)
   if len(p)>=3:area_pos+=abs(xyarea(p))
  assert area_pos>1e-7 and deg==16
  outer.append(dict(B_opening_native_LDU=o,XZ_Y_axis_position_mm=[-32.,z],approach_from_plus_Y_mm=[60.,44.],
    approach_throughout_geometric_empty_except_B52_terminal_face=True,
    near_entry_only_samples_Y_mm=[44.,36.],entry_sample_stride_mm=.25,strict_hits_at_samples=hits,
    projected_convex_bound_overlap_area_mm2=area_pos,projected_degenerate_boundary_candidates=deg,
    status='real B52 aperture; probe seated at samples only; not positively retained, not a complete assembly path through B50',B50_touched_only_at_nominal_plane_Y_mm=28.))
out=dict(status='CLOSE THIS TRANSVERSE-AXLE VARIANT: SAME SPARE HOLES DO NOT RESCUE A DIRECT THIN BRIDGE; EXTERIOR WORK-LOCK ROOTS ARE A SEPARATE LEAD',
 scope='Original high tray, B0, R/L/F +50, native rigid polygons, two B opening snapshots. No original root or shaft moved.',
 terminates_this_root_and_cap_family=True,not_a_global_Lego_or_force_impossibility=True,
 head_reach_and_thickness=boundary,
 original_X_occupancy_and_interpretation=dict(
  old_Z_axle_holder_main_axis_XY_mm=[-80.,24.],
  X_secondary_bore_YZ_mm=[16.,-88.],secondary_old_6558_native_X_bounds_mm=[X1[3][0],X1[4][0]],
  direct_replacement_probe_strictly_hits_existing_secondary=t1_hit,
  original_Y8_Zminus80_return_23948_native_X_bounds_mm=[X0[3][0],X0[4][0]],
  proof_shared_interior_old_23948_and_hypothetical_3705=dict(XYZ=occ_point.tolist(),three_positive_odd_rays_each=occ),
  two_verified_far32526_free_X_sites_YZ_mm=[[16.,-80.],[16.,-96.]],
  far32526_old_hole_thickness_X_mm=[legacy_spare[3][0],legacy_spare[4][0]],
  old_short_cover_correction='Y8/Z-80 is occupied by the original 23948 solid, not a spare root. Lack of strict crossing of coincident 3705 faces was not a volume separation test. Its old obstruction with the working 24316 still holds.'),
 one_non_X_insertion_attempt=dict(flat='32056.dat',nominal_origin_mm=[-80.,16.,-96.],orientation=Q.tolist(),
   nominal_new_flat_cover_X_planes_mm=[carrier[3][0],carrier[4][0]],physical_gap_between_old_far_rail_inner_and_flat_mm=carrier[3][0]-legacy_spare[4][0],
   two_plain_through_3705_not_axially_captured=True,states=snap),
 independent_exterior_B52_interface=dict(lead_only_other_goal=True,spot_separation_Z_mm=32.,keep_original_B50=True,two_poses=outer,
  unwritten='No bridge, force closure, assembly or external-lock release claimed.'))
print(json.dumps(out,indent=2,allow_nan=False))
