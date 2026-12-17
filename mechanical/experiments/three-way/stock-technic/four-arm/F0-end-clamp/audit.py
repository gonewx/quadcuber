"""Original 8mm dual-key port, two thin cheeks and indexed native soft pad. Bound offline CAD only."""
import importlib.util,sys,numpy as np
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prev=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else here.parent/'B65-F141-return/audit.py'
prior_sha='af2fe8ccb87e724e7071b491b3ba4ca1dfaa156aac742d9604c8adcf51a7dd6f'
assert sha256(prev.read_bytes()).hexdigest()==prior_sha
s=importlib.util.spec_from_file_location('returnprobe',prev);u=importlib.util.module_from_spec(s);s.loader.exec_module(u)

C,B,M=u.C,u.u.B,u.M

import math,json
from pathlib import Path
from hashlib import sha256
from functools import cache
O=M.OPEN_S
X=np.array([1.,0.,0.])
AP=u.u.root/'mechanical/experiments/three-way/stock-technic/four-arm'
assert sha256((AP/'asset-sources.json').read_bytes()).hexdigest()=='4d006719cc50a5ab30ae7b20af7e7a2aac6a287209f7d3ac5b2ffec8ee44929c'
AS=json.loads((AP/'asset-sources.json').read_text())
@cache
def mesh(n):
 if n in AS:
  path=AP/'ldraw'/n
  h=path.read_bytes()
  assert sha256(h).hexdigest()==AS[n]['sha256']
  lines=h.decode('utf-8-sig').splitlines()
  out=[]
  for s in lines:
   t=s.split()
   if not t:continue
   if t[0]=='1':
    v=np.array(t[2:14],float)
    out.extend(mesh(t[14].lower())@v[3:].reshape(3,3).T+v[:3]*.4)
   if t[0]=='3':out.append(np.array(t[2:11],float).reshape(3,3)*.4)
   if t[0]=='4':
    w=np.array(t[2:14],float).reshape(4,3)*.4;out.extend([w[[0,1,2]],w[[0,2,3]]])
  return np.asarray(out).reshape(-1,3,3)
 return C.mesh(n)*.4
def clip(T,ax,k,sign):
 out=[]
 if not len(T):return T
 for a,b in zip(T,np.roll(T,-1,axis=0)):
  x=sign*(a[ax]-k);y=sign*(b[ax]-k)
  if x>=-1e-12:out.append(a)
  if x*y<0 and abs(x-y)>1e-12:out.append((y*a-x*b)/(y-x))
 return np.asarray(out).reshape(-1,3)
def half(q,s):
 F=u.u.module('F',q,0)
 P=F[137 if s==1 else 146]
 p=F[138 if s==1 else 147].pos*.4
 V,W,U=P.rot.T
 assert np.allclose(W,X)
 assert np.allclose((F[141 if s==1 else 150].pos*.4)[1:],(p+8*U)[1:])
 return p,V,W,U,P.rot
def body_half(q,s,phase,distal=32.,dual=False):
 p,v,w,x,A=half(q,s)
 pins=[]
 tag='lower' if s==1 else 'upper'
 for sig in (-1,1):
  pins.append((f'{tag}:cheek{sig}', '11478.dat',mesh('11478.dat')@A.T+p+16*x+sig*6*w))
 akey=u.u.module('F',q,0)[141 if s==1 else 150].rot
 pins.append((tag+':root0','4519.dat',mesh('4519.dat')@akey.T+p))
 pins.append((tag+':root8','32062.dat',mesh('32062.dat')@akey.T+p+8*x))
 slot=p+distal*x
 orient=[x,-s*v,-x,s*v][phase]
 B=np.stack([orient,np.cross(w,orient),w],axis=1)
 pins.append((tag+':shoe','45590.dat',mesh('45590.dat')@B.T+slot))
 pins.append((tag+':nose','32062.dat',mesh('32062.dat')@akey.T+slot))
 if dual:
  assert phase==0 and distal==24.
  pins.append((tag+':nose2','32062.dat',mesh('32062.dat')@akey.T+slot+8*orient))
 return pins
