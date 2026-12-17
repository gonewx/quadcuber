"""First stock F141 body/root rejection; offline CAD only."""
import importlib.util,sys,numpy as np
import json
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prior=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else here.parent/'B65-F141-return/audit.py'
ret_sha='af2fe8ccb87e724e7071b491b3ba4ca1dfaa156aac742d9604c8adcf51a7dd6f'
assert sha256(prior.read_bytes()).hexdigest()==ret_sha
s=importlib.util.spec_from_file_location('returnprobe',prior);u=importlib.util.module_from_spec(s);s.loader.exec_module(u)

C,B,M=u.C,u.u.B,u.M
O=M.OPEN_S

def rzero(q):
 p=u.u.module('F',q,0)[137]
 p0=u.u.module('F',q,0)[141]
 # second hole centre is known true pin axis; the third hole is exactly +8 mm along fork.
 x=p0.pos*.4
 fwd=p.rot[:,2];X=p.rot[:,1]
 assert np.allclose(X,[1.,0,0])
 x[0]=0.
 ctr=x+8*fwd
 ori=p.rot@np.diag([-1.,1.,-1.])
 return x,ctr,ori,p
def cand(q,D=0.):
 x,ctr,ori,p=rzero(q);t=ctr.copy();t[0]=20.+D
 return (C.mesh('60483.dat')*.4)@ori.T+t
def obs(q,phi):
 out=(*u.base,('CUBE:0','ideal56',None,u.u.CUBE))
 R=u.roll(phi)
 current=u.u.module('F',q,0)
 for i,row in enumerate(u.u.arm('F',q,0)):
  t=row[3]
  if i==141:
   a=u.u.module('F',q,0)[141];pos=a.pos*.4;pos[0]*=-1
   t=(C.mesh('32054.dat')*.4)@(a.rot@np.diag([-1.,-1.,1.])).T+pos
  t=t@R.T if current[i].head else t
  out+= (row[:3]+(t,),)
 return out
def check(q,phi,D):
 g=cand(q,D)@u.roll(phi).T
 out=obs(q,phi);l,h=u.u.packed(out);a,b=u.u.box(g)
 d=u.u.dist(a,b,l,h)
 hits=[]
 for j in np.flatnonzero(d<1e-9):
  w=u.u.native(g,out[j][3])
  if w:hits.append((out[j][:3],w))
 i=int(np.argmin(d))
 return (D,float(d[i]),out[i][:3],hits)

def interval_hits(A,B,d,tol=.0002):
  shift=np.asarray(d);raw=[]
  def f(A,B,d,reverse):
   P=np.concatenate((A[:,0],A[:,1],A[:,2]));Q=np.concatenate((A[:,1],A[:,2],A[:,0]))
   LL=B.min(1);UU=B.max(1)
   for k in range(0,len(P),64):
    p=P[k:k+64];q=Q[k:k+64]
    lo=np.minimum(np.minimum(p,q),np.minimum(p+d,q+d));hi=np.maximum(np.maximum(p,q),np.maximum(p+d,q+d))
    i,j=np.nonzero(((lo[:,None]<=UU+1e-8)&(hi[:,None]>=LL-1e-8)).all(2))
    if not len(i):continue
    P0=p[i];D=q[i]-P0;T=B[j]
    a=T[:,1]-T[:,0];b=T[:,2]-T[:,0];h=np.cross(D,b);det=(a*h).sum(1)
    ok=np.abs(det)>1e-9; inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
    z=P0-T[:,0];cross=np.cross(z,a);dd=np.cross(d,a)
    c=(z*h).sum(1)*inv;c1=(d*h).sum(1)*inv
    e=(cross*D).sum(1)*inv;e1=(dd*D).sum(1)*inv
    l=(cross*b).sum(1)*inv;l1=(dd*b).sum(1)*inv
    u=np.stack([c,e,1.-c-e,l,1.-l],axis=1)
    v=np.stack([c1,e1,-c1-e1,l1,-l1],axis=1)
    steady=np.abs(v)<=1e-12
    t=np.divide(tol-u,v,out=np.zeros_like(v),where=~steady)
    s=np.maximum(0.,np.where(v>1e-12,t,-np.inf).max(1))
    f=np.minimum(1.,np.where(v<-1e-12,t,np.inf).min(1))
    mask=ok&((~steady)|(u>tol)).all(1)&(s<f-1e-10)
    for n in np.flatnonzero(mask):
     raw.append((float(s[n]),float(f[n])))
  f(A,B,shift,False);f(B,A,-shift,True)
  groups=[]
  for a,b in sorted(raw):
   if groups and groups[-1][1]>a+1e-10:
    groups[-1][1]=max(b,groups[-1][1])
   else:groups.append([a,b])
  return groups,len(raw)
def collar_patch(q):
 old=next(row for row in obs(q,0.)if row[0]=='F:141')[3]
 count,pt,m,n=u.facepair(cand(q),old,16.)
 assert count>0 and pt is not None
 return dict(actual_facing_plane_X_mm=16.,native_overlap_centroid_count=count,one_surface_xyz_mm=pt,face_triangle_counts=[m,n])
