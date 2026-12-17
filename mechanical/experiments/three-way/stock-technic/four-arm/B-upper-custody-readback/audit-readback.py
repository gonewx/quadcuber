"""Actual old high tray patches versus same-key geometric settlement counterexample. No machine IO."""
from hashlib import sha256
from pathlib import Path
import importlib.util,json,sys
import numpy as np
from scipy.spatial import ConvexHull
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
src=here/'SOURCE-SHA256SUMS'
for l in src.read_text().splitlines():
 h,n=l.split('  ',1)
 assert sha256((root/n).read_bytes()).hexdigest()==h,n
spec=importlib.util.spec_from_file_location('native_four_arm_original',root/'mechanical/experiments/three-way/four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
C=B.C
tray=[p for p in C.core_parts(0) if B.ROLE[p.note]=='moving']
assert len(tray)==100
def clip(v,i,k,sign):
 out=[]
 for p,q in zip(v,np.roll(v,-1,axis=0)):
  a=sign*(p[i]-k)>=0;b=sign*(q[i]-k)>=0
  if a:out.append(p)
  if a!=b:out.append(p+(q-p)*(k-p[i])/(q[i]-p[i]))
 return np.asarray(out).reshape((-1,2))
s=[]
for p in tray:
 T=C.world(p)
 for j in np.flatnonzero((abs(T[...,1]-28.)<1e-8).all(1)):
  tri=T[j][:,[0,2]];poly=tri
  for ax in (0,1):poly=clip(clip(poly,ax,-28.,1),ax,28.,-1)
  if len(poly)<3:continue
  area=abs(np.dot(poly[:,0],np.roll(poly[:,1],1))-np.dot(poly[:,1],np.roll(poly[:,0],1)))/2
  if area<=1e-8:continue
  s.append((p.note,p.name,int(j),tri,poly))
assert len(set(q[0] for q in s))==11
P=np.vstack([r[-1]for r in s]);H=ConvexHull(P)
lo,hi=P.min(0),P.max(0)
assert np.allclose(lo,[-27.6,-11.6])and np.allclose(hi,[27.6,11.6])
assert abs(-H.equations[:,-1].max()-11.6)<1e-8
def witnessed_point(q):
 hits=[]
 for note,part,j,tri,poly in s:
  try: l=np.linalg.solve((tri[1:]-tri[0]).T,np.asarray(q)-tri[0])
  except np.linalg.LinAlgError: continue
  b=[float(1-l.sum()),*l.tolist()]
  if min(b)>=-1e-10:hits.append((min(b),note,part,j,tri,b))
 assert hits
 _,note,part,j,tri,b=max(hits,key=lambda e:e[0])
 return dict(old_body=note,part=part,native_triangle=j,native_Y28_triangle_XZ_mm=tri.tolist(),
             positive_barycentric_weights=b,pinned_model_point_XYZ_mm=[q[0],28.,q[1]])
settle=.8
def deflection(x):return float(settle*(x-lo[0])/(hi[0]-lo[0]))
points=[(-26.1,-5.3),(-26.1,5.3),(-25.8,2.7),(26.1,2.7)]
witness=[]
for q in points:
 r=witnessed_point(q)
 r['relative_Y_gap_common_0p8_translation_mm']=0.
 r['relative_Y_gap_differential_mm']=deflection(q[0])
 witness.append(r)
near=np.array(points[:3]); spread=np.array([points[i]for i in(0,1,3)])
N=ConvexHull(near);Q=ConvexHull(spread)
assert N.volume>1.5 and N.equations[:,-1].max()>25.
assert Q.equations[:,-1].max()<0.
assert max(r['relative_Y_gap_differential_mm']for r in witness[:3])<.03
assert witness[3]['relative_Y_gap_differential_mm']>.77
E=P[np.abs(P[:,0]-lo[0])<1e-9]
assert len(E)==9 and np.allclose(E[:,0],lo[0]) and np.allclose([E[:,1].min(),E[:,1].max()],[-8.,8.])
key=[dict(role=p.note,part=p.name,center_XYZ_old_mm=(p.pos*.4).tolist(),
 common_translation_center_XYZ_mm=(p.pos*.4+np.array([0.,.8,0.])).tolist(),
 differential_case_key_center_XYZ_mm=(p.pos*.4).tolist())for p in B.index_parts()]
x_threshold=float(lo[0]+.1/settle*(hi[0]-lo[0]))
assert abs(x_threshold+20.7)<1e-8
out=dict(status='HOLD: TWO TRUE KEYS AND THREE NEAR READBACKS CANNOT PROVE CUSTODY',
     fixed_git_reference='0a0a0fba221b335f88fe62a96f172432de038706',
     actual_native_original_moving_count=len(tray),gravity_axis='original +Y',
     nominal=dict(cube_bottom_plane_Y_mm=28.,native_contact_bodies=sorted(set(q[0]for q in s)),
        contact_hull_XZ_mm=P[H.vertices].tolist(),contact_hull_area_not_contact_area_mm2=float(H.volume),
        geometric_gravity_projection_margin_mm=float(-H.equations[:,-1].max()),
        centered_cube_gravity_projection_XZ_mm=[0.,0.],hypothetical_normal_support_only=True),
     keys=key,
     common_vertical_motion=dict(physical_hypothesis='all support/frame/keys and cube +Y0.8; relative geometry invariant',
        old_base_plane_Y_mm=28.,moved_base_plane_Y_mm=28.8,relative_differential_at_every_X_mm=0.,
        not_an_observed_table_plane=True),
     differential_settlement=dict(physical_hypothesis='prescribe affine actual pad-face deflection with keys unchanged, held cube stays horizontal at Y28; no stiffness or on-machine measurement',
       plus_X_edge_drop_mm=settle,minus_X_edge_drop_mm=0.,center_gap_mm=deflection(0.),
       equivalent_slope_angle_deg=float(np.degrees(np.arctan(settle/(hi[0]-lo[0])))),
       ideal_zero_gap_is_collinear_X=float(lo[0]),true_left_end_contact_surface_vertices_XZ_mm=E.tolist(),
       vertical_normal_projection_miss_X_mm=float(-lo[0]),left_side_near_read_tolerance_example_only_mm=.1,
       all_true_candidate_near_point_X_no_more_than_mm=x_threshold,
       three_noncollinear_apparent_points_area_mm2=float(N.volume),three_near_actual_triangle_witnesses=witness[:3],
       three_spread_probe_example=witness[:2]+[witness[3]]),
     fail_closed_readback_criteria=[
       'Set the observation datum with the same fixed frame each time; separate common offset from differential left/right seat, and preserve actual key membership separately.',
       'Track cube bottom to the real pad face with spatially separated independent points spanning projected load, not three nearby witnesses; stated geometrical bounds alone are not load proof.',
       'Require independently verified genuine weight transfer and sustained reaction plus correct key capture before removing prior custody. Even a zero gap does not imply positive normal reaction.',
       'Empty identical keys, prior arms still holding all the load, unknown/occluded support, or either key retaining condition undecided => HOLD; retain last proven support.',
       'Current new B both-end work shaft retention remains independently HOLD; no hardware commands or field test prescribed.'])
print(json.dumps(out,indent=2,allow_nan=False))
