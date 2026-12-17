"""B transverse lock axle: existing opposite face and no near-tip capture."""
from pathlib import Path
from hashlib import sha256
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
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
assert len(sys.argv)==6, "usage: audit.py frozen-repo centroid-stock-dir 55013.dat axlehol3.dat 24316.dat"
asset=Path(sys.argv[5]).resolve()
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
def orient(k):return (k[0],k[1],k[2][:,:,[0,2,1]],k[3][[0,2,1]],k[4][[0,2,1]])
def press(a,b,z):
 v=pressure(orient(a),orient(b),z)
 x,z,y=v['witness_mm'];v['witness_mm']=[x,y,z]
 return v
far_face=press(shaft,far,-92.)
ALT=M.orient('+z','+y','-x')
flip=body('counterfactual reversed 24316','24316',[-80.,24.,-79.2],ALT)
near_face=press(flip,near,-68.)
assert abs(far_face['area_mm2']-18.4192560687368)<1e-8 and abs(near_face['area_mm2']-far_face['area_mm2'])<1e-8
flip_hits=hit(flip,[far,near])
flip_move=hit(body('counterfactual reversed 24316 -0.05','24316',[-80.,24.,-79.25],ALT),[near])
assert len(flip_move)==1 and flip_move[0]['other']==near[0]
def count(tri,p,v):
 a=tri[:,0];u=tri[:,1]-a;w=tri[:,2]-a
 hv=np.cross(v,w);den=(u*hv).sum(1);m=abs(den)>1e-10
 a0=p-a;g0=np.cross(a0,u)
 b=np.divide((a0*hv).sum(1),den,out=np.zeros_like(den),where=m)
 c=np.divide((v*g0).sum(1),den,out=np.zeros_like(den),where=m)
 t=np.divide((w*g0).sum(1),den,out=np.zeros_like(den),where=m)
 return len(np.unique(np.round(t[m&(b>=-1e-10)&(c>=-1e-10)&(b+c<=1.+1e-10)&(t>1e-9)],8)))
tri=shaft[2];slab=-76.
cut=tri[tri[:,:,2].max(1)>slab+1e-8]
N=np.cross(cut[:,1]-cut[:,0],cut[:,2]-cut[:,0])
usable=np.abs(N[:,2])>1e-8
assert len(cut)==104 and usable.sum()==72
rays=np.asarray([[.7133,.2139,.4965],[.371,.571,-.691],[-.73,.53,.37]])
near_out=[]
for t,n in zip(cut[usable],N[usable]):
 v=n/np.linalg.norm(n);p=t.mean(0)
 plus=tuple(count(tri,p+.0001*v,r)%2 for r in rays)
 minus=tuple(count(tri,p-.0001*v,r)%2 for r in rays)
 assert (plus,minus)in (((1,1,1),(0,0,0)),((0,0,0),(1,1,1)))
 near_out.append(float(v[2] if plus==(0,0,0) else -v[2]))
assert min(near_out)>0.
side=next(t for t in old if t[0]=='near2780')
yr=float(cut[:,:,1].min()); ys=yr-side[4][1]
assert abs(yr-21.6)<1e-8 and abs(ys-2.4796)<1e-8
drift=[]
for d in (0.,2.,5.,7.):
 l,r=-92.-d,-69.-d
 def overlap(a,b):return round(max(0.,min(b,r)-max(a,l)),8)
 drift.append(dict(negative_Z_travel_mm=d,shaft_shank_Z_mm=[l,r],sleeve_Z_overlap_mm=[overlap(-92.,-84.),overlap(-76.,-68.)]))
assert [r['sleeve_Z_overlap_mm']for r in drift]==[[8.,7.],[8.,5.],[8.,2.],[8.,0.]]
stock=Path(sys.argv[2])
assets={
 '87083':(stock/'87083.dat','8f6daea84fa87a632e7c996a92bf08926aa70056f89c4d0b674b8e798098dab4'),
 '15462':(stock/'15462.dat','9c3f45c66ed94b70b7a308a24c22e3d79ce0da0d8d3451a05dbc01485c853edd'),
 '32209':(stock/'32209.dat','aa776db17a7dd6c0bc154cd6329c8662a1b3c3519905258d5eb6c32e079b90de'),
 '55013':(Path(sys.argv[3]),'33df6317275cd8d01e333ff9d727f8741d7f59fe877d0098b8f688edda8d8ee6'),
 'axlehol3':(Path(sys.argv[4]),'81caa1e48cb356fd74575f2a37a4422d75cafb930fae19182783f48381e48d2f'),
 'axleho10':(stock/'axleho10.dat','57347651b39b4b4bd3059167a38c84876ee32a0abaae31e6936ae4aaf9a2eccd'),
 'axleho12':(stock/'axleho12.dat','f6f21441d872a114c06992b59d3f95974265220041db16ed418ce75643e46106')}
