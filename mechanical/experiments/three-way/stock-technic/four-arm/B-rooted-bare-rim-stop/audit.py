"""B existing spare X hole and bare 42610 radial stop: all-phase geometric rejection."""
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
R=M.orient('+y','+z','+x')
wheel=body('bare-wheel-42610','42610',[-80.,16.,-96.],R)
bare=body('through-stock-3705','3705',[-88.,16.,-96.])
small=body('alternate-OEM-stop-pin-32054','32054',[-96.,16.,-96.])
old_root=next(t for t in old if t[0]=='far32526')
assert np.isclose(old_root[3][0],-100.) and np.isclose(old_root[4][0],-92.)
assert np.isclose(small[4][0],wheel[3][0]) and np.isclose(small[4][0],-84.)
states=[]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old+[shaft]
 geo=hit(wheel,bg)
 assert len(geo)==1 and geo[0]['other']=='far6536'
 assert not hit(bare,bg+[wheel])
 states.append(dict(B_jaw_opening_native_LDU=o,nominal_stop_hard_conflict=geo,straight_stock_axle_nominal_geometry_clear_in_known_engagements=True))
pair=[]
for d in (.85,.9):
 s=body('axle-collar-withdraw','24316',[-80.,24.,-80.8-d],SH)
 pair.append(dict(negative_Z_mm=d,head_vs_bare_42610_only=hit(s,[wheel])))
assert not pair[0]['head_vs_bare_42610_only'] and pair[1]['head_vs_bare_42610_only']
tm=C.mesh('42610.dat')*.4
r_wheel=float(np.linalg.norm(tm[:,:,:2],axis=2).max())
r_hat=float(np.linalg.norm(shaft[2][:,:,:2]-[-80.,24.],axis=2).max())
hw=float((tm[:,:,2].max()-tm[:,:,2].min())/2)
dy=24.-16.-r_wheel
assert dy>0 and r_hat>dy
dx=float(np.sqrt(r_hat*r_hat-dy*dy))
possible=[-80.-dx-hw,-80.+dx+hw]
assert np.allclose(possible,[-86.1169,-73.8831],atol=.0002)
def radial_range(poly):
 p=np.array(poly)[:,:2];q=np.roll(p,-1,axis=0);d=q-p
 ll=(d*d).sum(1)
 u=np.clip(np.divide(-(p*d).sum(1),ll,out=np.zeros_like(ll),where=ll>1e-12),0.,1.)
 g=float(np.linalg.norm(p+u[:,None]*d,axis=1).min())
 h=d[:,0]*(-p[:,1])-d[:,1]*(-p[:,0])
 ar=(p[:,0]*q[:,1]-p[:,1]*q[:,0]).sum()
 if abs(ar)>1e-9 and ((h>=-1e-12).all()or(h<=1e-12).all()):g=0.
 return g,float(np.linalg.norm(p,axis=1).max())
ringr=4.9
rays=[np.array(v)for v in [(0.733,.293,.534),(.31,.47,-.81),(-.415,.59,.44)]]
axial_ring_solid=[]
for l,r in ((-3.15,-1.25),(1.25,3.15)):
 distances=[]
 for T in tm:
  p=polygon_clip(T,2,l,False)
  if p:p=polygon_clip(p,2,r,True)
  if not p:continue
  g,h=radial_range(p)
  assert not g-1e-9<=ringr<=h+1e-9
  distances.append(min(abs(g-ringr),abs(h-ringr)))
 centre=np.array([ringr,0.,(l+r)/2])
 anchor=[len(ray_cross(tm,centre,v))%2 for v in rays]
 assert anchor==[1,1,1]
 axial_ring_solid.append(dict(native_axial_range_mm=[l,r],no_ring_boundary_intersection_in_any_clock_at_radius_mm=ringr,
  min_boundary_projection_radial_separation_mm=min(distances),three_odd_rays_from_one_true_internal_point=anchor))
p0=np.array([-90.,16.,-96.+ringr])
far_line=[float(x+p0[0])for x in ray_cross(far[2],p0,np.array([1.,0.,0.]))]
assert np.allclose(far_line,[-83.2,-76.8])
fmid=np.array([-80.,16.,-96.+ringr])
parity=[len(ray_cross(far[2],fmid,np.array(v)))%2 for v in ((1.,0.,0.),(-1.,0.,0.),(.733,.293,.534),(-.415,.59,.44))]
assert parity==[1,1,1,1]
def ax_intersect(x,branch):
 l,h=axial_ring_solid[branch]['native_axial_range_mm']
 return max(0.,min(x+h,far_line[1])-max(x+l,far_line[0]))
bound=min(ax_intersect(possible[0],1),ax_intersect(-80.,1),ax_intersect(-80.,0),ax_intersect(possible[1],0))
assert bound>.23
over=body('original-one-sided-shoulder-check','24316',[-80.,24.,-80.75],SH)
fstop=hit(over,[far]);assert fstop
out=dict(status='HOLD: THE OEM BARE RIM CAN BLOCK THE OUTER HEAD IN ISOLATION, BUT NO X POSITION OR WHEEL CLOCK ON THIS EXISTING SPARE ROOT CAN CLEAR THE FIXED 6536',
 no_added_root=None,
 scope='Only the real far32526 X-axis spare hole, unmodified original high-tray B0 and both original work shoes. Existing one-piece shaft and rails retained. No F141 work, state change or hardware.',
 fixed_existing_axis_YZ_mm=[16.,-96.],
 precise_reference_positions=dict(native_rim_center_XYZ_mm=[-80.,16.,-96.],
   stock_3705_X_span_mm=[bare[3][0],bare[4][0]],old_far32526_X_span_mm=[old_root[3][0],old_root[4][0]],
   if_32054_integral_stop_pin_shoulder_is_at_X_minus100_its_tip_X_mm=small[4][0],
   rim_X_start_mm=wheel[3][0],OEM_32054_at_nominal_rim_overlaps_its_hole_mm=0.,
   bare_3705_not_a_positively_captured_axis=True),
 on_original_axle_existing_plus_Z_hard_stop=fstop,
 isolated_opposing_stop_sampled_head_vs_rim=pair,
 original_B_open_and_closed=states,
 continuous_mount_impossibility=dict(
  native_rim_radius_mm=r_wheel,existing_head_radius_mm=r_hat,rim_axial_halfwidth_mm=hw,
  closest_possible_rim_Y_to_axle_center_mm=dy,maximum_head_X_exposure_at_that_Y_mm=dx,
  any_rim_center_X_touching_the_molded_head_must_land_in_mm=possible,
  rim_bands=axial_ring_solid,native_fixed_far_6536_interior_line_YZ_mm=fmid[1:].tolist(),
  fixed_6536_line_interval_X_mm=far_line,far_6536_internal_point_confirmations=parity,
  proof='Both native 42610 cylindrical interior bands are continuous without any crossing triangle. A rigid clock around X preserves r. For centerX<=-80 its positive band intersects the native 6536 interior line; for centerX>=-80 use the negative band. Each interval intersection length as a function of X is piecewise concave on its nonnegative segment; both endpoints of each half interval have at least the stated overlap, hence every seat able to reach the old collar interferes.',
  guaranteed_minimum_axial_overlap_along_occupied_line_mm=bound,
  limit='Only this coaxial rim position and old face; no proof for different radius parts, displaced axes or real tolerances. Manufacturing and force unmeasured.'))
out['no_added_root']=True
print(json.dumps(out,indent=2,allow_nan=False))
