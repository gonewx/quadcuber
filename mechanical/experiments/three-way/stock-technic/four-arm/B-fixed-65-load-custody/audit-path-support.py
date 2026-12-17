"""Original high-tray vertical support only; not a three-arm clearance rerun."""
from hashlib import sha256
from pathlib import Path
import importlib.util,json,sys
import numpy as np
from scipy.spatial import ConvexHull
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
three=Path('mechanical/experiments/three-way')
manifest=here/'TRAY-SOURCE-SHA256SUMS'
for l in manifest.read_text().splitlines():
 h,p=l.split('  ',1); assert sha256((root/p).read_bytes()).hexdigest()==h,p
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
spec=importlib.util.spec_from_file_location('original_high_tray',root/three/'four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C
tray=[(p.note,p.name,C.world(p))for p in C.core_parts(0)if B.ROLE[p.note]=='moving']
assert len(tray)==100
path=np.array([[0.,-115.,8.],[0.,-16.,8.],[0.,-8.,0.],[0.,0.,0.]])
bottom=path[:,1]+28.
def clip(T,axis,k,sign):
 q=[]
 for p,r in zip(T,np.roll(T,-1,axis=0)):
  a,b=sign*(p[axis]-k)>=0,sign*(r[axis]-k)>=0
  if a:q.append(p)
  if a!=b:q.append(p+(r-p)*((k-p[axis])/(r[axis]-p[axis])))
 return np.asarray(q).reshape((-1,3))
eps=1.e-6
# Only interior projected patch, not exact-edge friction/side restraints.
def patches(zlo,zhi):
 result=[]
 for note,part,T in tray:
  iis=np.flatnonzero((T[...,0].min(1)<28-eps)&(T[...,0].max(1)>-28+eps)&
                     (T[...,2].min(1)<zhi-eps)&(T[...,2].max(1)>zlo+eps))
  for i in iis:
   P=clip(clip(clip(clip(T[i],0,-28+eps,1),0,28-eps,-1),2,zlo+eps,1),2,zhi-eps,-1)
   if len(P)<3:continue
   f=P[:,[0,2]]
   area=abs(np.dot(f[:,0],np.roll(f[:,1],1))-np.dot(f[:,1],np.roll(f[:,0],1)))*.5
   if area>1.e-9:result.append((note,part,int(i),P,area,T[i]))
 return result
def min_y(rows):
 z=min(rows,key=lambda r:r[3][:,1].min())
 p=z[3][np.argmin(z[3][:,1])]
 return dict(part=z[1],original_role=z[0],tri_index=z[2],earliest_hard_original_height_Y_mm=float(p[1]),
   native_mesh_triangle_XYZ_mm=z[5].tolist(),clipped_point_XYZ_mm=p.tolist())
w8=patches(-20.,36.);move=patches(-28.,36.);home=patches(-28.,28.)
early=min_y(w8);auc=min_y(move);center=min_y(home)
assert early['original_role']==auc['original_role']=='z_locator_positiveZ_L'
assert abs(early['earliest_hard_original_height_Y_mm']-20.4)<1e-9
assert center['earliest_hard_original_height_Y_mm']==28.
linear_deck_gap=[float(28.-i)for i in bottom]
nonseat_gap=[float(early['earliest_hard_original_height_Y_mm']-bottom[1]),
             float(auc['earliest_hard_original_height_Y_mm']-bottom[2])]
assert min(nonseat_gap)>0.39
# Optional tighter necessary separation along the declared diagonal: its cube bottom rises
# in +Y as Zcenter decreases; for an actual projected point, Zcenter >= max(0,Zpoint-28).
candidates=[]
for p in move:
 for sg in (-1,1): # cut at the only kink of the affine score.
  q=clip(p[3],2,28.,sg)
  if len(q)<1:continue
  s=q[:,1]-20.+np.maximum(0.,q[:,2]-28.)
  j=np.argmin(s)
  candidates.append((float(s[j]),p[0],p[1],p[2],q[j].tolist()))
tight=min(candidates)
assert tight[0]>.39
at=[p for p in home if np.max(abs(p[3][:,1]-28.))<1e-8]
def hull(rows):
 z=np.vstack([p[3][:,[0,2]]for p in rows]);h=ConvexHull(z)
 return dict(support_projection_bounds_XZ_mm=[z.min(0).tolist(),z.max(0).tolist()],
    signed_interior_margin_at_center_mm=float(-max(h.equations[:,2])),contact_body_names=sorted({q[0]for q in rows}))
deck=hull([r for r in at if r[0].startswith('seat_deck_')])
middle=hull([r for r in at if r[0]=='seat_deck_0'])
all_nominal=hull(at)
assert abs(middle['signed_interior_margin_at_center_mm']-3.6)<1e-8
assert abs(deck['signed_interior_margin_at_center_mm']-11.6)<1e-8
print(json.dumps(dict(
 status='LOCAL NECESSARY SUPPORT CHECK: NO ORIGINAL TRAY CUSTODY BEFORE TERMINAL SEAT; HOLD INDEPENDENT WEIGHT TRANSFER',
 convention='Original LDraw XYZ mm with +Y down, ideal 56 mm body no rotation; original tray held in high geometric pose',
 geometry_publish_ref='0a0a0fba221b335f88fe62a96f172432de038706',
 original_high_tray_moving_parts=len(tray),original_sha_manifest=sha256(manifest.read_bytes()).hexdigest(),
 model_path=path.tolist(),cube_bottom_Y=bottom.tolist(),native_common_three_deck_y=28.,
 necessary_deck_shoulder_gap_at_path_stations_mm=linear_deck_gap,
 first_original_surface_in_offset_or_diagonal_footprint=early,
 min_original_surface_in_fixed_Z0_footprint=center,
 conservative_no_vertical_support_at_segment_endpoints_first_two_mm=nonseat_gap,
 tighter_diagonal_separation_lower_bound_and_native_footprint_witness=dict(mm=tight[0],part=tight[2],
   original_role=tight[1],triangle=tight[3],XYZ_mm=tight[4]),
 centered_on_nominal_seat_pressure_hull=all_nominal,centered_three_decks_alone=deck,centered_middle_original_32524_alone=middle,
 claim_bounds='Positive gaps rule out lending the original tray gravity support before seating within this crop. Exact border friction, B/R/L/F load, stiffness, forces and full clearance were not checked.',
 operator_risk='An independent continuous carrier/guide would have to carry the cube all the way to genuine seating and acceptance. A human is not the only theoretical carrier, but none is verified in this candidate; the clear path is not hands-free.',
 no_machine_or_controls_used=True,no_new_software_gate=True),indent=2,ensure_ascii=False,allow_nan=False))