def padgap(T,s):
 # exact ideal target reference plane; restrict to the portion of the native mesh within X +/-28 and target Z thickness.
 cut=[]
 for tri in T:
  tri=clip(clip(clip(clip(tri,0,-28.,1),0,28.,-1),2,28./3,1),2,28.,-1)
  if len(tri):cut.extend(tri)
 if not cut:return None
 cd=np.asarray(cut);j=np.argmin(s*cd[:,1])
 return (float(s*cd[j,1]-28.),cd[j].tolist())
def diag(q):
 for D in (24.,32.):
  for phase in range(4):
   print('gap',q,D,phase,[(i,padgap(g[4][2],i),np.round(u.u.box(g[4][2]),4))for i in (1,-1)for g in [body_half(q,i,phase,D)]],flush=True)

def safety_phase(q,D=32.,phase=1):
 b=body_half(q,1,phase,D)+body_half(q,-1,phase,D)
 return b
def external(q,phi,D=32.,phase=1):
 R=u.roll(phi);o=safety_phase(q,D,phase)
 S=list(u.base);L,H=u.u.packed(S)
 close=[]
 for k,n,g in o:
  g=g@R.T;a,b=u.u.box(g)
  d=u.u.dist(a,b,L,H)
  j=int(np.argmin(d))
  hits=[]
  for m in np.flatnonzero(d<1e-9):
   w=u.u.native(g,S[m][3])
   if w:hits.append((S[m][:3],w))
  close.append((k,n,float(d[j]),S[j][:3],hits))
 return close
def seat_barriers(q,D=32.):
 o=safety_phase(q,D)
 out={}
 for pre in ('lower','upper'):
  soft=next(g for k,n,g in o if k==pre+':shoe')
  for s in [-1,1]:
   plate=next(g for k,n,g in o if k==f'{pre}:cheek{s}')
   k=4.*s;fs=u.facepair(soft,plate,k)
   out[f'{pre}:{s}']=fs
 return out
def neighbour_cap(D):
 q=0.;s=1; p,v,w,x,A=half(q,s)
 c=p+D*x
 a=u.u.module('F',q,0)[139].rot
 # Geometry-only thickness: two standard half bushes around the distal shaft.
 # They are NOT claimed as positive retention.
 outs={}
 for sig in (-1,1):
  g=mesh('32123a.dat')@a.T+c+sig*10*w
  vs=g.reshape(-1,3)
  radial=np.linalg.norm(vs[:,1:],axis=1)
  ok=(sig*vs[:,0]>28/3+1e-6)&(sig*vs[:,0]<28)&(radial<28*math.sqrt(2)-1e-6)
  i=np.flatnonzero(ok)
  if len(i):
   j=i[np.argmin(radial[i])];P=vs[j]
   angle=(math.degrees(math.atan2(P[2],P[1]))-45.)%90.
   Q=P@M.rot_x(-angle).T
   assert np.all(np.abs(Q[1:])<28.)
   outs[str(sig)]=dict(world_native_point=P.tolist(),stamp_radial_mm=float(radial[j]),one_nominal_signed_RL_orientation_deg=angle,
        point_in_rotated_ideal_cube_local=Q.tolist())
  else:outs[str(sig)]=None
 return outs
def first_touch(D,s):
 from scipy.optimize import brentq
 vals=lambda q:padgap(body_half(q,s,1,D)[4][2],s)[0]
 q=brentq(vals,0.,O,xtol=1.e-9)
 qq=brentq(lambda v:vals(v)+.3,0.,O,xtol=1.e-9)
 return (float(q*.4),float(qq*.4),math.degrees(M.jaw_beta(q)),float(vals(0.)))

def old_head_environment(q):
 return [r for i,r in enumerate(u.u.arm('F',q,0.))if not 136<=i<=153]
def local_rest(q):
 O=safety_phase(q)
 S=old_head_environment(q)
 res=[]
 for i,(k,n,g) in enumerate(O):
  for r,na,no,h in S+[(p[0],p[1],'other coupon part',p[2])for p in O[i+1:]]:
   v=u.u.native(g,h)
   if v:res.append((k,r,v))
 return res