def hole_witness(q):
 y,k,R,p=rzero(q)
 c=k.copy();c[0]=0.
 # The molded round apertures are documented by actual surface points.
 hand=u.u.arm('F',q,0)
 out={}
 U=R[:,[0,2]]
 for j in (136,137):
  g=hand[j][3].reshape(-1,3)
  off=g-c
  rho=np.linalg.norm(off@U,axis=1)
  z=np.flatnonzero(abs(rho-2.4)<.001)
  pp=np.unique(g[z].round(8),axis=0)
  assert len(pp)>=16
  out[hand[j][0]]=dict(part=hand[j][1],count=int(len(pp)),one_actual_nominal_2p4mm_radius_point_XYZ_mm=pp[0].tolist(),
    total_hole_band_X_mm=[float(pp[:,0].min()),float(pp[:,0].max())])
 # Use native 2L cross as a centered gauge, from +X with genuine meshes.
 axle=u.u.module('F',q,0)[141].rot
 T=(C.mesh('32062.dat')*.4)@axle.T+c
 objs=obs(q,0.);hit=[]
 l,h=u.u.box(T)
 for row in objs:
  a,b=u.u.box(row[3]);l1=l;h1=h+[16,0,0]
  if u.u.dist(l1,h1,a,b)>1e-9:continue
  w=u.u.swept_strict(T+[16,0,0],row[3],np.array([-16.,0.,0.]))
  if w:hit.append([u.u.idm(row),w])
 return dict(axis_XYZ=[1.,0.,0.],native_real_hole_axis_center_YZ_mm=c[1:].tolist(),
             circle_surface_evidence=out,primary_gauge_2L_from_Xplus16mm_native_crosses=hit,
             fully_seated_2L_probe_tire_native_cross=u.u.native(T,hand[144][3]),
             aperture_is_one_coaxial_root_not_two_independent_mounts=True)
def service(q,phi):
 R=u.roll(phi);d=np.array([16.,0.,0.])@R.T
 g=cand(q)@R.T
 out=[]
 l,h=u.u.box(g)
 for row in obs(q,phi):
  a,b=u.u.box(row[3]);l1=l+np.minimum(0,d);h1=h+np.maximum(0,d)
  if u.u.dist(l1,h1,a,b)>1.e-9:continue
  x=u.u.swept_strict(g+d,row[3],-d)
  if x:out.append([u.u.idm(row),x])
 return out

def main():
 a=collar_patch(0.);b=collar_patch(O);under={}
 for label,q in [('closed',0.),('open',O)]:
  r=hole_witness(q)
  assert r['fully_seated_2L_probe_tire_native_cross'] is not None
  assert {v[0]['id']for v in r['primary_gauge_2L_from_Xplus16mm_native_crosses']}=={'F:144'}
  under[label]=r
 g=cand(O)@u.roll(65.).T
 near=next(x for x in obs(O,65.) if x[0]=='R:150')
 end=check(O,65.,0.)
 assert {p[0][0]for p in end[3]}=={'R:148','R:150'}
 spans,total=interval_hits(g,near[3],np.array([4.,0.,0.])@u.roll(65.).T)
 assert spans==[[0.,1.]] and total==212
 assert u.u.native(g,near[3]) is not None and u.u.native(g+np.array([4.,0.,0.])@u.roll(65.).T,near[3]) is not None
 qcos=service(0.,0.);qo=service(O,0.);qbad=service(O,65.)
 assert not qcos and not qo and any(r[0]['id']=='R:150'for r in qbad)
 c,r,R,_=rzero(O)
 return dict(status='REJECT THIS 60483 CATCHER; NO APPROVED AXIAL TRAVEL',
  pinned_return_audit_sha256=ret_sha,
  repurpose='Nominal 60483 outside the positive-X fork, cross end indexed to real empty third hole, opposite end placed over the F141 mouth.',
  exact_single_body_at_F_open_roll_zero=dict(local_same_old_pose_XYZ_mm=[20.,float(r[1]),float(r[2])],rotation=R.tolist(),
      cross_end_aligned_to_true_third_hole_YZ_mm=r[1:].tolist(),cap_stop_round_end_aligned_to_F141_YZ_mm=c[1:].tolist()),
  hold_inward_face_original_X8_and_outward_new_X16_acceptance=False,
  loose_keeper_round_end_can_coincide_with_pin_cap_if_unrealistically_fixed=dict(closed=a,open=b),
  native_third_hole_and_actual_32062_gauge_fail=under,
  attachment_shortfall=['Two fork aperture rims share the same axis; one circular station is not two independent anti-rotation or axial-retention roots.',
     'The untrimmed stock 32062 spanning gauge reaches the old OEM tire in entry and at final. No claim that this excludes every side-only or structurally rerouted design.',
     'The 60483 alone is unrooted and cannot take load at its plane. A peg, half bush or light contact is not a captured root.'],
  hard_old_R_faces_at_zero_nominal_cap_gap=end[3],
  entire_outboard_position_family_rejected_at_F65_open=dict(
    strict_R150_witness_interval_union_axial_shift_mm=[[4*x,4*y]for x,y in spans],
    count_nontrivial_edge_face_witness_ranges=total,
    strict_intersection_relative_to_fixed_R150=True,
    displacement_is_candidate_location_sweep_not_operating_allowance=True),
  same_site_full_16mm_pure_side_service_probe=dict(q_closed_phi0_no_cap_only_nonmating_cross=qcos,
   q_open_phi0_no_cap_only_nonmating_cross=qo,q_open_phi65_with_real_R_objects=qbad,
   isolated_service_clear_does_not_imply_completed_mount=True),
  axial_safe_travel_verified_mm=None,failed_outward_plus4p071_from_old_report_never_an_allowed_travel=True,
  original_return_geometry_not_rerun_with_invalid_addition=True,
  closure_sweep_not_rerun_with_invalid_addition=True,
  no_hardware_commands=0,no_modifications_to_machine=0,remote_changes=0)
if __name__=='__main__':
 print(json.dumps(main(),indent=2,allow_nan=False))