for name,(path,digest) in assets.items():
 assert sha256(path.read_bytes()).hexdigest()==digest,name
 key=name+'.dat';assert key not in C.files
 C.files[key]=path.read_text().splitlines()
screen=[]
for no in ('24316','87083','15462','32209','55013'):
 p=C.mesh(no+'.dat').reshape(-1,3)*.4;r=np.linalg.norm(p[:,1:],axis=1)
 xx=np.unique(p[r>2.6,0].round(8));assert len(xx)==2 and np.isclose(xx[1]-xx[0],.8)
 screen.append(dict(native_part=no,native_axial_length_mm=float(p[:,0].max()-p[:,0].min()),
  radius_gt_2p6_mm_vertices_native_axis_interval_mm=xx.tolist(),largest_radius_mm=float(r.max()),
  two_like_outer_flange_faces_spaced_24_29mm=False))
datum=[-80.,24.,-76.8]
test=body('87083-only-retaining-far-shoulder','87083',datum,SH)
assert np.isclose(test[4][2],-61.) and np.isclose(test[3][2],-92.8)
xyzlo=np.array([-83.2,20.8,-68.]);xyzhi=np.array([-76.8,27.2,-63.])
checks=[]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old
 u=[p for p in bg if gap(xyzlo,xyzhi,p)<1e-8]
 assert [p[0]for p in u]==[near[0]] and u[0][4][2]==-68.
 th=hit(test,bg);assert not th
 checks.append(dict(B_opening_native_LDU=o,near_ideal_shoulder_AABB_mm=[xyzlo.tolist(),xyzhi.tolist()],
  old_AABB_overlap_sole_boundary=near[0],seating_87083_static_hits=th))
out=dict(status='HOLD: OPPOSING HOUSING FACES EXIST; WORKING SHAFT HAS NO SECOND SHOULDER OR NEAR-TIP UNDERCUT',
 scope='Existing B0 high tray, R/L/F at +50, B open and closed empty snapshots; same far shoulder. No replacement, drive, assembly, or device action.',
 axis='native Z mm; negative withdraws',
 existing_sleeve_Z_intervals_mm=[[-92.,-84.],[-76.,-68.]],existing_far_shoulder_Z_minus92=far_face,
 independent_near_face_Z_minus68_collar_flip=dict(pressure=near_face,negative_Z_0p05_strict_hit=flip_move,
  expected_nominal_key_fit_hits=flip_hits,far_shoulder_no_longer_present=True,not_a_combination=True),
 retained_original_shank_engagement=drift,two_opposing_like_shoulder_spacing_required_mm=[24.,29.],
 opposite_shoulder_inward_face_allowed_Z_mm=[-68.,-63.],
 native_near_tip_side_latch_negative=dict(slab_Z_ge_mm=slab,zero_Z_normal_count=len(cut)-int(usable.sum()),
  tilted_or_end_faces_checked=int(usable.sum()),min_positive_Z_outward_normal=min(near_out),
  orientation_check='All 72 tilted/end faces checked by three independent odd/even rays on each side. A fixed-phase -Z withdrawal can only remove solid from each constant-XY ray in the Z>=-76 band. A stationary initially disjoint stop in that band cannot catch the undecorated tail.',
  old_X_cross_port_center_Y_mm=16.,old_pin_nearest_Y_mm=side[4][1],terminal_shank_min_Y_mm=yr,old_pin_Y_gap_mm=ys,
  not_a_theorem_for_other_slabs_or_a_shaft_with_a_real_undercut=True),
 traceable_limited_stock_shaft_screen=screen,
 one_longer_pose_same_far_shoulder_87083=dict(center_XYZ_mm=datum,Z_bounds_mm=[test[3][2],test[4][2]],no_second_shoulder=True),
 open_closed_cavity_checks=checks,
 notes=['Only listed parts checked, not entire OEM catalog. Body envelope and mutual exclusion tests do not establish combined rigid assembly.',
  'No second cap, no removal of existing support, no snap/friction credited, no actual force.'])
print(json.dumps(out,indent=2,allow_nan=False))
