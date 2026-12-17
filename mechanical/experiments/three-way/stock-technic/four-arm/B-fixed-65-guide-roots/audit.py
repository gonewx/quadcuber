"""Original high fixture only, opposed native frame through bores; no guide, no arm sweep."""
from hashlib import sha256
from pathlib import Path
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for l in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
 h,p=l.split('  ',1);assert sha256((root/p).read_bytes()).hexdigest()==h,p
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
three=Path('mechanical/experiments/three-way')
spec=importlib.util.spec_from_file_location('original_four_arm',root/three/'four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C
source=root/three/'stock-technic/turntable/correction/native_check.py'
ns={};exec(compile(source.read_text(),source.name,'exec'),ns)
cross=ns['crossing']
old=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0)if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(old)==311
D=[]
for p in old:
 t=C.world(p);D.append((p.note,p.name,t,t.min((0,1)),t.max((0,1))))
def radii(T,o):
 plane=T[(T[...,1].min(1)<=o[1])&(T[...,1].max(1)>=o[1])]
 edge=plane[:,1]-plane[:,0];e2=plane[:,2]-plane[:,0];dx=o-plane[:,0]
 rr=[]
 for da in np.linspace(0,2*np.pi,721)[:-1]:
  d=np.array([np.cos(da),0.,np.sin(da)])
  p=np.cross(d,e2);det=np.einsum('ij,ij->i',edge,p)
  v=np.abs(det)>1e-10
  u=np.divide(np.einsum('ij,ij->i',dx,p),det,where=v,out=np.zeros(len(det)))
  q=np.cross(dx,edge)
  w=np.divide(q@d,det,where=v,out=np.zeros(len(det)))
  a=np.divide(np.einsum('ij,ij->i',e2,q),det,where=v,out=np.zeros(len(det)))
  h=v&(u>=-1e-8)&(w>=-1e-8)&(u+w<=1+1e-8)&(a>1e-8)
  assert np.any(h)
  rr.append(float(a[h].min()))
 return dict(min_radial_mm=min(rr),max_radial_mm=max(rr),ray_count=len(rr))
roots=[]
for z,host in [(112.,'R5 frame B26'),(-112.,'R5 frame B38')]:
 note,k,T,lo,hi=next(e for e in D if e[0]==host)
 assert k=='39790.dat' and [lo[1],hi[1]]==[100.,108.]
 c=np.array([0.,104.,z])
 rr=[dict(Y_mm=y,**radii(T,np.array([0.,y,z])))for y in (101.6,104.,106.4)]
 assert all(2.353<s['min_radial_mm']<2.355 and 2.399<s['max_radial_mm']<2.401 for s in rr)
 # Rotation matches named stock CAD blocked/clear cross axle gauge; not an installed mounting pin.
 ax=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
 gauge=C.world(B.native('4519.dat',c,ax,'unloaded vertical through gauge only'))
 g0,g1=gauge.min((0,1)),gauge.max((0,1))
 assert [g0[1],g1[1]]==[92.,116.]
 assert len(np.unique(gauge[...,1]))==2
 S=gauge[~((np.all(gauge[...,1]==g0[1],axis=1))|(np.all(gauge[...,1]==g1[1],axis=1)))]
 assert all(len(np.unique(g[:,[0,2]],axis=0))==2 for g in S)
 assert cross(gauge,T) is None
 # Full nominal approach start Y52 -> end Y104. Continuous elsewhere is pure AABB separation.
 sweep_lo=g0-[0.,52.,0.];sweep_hi=g1
 near=[]
 for n,p,_,a,b in D:
  if n==host:continue
  gap=np.maximum(np.maximum(a-sweep_hi,sweep_lo-b),0)
  near.append((float(np.linalg.norm(gap)),n,p))
 near.sort()
 assert abs(near[0][0]-26.)<1e-8
 roots.append(dict(host=host,native_part=k,through_center_XYZ_mm=c.tolist(),bore_axis='Y',
  face_Y_mm=[float(lo[1]),float(hi[1])],three_round_bore_sections=rr,
  prismatic_native_gauge='4519.dat, nominal orientation only; pressure cannot be inferred',
  gauge_seated_strict_host_intersection=False,gauge_approach_near_other_boxes=near[:3],
  opposite_host_Y_depth_parallel_same_pose_included=True))
keys=[dict(name=q.note,original_retain_in_high_pose_XYZ_mm=(q.pos*.4).tolist())for q in B.index_parts()]
print(json.dumps(dict(status='HOLD FOR COMMON CARRIER AND LOAD: ONE TRUE LOCAL ORIGINAL OPPOSITE BORE PAIR',
 source_commit='0a0a0fba221b335f88fe62a96f172432de038706',original_fixed_and_high_fixture_count=311,
 high_keys_unchanged=keys,approach_scope='−Y side (gauge centre Y52 to104 with −Y meaning from above); original fixture only; no arm, tooling or operator access verdict',
 roots=roots,span_Z_mm=224.,distance_from_each_root_to_far_side_of_its_tip_at_carry_mm=92.6,
 distance_from_upper_fixed_seat_Y100_to_toe_top_Y12_through_28_mm=[72.,88.],
 original_local_round_bore_pair_is_not_yaw_or_torque_anchor_by_itself=True,
 outside_guide_or_stem_not_designed_or_verified=True,
 candidate_32523_pair_not_proven_installed=True),indent=2,allow_nan=False))