def side_service(q):
 S=safety_phase(q)
 old=list(u.base)+old_head_environment(q)
 res=[]
 for k,n,g in S:
  if ':root0'in k:continue
  d=(16. if '-1'not in k else -16.)*X
  # Press shoe approached before the entry-side cheek is in position.
  off=k.split(':')[0]+':cheek1' if k.endswith(':shoe')else ''
  fixed=old+[(r,na,'coupon',h)for r,na,h in S if r !=k and r !=off]
  L,H=u.u.box(g);LL=L+np.minimum(d,0);HH=H+np.maximum(d,0)
  hits=[]
  for r,na,no,h in fixed:
   a,b=u.u.box(h)
   if u.u.dist(LL,HH,a,b)>1e-10:continue
   v=u.u.swept_strict(g+d,h,-d)
   if v:hits.append((r,na,v))
  if hits:res.append(dict(moving=k,path_from_delta_xyz=d.tolist(),hard_mesh_witnesses=hits))
 return res
def positive_shoulder_geometry():
 # This is a real stock alternative, not a selected extra component.
 assets=u.u.root/'mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/parts/24316.dat'
 h=assets.read_bytes()
 assert sha256(h).hexdigest()=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
 out=[]
 for s in h.decode().splitlines():
  t=s.split()
  if t and t[0]=='1':
   v=np.array(t[2:14],float)
   out.extend(mesh(t[14].lower())@v[3:].reshape(3,3).T+v[:3]*.4)
 T=np.asarray(out)
 p,V,W,U,_=half(0.,1);root=p+32.*U
 a=u.u.module('F',0.,0.)[141].rot
 # Head inner face is +11.2 in the original part. Move it to X=+8 exactly.
 old=T@a.T+root-3.2*X
 V=old.reshape(-1,3);rad=np.linalg.norm(V[:,1:],axis=1)
 ids=np.flatnonzero((V[:,0]<-28./3-1e-6)&(V[:,0]>-28.)&(rad<28.*math.sqrt(2.)-1e-7))
 assert len(ids)>0
 w=V[ids[np.argmin(rad[ids])]]
 ang=(math.degrees(math.atan2(w[2],w[1]))-45.)%90.
 xyz=w@M.rot_x(-ang).T
 assert np.all(np.abs(xyz[1:])<28.)
 return dict(positive_stock_shoulder_plane_seated_X_mm=8.,native_X_extent_mm=[float(V[:,0].min()),float(V[:,0].max())],
   other_negative_side_native_axle_point_in_ideal_adjacent_slice_xyz_mm=w.tolist(),signed_world_X_angle_deg=ang,
   point_in_its_rotated_ideal_slice=xyz.tolist(),
   one_shoulder_does_not_give_both_directions=True)
def upstream_thresholds():
 p,v,w,x,A=half(0.,1);a=u.u.module('F',0.,0.)[139].rot
 b=mesh('32123a.dat')@a.T
 r=float(np.linalg.norm(b[...,1:],axis=-1).max())
 region=[]
 for D in (0.,8.,16.,24.,32.):
  c=p+D*x
  rc=float(np.linalg.norm(c[1:]))
  region.append(dict(from_F138_mm=D,center_radial_mm=rc,minimum_bound_from_axis_center_minus_actual_radius_mm=rc-r))
 return dict(check='supporting F keeps roll 0; ideal transverse R/L layer sweep disk only, no collision warranty elsewhere',
             raw_half_bush_radial_outer_bound_mm=r,ideal_disc_outer_radius_mm=28.*math.sqrt(2.),
             below_inboard_length_band_is_not_mounting_or_holding_proof=region)
def minimum_gear_classes(D=32.):
 return {(f'{label}:{s}:{ang}'):padgap(body_half(q,s,ang,D)[4][2],s)
  for label,q in [('close',0.),('open',O)] for ang in range(4) for s in (-1,1)}
