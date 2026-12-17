"""Geometric counterexamples for distinct support and B axial roll arrest decisions."""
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
from functools import cache
M=B.M
lock='mechanical/experiments/three-way/stock-technic/four-arm/fixed-B-cheek-stop/report.json'
mirror_rel='mechanical/experiments/three-way/stock-technic/four-arm/B65-X-spacer-mirror/report.json'
mfile=Path(sys.argv[2]).resolve()if len(sys.argv)>2 else root/mirror_rel
mh='332f17235cc96f1a69a32be4c24e17bc0bf15573e5f0ac827ab525858fbbd997'
assert sha256(mfile.read_bytes()).hexdigest()==mh
mir=json.loads(mfile.read_text());ref=json.loads((root/lock).read_text())
asset=three/'stock-technic/turntable/correction/ldraw'
src={'50951.dat':'8f97782a8af019882df7c439b4d6bcd703b9f1157a37e65929efc89811adf05d',
 '4-4ring7.dat':'5599c51cfd4e26ca17174bec38de75403cee7d66387d6585aa05f6aebffca40f',
 't01o0556.dat':'c783993d34a4658f4a4fdee94cff3e04e92c36403209841953017f61395420e2'}
builtin={'4-4con6.dat','4-4edge.dat','4-4cyli.dat','4-4ring8.dat'}
@cache
def mesh(n):
 key=Path(n).name.lower()
 if key in src:
  p=root/asset/key
  assert sha256(p.read_bytes()).hexdigest()==src[key]
  lines=p.read_text(encoding='utf-8-sig').splitlines()
 else:
  assert key in builtin,key
  lines=C.files[C.resolve(n)]
 out=[]
 for l in lines:
  s=l.split()
  if not s:continue
  if s[0]=='1':
   v=np.array(s[2:14],float);out.extend(mesh(s[14])@v[3:].reshape(3,3).T+v[:3])
  elif s[0]=='3':out.append(np.array(s[2:11],float).reshape(3,3))
  elif s[0]=='4':
   q=np.array(s[2:14],float).reshape(4,3);out.extend([q[[0,1,2]],q[[0,2,3]]])
 return np.asarray(out).reshape(-1,3,3)
def world(p):
 return (mesh('50951.dat')@p.rot.T+p.pos)*.4 if p.name=='50945_nominal.dat' else C.world(p)
by_arm={}
for arm in M.ARMS:
 by_arm[arm]=[p for p in C.state_parts({},True)if p.arm==arm]
assert all(len(p)==167 for p in by_arm.values())
def pick_lower(arm,offset):
 t_id,p=next((i,p)for i,p in enumerate(by_arm[arm]) if p.name=='50945_nominal.dat' and p.pos[1]>0)
 T=world(p);q0=T[:,0];b=T[:,1]-q0;c=T[:,2]-q0
 ax,lever=(0,2)if arm in 'FB'else(2,0)
 h=b[:,ax]*c[:,1]-b[:,1]*c[:,ax];J=np.flatnonzero(abs(h)>1e-10)
 U=offset-q0[J,ax];V=28.-q0[J,1]
 u=(U*c[J,1]-V*c[J,ax])/h[J];v=(V*b[J,ax]-U*b[J,1])/h[J]
 x=q0[J]+b[J]*u[:,None]+c[J]*v[:,None]
 valid=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1.+1e-8)&(abs(x[:,lever])<=28.+1e-8)
 valid_idx=np.flatnonzero(valid);assert len(valid_idx)
 ii=valid_idx[np.argmax(abs(x[valid,lever]))]
 pp=x[ii];assert np.isclose(pp[ax],offset) and np.isclose(pp[1],28.) and abs(offset)<28./3.
 return dict(arm=arm,original_arm_instance_index0=t_id,native_triangle_index0=int(J[ii]),point_mm=pp.tolist())
a=abs(pick_lower('B',0.)['point_mm'][2])
assert abs(a-27.4265031999293)<1e-8
w=np.array([0.,1.,0.])
def contact(arm,offset,N):
 p=pick_lower(arm,offset);f=-N*w
 P=np.asarray(p['point_mm']);T=np.cross(P,f)
 return dict(**p,normal_force_over_G=f.tolist(),moment_on_cube_over_G_mm=T.tolist(),opposite_reaction_about_arm_roll_axis_over_G_mm=-T[2] if arm in 'FB'else -T[0])
FB=[]
for sign in (-1,1):
 f,b=(.5+.25*sign,.5-.25*sign)
 for off_b in (0.,-.8,.8):
  B0=contact('B',off_b,b);F0=contact('F',-off_b*b/f,f)
  T=np.array(B0['moment_on_cube_over_G_mm'])+F0['moment_on_cube_over_G_mm']
  assert np.allclose(T,[sign*a/2.,0.,0.],atol=1e-8)
  objective=B0['opposite_reaction_about_arm_roll_axis_over_G_mm']
  assert np.isclose(objective,off_b*b)
  FB.append(dict(wanted_non_target_support_Mx_over_G_mm=sign*a/2.,required_B_force_over_G_in_this_two_section_model=b,
    B=B0,F=F0,net_support_moment_over_G_mm=T.tolist(),
    does_this_witness_load_B_roll=(off_b!=0.)))
