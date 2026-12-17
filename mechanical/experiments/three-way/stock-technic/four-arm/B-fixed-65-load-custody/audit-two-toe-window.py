"""Real toe pressure faces and clear space against only the native unaltered high tray."""
from hashlib import sha256
from pathlib import Path
import importlib.util,json,sys
import numpy as np
from scipy.spatial import ConvexHull
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
manifest=here/'TRAY-SOURCE-SHA256SUMS'
for l in manifest.read_text().splitlines():
 h,p=l.split('  ',1); assert sha256((root/p).read_bytes()).hexdigest()==h,p
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
spec=importlib.util.spec_from_file_location('original_high_tray',root/'mechanical/experiments/three-way/four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C
T=[p for p in C.core_parts(0)if B.ROLE[p.note]=='moving']
assert len(T)==100
R=next(p.rot for p in T if p.note=='seat_deck_0')
mesh=[(p.note,p.name,C.world(p))for p in T]
bbox=[(n,k,t.min((0,1)),t.max((0,1)))for n,k,t in mesh]
def gap(lo,hi):
 best=sorted((float(np.linalg.norm(np.maximum(np.maximum(a-hi,lo-b),0.))),i,k)for i,k,a,b in bbox)
 return dict(min_nominal_mm=best[0][0],nearest_body_roles=[dict(role=i,part=k)for d,i,k in best if d-best[0][0]<1e-8])
def margin(hull,pt):
 return float(-max(hull.equations[:,:2]@np.asarray(pt)+hull.equations[:,2]))
points=[]
results=[]
for sg in (-1,1):
 z=sg*15.8
 a=B.native('32523.dat',[0.,32.,z],R,'candidate-real-toe-without-ground-or-stem')
 g=C.world(a);lo=g.min((0,1));hi=g.max((0,1))
 iy=np.flatnonzero((abs(g[...,1]-28.)<=1e-9).all(1))
 assert len(iy)>0
 top=g[iy]; P=top[:,:,[0,2]].reshape((-1,2));points.append(P)
 contact=[]
 for x in (-.1,0.,.1):
  p=np.array([x,sg*12.5]); v=[]
  for t,Tp in zip(iy,top):
   T2=Tp[:,[0,2]]
   try:uv=np.linalg.solve((T2[1:]-T2[0]).T,p-T2[0])
   except np.linalg.LinAlgError:continue
   bc=[float(1-uv.sum()),*uv]
   if min(bc)>=-1e-10:v.append((min(bc),int(t),bc,Tp))
  assert v
  _,i,bc,t=max(v,key=lambda q:q[0])
  contact.append(dict(point_XYZ_at_top_Y28=[x,28.,sg*12.5],native_triangle=i,
    triangle_XYZ_at_top_Y28=t.tolist(),barycentric_weights=bc))
 y_sweep=gap(lo-[0,16.,0],hi)
 outward=np.array([0.,0.,sg*16.])
 z_sweep=gap(lo+np.minimum(0,outward),hi+np.maximum(0,outward))
 assert abs(y_sweep['min_nominal_mm']-.6)<1e-8 and abs(z_sweep['min_nominal_mm']-.6)<1e-8
 end_box=[(lo+outward).tolist(),(hi+outward).tolist()]
 assert abs(min(abs(end_box[0][2]),abs(end_box[1][2]))-28.-.2)<1e-9
 h0=ConvexHull(P)
 assert max(margin(h0,[0.,x])for x in (0.,8.))<0
 area3=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in top)
 results.append(dict(native_toe='32523.dat',toe_center_Z_mm=z,top_pressure_surface_sum_area_mm2=area3,
   overall_width_along_Z_mm=float(hi[2]-lo[2]),toe_bbox_at_landing=[lo.tolist(),hi.tolist()],true_native_top_points=contact,
   solo_toe_signed_margin_for_Z0_and_Z8_mm=[margin(h0,[0.,k])for k in(0.,8.)],
   toe_only_vertical_Y12_to_Y28_continuous_aabb_lower_bound=y_sweep,
   toe_only_post_receipt_outward_Z16_continuous_aabb_lower_bound=z_sweep,
   toe_only_outward_end_bbox=end_box))
P=np.vstack(points);h=ConvexHull(P)
m0,m8=[margin(h,[0.,x])for x in(0.,8.)]
assert abs(m0-11.6)<1e-8 and abs(m8-11.4)<1e-8
print(json.dumps(dict(status='TWO REAL PRESSURE PATCH WINDOWS CLEAR OLD TRAY ONLY; NO AVAILABLE GUIDE OR PHYSICAL HANDOFF PROOF',
    original_snapshot='0a0a0fba221b335f88fe62a96f172432de038706',
    source_manifest_SHA256=sha256(manifest.read_bytes()).hexdigest(),
    original_tray_only=True,unchanged_original_tray_moving_body_count=100,
    CAD_context='no rotation of ideal cube; +Y down; only loading path after first vertical segment',
    prescribed_cube_body_diagonal_shoe_contact_plane='Y_bottom=20-Z_cube_center as Z 8->0, Y_bottom 12->20; then centered Y_bottom20->28',
    necessary_fixed_footprint_Z_flanges_mm=dict(negative=[-20.,-11.6],positive=[11.6,28.],boundary_not_fabrication_tolerance=True,
        negative_width_mm=8.4,negative_pad_width_nominal_mm=7.2,negative_total_clearance_budget_nominal_mm=1.2),
    actual_real_toe_geometry=results,ideal_joint_support_projection_margin_over_center_path_Z0_to_Z8_at_least_mm=min(m0,m8),
    diagonal_motion_no_support_from_original_tray_intended_until_Y28=True,
    scope=['no stanchion, stem, force rating, media, cube friction, arm mesh check, or actuator path designed',
       'side-only Z withdraw at seat means only tips clear original tray, not proof of access from outside the whole machine',
       'the tips would need two actually grounded independent support branches and a controlled common height; a fixed shelf cannot follow 16 mm change',
       'first vertical leg above Y_bottom12 remains outside this two-plate local check; no human releases without independent capture',
       'after pressure transfer to original tray is independently proven before any withdrawal; actual two toes not installed'],
    release='HOLD, necessary support windows only, no fixed new rails and no operation'),indent=2,allow_nan=False))