def main():
 P24=minimum_gear_classes(24.);P32=minimum_gear_classes(32.)
 assert P32['close:1:1'][0]<-4.3
 assert all(P32[f'close:1:{k}'][0]>3. for k in [0,2,3])
 assert sha256((AP/'ldraw/45590.dat').read_bytes()).hexdigest()=='c8b77d3b96d3646cb0f63b10e543f445f59545f152acbc64b3892153b8d28aa9'
 a0=local_rest(0.);ao=local_rest(O)
 assert not a0 and not ao
 m0=side_service(0.);mo=side_service(O)
 assert any(t[0]=='BASE:268'for r in mo for t in r['hard_mesh_witnesses'])
 assert any(t[0]=='BASE:268'for r in m0 for t in r['hard_mesh_witnesses'])
 d=external(O,65.,32.)
 e=next(o for o in d if o[0]=='lower:shoe')
 assert any(t[0][0]=='BASE:283'for t in e[-1])
 fp={str(D):seat_barriers(0.,D)for D in (24.,32.)}
 assert all(v[0]>0 for vv in fp.values() for v in vv.values())
 endcaps={str(D):neighbour_cap(D)for D in (24.,32.)}
 assert all(v is not None for L in endcaps.values()for v in L.values())
 contact={str(D):{str(s):first_touch(D,s)for s in (-1,1)}for D in (24.,32.)}
 print(json.dumps(dict(
   status='REJECT COMPLETE 11478+45590 END PRESSURE CANDIDATE; DUAL_KEY MOUNT REMAINS A LOCAL FIXTURE',
   same_previous_return_audit_sha256=prior_sha,exact_primary_flex_part_repository_source=AS['45590.dat'],
   construction='Both original F jaws at stock 8mm two-key roots. Replace original tire nose with two 11478 cheeks, a stock keyed axle and one 45590 per jaw, with one free oval. This is a native geometry candidate, not released hardware.',
   shaft_positions_ownership={'root0':'original 4519 through old 7L and native cross eye',
      'root8':'separate 32062 through true 7L and 11478 native round stations; second radial position only',
      'nose24':'reference rectangle, 11478 round hole cannot key the pad phase',
      'nose32':'true distal cross eyes retain phase by shape only, NOT axle antiwithdraw'},
   modelled_candidate_native_bom_per_machine_head={'11478':4,'4519_existing':2,'32062':4,'45590':2},
   distinct_pad_reference_angle_phase_0_along_U_1_toward_cube_normal_2_against_U_3_outward_normal=True,
   unfixed_reference_phases_at_real_24MM_round_station=P24,
   four_indexed_phases_at_real_32MM_cross_station=P32,
   each_contact_tuple=[ 'remaining_pushrod_mm_at_first_contact','remaining_pushrod_mm_at_hypothetical_.3mm_geometric_penetration','ideal_beta_at_first_contact_deg','closed_signed_pad_vs_ideal_face_mm_not_force'],
   inward_reference_phase1_contact_trace_roots=contact,
   actual_cap_pad_and_rail_coplanar_x_minus4_and_plus4_positive_geometry=fp,
   own_parts_nominal_final_collisions_only_at_two_F0_endpoints=[a0,ao],
   complete_side_16mm_negative_F0_closed=m0,complete_side_16mm_negative_F0_fully_open=mo,
   rejected_F65_end_pose_actual_native_witnesses=d,
   exact_adjacent_R_L_ideal_layer_negative_using_stock_half_bush_position_not_friction_approval=endcaps,
   stock_single_headed_pin_fails_opposite_slice=positive_shoulder_geometry(),
   radial_separation_possible_back_at_existing_mount_non_certified=upstream_thresholds(),
   owners_and_gates=dict(micro_compliance='free 45590 eye, no compliance rate or real displacement proved; the 4.36mm uncompressed geometric overclosure is not small adjustment',
     axial_pad_side_stop='native inner cheek faces touch pad; presupposes cheek structural retention',
     bilateral_load_and_pin_axial_stop='must belong to separate captured structure at rear input zone, not free rubber eye, friction collar or distal pin; no present OEM load path established',
     operation='no full sweep/gear/force/zero runtime approval after failure at end/service path',
     stop_design='Do not reproduce U40 thick-rail geometry; retaining old fixture only, root must find actual accessible dual hard stop station if pursued.'),
   hardware_commands=0,old_geometry_writes=0,firmware_writes=0,remote_writes=0),indent=2,allow_nan=False))
if __name__=='__main__':main()