RL=[]
for zsign in (-1,1):
 r,l=(.5-.25*zsign,.5+.25*zsign)
 rr,ll=contact('R',0.,r),contact('L',0.,l)
 T=np.array(rr['moment_on_cube_over_G_mm'])+ll['moment_on_cube_over_G_mm']
 assert np.allclose(T,[0,0,zsign*a/2.])
 RL.append(dict(required_support_Mz_over_G_mm=zsign*a/2.,R=rr,L=ll,net=T.tolist(),uses_B=False))
q=[p for p in C.state_parts({'B':(M.OPEN_S,0.)},True)if p.arm=='B']
leaves=[(f'B{i}',p.name,world(p))for i,p in enumerate(q)]+[(b['id'],b['part'],C.world(B.native(b['part'],b['xyz'],b['rotation'],b['id'])))for b in ref['new']]
assert len(leaves)==181
bounds=[]
for n,part,t in leaves:
 lo,hi=t.min((0,1)),t.max((0,1))
 d=float(np.linalg.norm(np.maximum(np.maximum(lo-28.,-28.-hi),0.)))
 bounds.append(dict(id=n,original_part=part,native_mesh='50951.dat' if part=='50945_nominal.dat' else part,static_cube_AABB_distance_lower_bound_mm=d,Zmax_mm=float(hi[2])))
closest=min(bounds,key=lambda p:p['static_cube_AABB_distance_lower_bound_mm'])
fmax=max(bounds,key=lambda p:p['Zmax_mm'])
assert closest['static_cube_AABB_distance_lower_bound_mm']>0. and fmax['Zmax_mm']<28./3.
# Include both the four mirror pieces and the prior inward column in the exact low-pose tray reference.
r={x['old_index0']:x for x in mir['alternate_registry']}
assert set(r)=={284,285,288,291}
W=np.diag([-1.,1.,-1.])
inward={'seat_column_16_16':(0.,np.eye(3)),'seat_support15100_16_16':(8.,W),
 'seat_column_pin_16_16_56':(4.,np.eye(3)),'seat_column_pin_16_16_64':(4.,np.eye(3))}
moving=[]
for i,p in enumerate(H):
 if B.ROLE.get(p.note)!='moving':continue
 pos=p.pos*.4;R=p.rot
 if i in r:
  row=r[i];assert row['native']==p.name and row['meaning']==p.note
  pos=np.asarray(row['candidate_center_mm']);R=np.asarray(row['candidate_rotation'])
 if p.note in inward:
  z,Q=inward[p.note];pos[2]=z;R=Q@R
 p1=B.native(p.name,pos+[0,40.8,0],R,p.note)
 moving.append(dict(id=i,note=p.note,part=p.name,Ymin_mm=float(C.world(p1)[:,:,1].min())))
assert len(moving)==100
tmin=min(moving,key=lambda p:p['Ymin_mm'])
assert abs(tmin['Ymin_mm']-61.2)<1e-8
out=dict(status='HOLD: existing B0 open/closed phases not evidence of load or complete collision clearance',
 axes='Native +Y downward; physical F at +Z, physical B at -Z. The moments follow native coordinates, not the sign of the planned motor command.',
 tires='Same originally modeled-pose genuine 50951 substitute as F mirror report; actual tire model and compliance not measured.',
 stock_section_symmetric_a_mm=a,
 previously_verified_B_shoe_signed_static_geometry=[row for row in ref['signedNoseOnlyDisturbances'] if row[0] in (-.1,0.,.1)],
 analogical_normal_force_assumptions='Quasistatic normalized weight G with ideal true contact intersections, force along horizontal cube face normal, no measured contact pressure or friction. These are competing statically admissible wrench examples, not actual clamp capacities or a guarantee of no slip.',
 physical_R_L_lower_face_FB_witnesses=FB,
 physical_F_two_RL_only_witnesses=RL,
 the_routing_distinction='B vertical reaction at native Z!=0 can carry Mx into the B bracket without requiring its Z-roll stop. The same external G, Mx and net zero Mz admits B receiving either signed local Mz just by shifting contact centers within the true non-target strip. Holding both original shoe directions is required for a generic unmeasured B axial load, not proven positive shoe force in every R/L primitive.',
 B_open_physical_F_example=dict(B_jaw_open_and_at_zero=True,original_apps_and_fixed_shoes=181,
    B_nearest_ideal_stationary_cube_bbox=closest,B_or_cheek_max_Z_part=fmax,
    unchanged_f_outer_layer_min_Z_mm=28./3.,
    conservative_B_to_rotating_F_layer_Z_gap_all_angles_mm=28./3.-fmax['Zmax_mm'],
    this_is_not_a_whole_machine_dynamic_clearance_or_actual_release_license=True),
 lowered_F_mirror_boundary=dict(source_sha256=mh,mirror_file=mirror_rel,all_moving_tray_parts=len(moving),
   lower_tray_min_Y=tmin,nominal_Y_gap_to_stationary_56_cube_mm=tmin['Ymin_mm']-28.,
   nominal_Y_gap_to_any_centered_X_or_Z_square_roll_boundary_mm=tmin['Ymin_mm']-np.hypot(28.,28.),
   does_not_provide_independent_low_pose_custody=True),
 independent_failure_modes=['B external transverse key axial capture is independent of old shoe contact and digital B jaw flags.',
    'Neighbor layer hard-fork interference/offset is independent of whether B closes and also independent of a valid B roll-load path.',
    'No inference on actual pad force, loss of grip, exact start-angle torque, operator, device or firmware.'])
print(json.dumps(out,indent=2,allow_nan=False))
