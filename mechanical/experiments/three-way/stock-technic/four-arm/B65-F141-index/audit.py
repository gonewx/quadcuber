import importlib.util,sys,json,numpy as np
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prior=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else here.parent/'B65-FB-custody-geometry/audit.py'
prior_sha='0d6fa394e6fcdea30e3656c77c615aa3a3ed0c01c15ced5b8450644d3fe608fc'
assert sha256(prior.read_bytes()).hexdigest()==prior_sha
s=importlib.util.spec_from_file_location('audit',prior)
u=importlib.util.module_from_spec(s);s.loader.exec_module(u)
assert sha256((u.root/'mechanical/assembly/support-steps.json').read_bytes()).hexdigest()=='d66941f894141787aea01b4501f558f34d2150caabb97f3c6dd1ab884d686306'
B,C,M=u.B,u.C,u.M;O=u.O
g=u.nmle
def moved(row,axis,M0,q):
 p=u.module('F',q,0)[row]
 d=p.pos.copy();d[axis]*=-1
 return ('F:'+str(row),p.name,p.note,(C.mesh(p.name)@(p.rot@M0).T+d)*.4)
def pin(q):return moved(141,0,np.diag([-1.,-1.,1.]),q)

def idm(row):return u.idm(row)
def compare(a,S):
 x,y=u.box(a[3]);L,H=u.packed(S)
 return u.dist(x,y,L,H)
def taper_fill(A,B,d):return u.swept_strict(A,B,np.asarray(d))
def close_necessary(n):
 rr=[x for x in u.S if not x[0].startswith('F:')]
 P,Q=u.packed(rr)
 bins=np.linspace(0.,O,n+1)
 worst={};by_family={}
 for lo,hi in zip(bins[:-1],bins[1:]):
  for a in ('F',):
   z=pin((lo+hi)*.5)
   cross=u.rows(a,float(lo),float(hi))
   for r,ll,hh in cross:
    if r[0]=='F:141':
     ensure=u.delta('F',141,z,float(lo),float(hi))
     for q in (lo,hi):
      assert np.all(np.abs(pin(float(q))[3]-z[3])<=ensure+1e-9)
     l,h=u.box(z[3]);ll=l-ensure;hh=h+ensure
     by_family['new_pin_true_min_z']=min(by_family.get('new_pin_true_min_z',1e6),float(ll[2]))
    dd=u.dist(ll,hh,P,Q)
    k=int(np.argmin(dd))
    b=float(dd[k]),float(lo*.4),float(hi*.4),r[:3],rr[k][:3]
    if r[0]=='F:141':
     loc=int(next(i for i,row in enumerate(rr)if row[0]=='BASE:268'))
     by_family['target_distance'] = min(by_family.get('target_distance',1e6),float(dd[loc]))
    key='reversed_pin' if r[0]=='F:141'else 'other_F_non_mating'
    if key not in worst or b[0]<worst[key][0]:worst[key]=b
 return worst,by_family

def comp_probes():
 old=u.arm('F',0.,0)[141];new=pin(0.);L=u.S0[268]
 z=u.sensitivity()['purely_hypothetical_signed_relative_shift_not_LEGO_tolerance']
 S=list(u.S0)+[r for r in u.ARM if not r[0].startswith('F:')]+[('CUBE:0','ideal 56 mm box','fixed high tray',u.CUBE)]
 new_path=new[3]+np.array([24.,0,0])
 installed=[]; staged=[]
 expected={'F:120','F:136','F:137'}
 own=[r for r in u.arm('F',0.,0)if r[0]!='F:141']
 for r in S+own:
  d=np.array([-24.,0.,0.])
  ww=taper_fill(new_path,r[3],d)
  if ww:staged.append((idm(r),r[0] in expected,ww))
  z0=u.native(new[3],r[3])
  if z0:installed.append((idm(r),r[0] in expected,z0))
 for v in z.values():
  d=v['relative_shift_XYZ_mm']
  v['original_true_native']=u.native(old[3]+d,L[3])
  v['reversed_pin_true_native']=u.native(new[3]+d,L[3])
  v['reversed_euclidean_aabb_lower_mm']=float(compare(('F:141',new[1],new[2],new[3]+d),[L])[0])
 assert z['0.8']['original_true_native'] is not None and z['0.8']['reversed_euclidean_aabb_lower_mm']>=4.4 and z['0.8']['reversed_pin_true_native'] is None
 assert {q[0]['id']for q in staged}==expected and {q[0]['id']for q in installed}==expected
 return dict(signed_pressures=z,all_positive_X_24mm_slide_nonzero_native_intersection_witnesses=staged,installed_case_intersection_witnesses=installed)

def clip(T,ax,b,keep):
 out=[]
 for q,r in zip(T,np.roll(T,-1,axis=0)):
  a=keep*(q[ax]-b);c=keep*(r[ax]-b)
  if a>=-1.e-10:out.append(q)
  if a*c<0 and not (abs(a)<1e-14 or abs(c)<1e-14):out.append((c*q-a*r)/(c-a))
 return np.asarray(out).reshape(-1,3)
def square_overlap(T,plane_ax,plane_c,lo,hi):
 arr=T[np.all(abs(T[:,:,plane_ax]-plane_c)<1e-8,axis=1)];acc=0.;pts=[]
 for P in arr:
  for i in range(3):
   if i!=plane_ax:
    P=clip(clip(P,i,lo[i],1),i,hi[i],-1)
    if not len(P):break
  if len(P)>=3:
   A=np.linalg.norm(np.cross(P[1:-1]-P[0],P[2:]-P[0]),axis=1).sum()/2.
   if A>1e-10:acc+=A;pts+=P.tolist()
 return acc,pts
def gauge_study():
 q=u.D0[268]
 g=u.C.world(q)
 rev=u.B.native(q.name,[-32.,24.,32.],np.diag([-1.,1.,-1.])@q.rot,q.note)
 v=u.C.world(rev)
 old,pts=square_overlap(g,2,28.,[-28]*3,[28]*3)
 alt,_=square_overlap(v,2,28.,[-28]*3,[28]*3)
 assert old>0 and alt<1e-10
 upright=[t for t in v if t[...,1].min()<=28.+1e-8]
 upper=np.concatenate([clip(T,1,28.,-1)for T in upright],axis=0)
 X0=float(upper[:,0].max())
 assert X0<-28.
 return dict(stock_L_volume_unchanged=True,original_pose=dict(xyz_mm=(q.pos*.4).tolist(),rot=q.rot.tolist()),
    reindexed_pose=dict(xyz_mm=(rev.pos*.4).tolist(),rot=rev.rot.tolist()),
    original_positive_Z_face_in_square_zone_mm2=old,reindexed_positive_Z_face_in_square_zone_mm2=alt,
    actionable_failure='The upper upright cannot touch the nominal 56-mm cube at Z=28.',
    outermost_inward_X_on_reindexed_body_at_Y_le_28_mm=X0,
    same_TWO_root_centres_XYZ_mm=[[-16.,56.,32.],[-32.,56.,32.]])
def fit_geometry():
 A=u.arm('F',0.,0)
 p=u.module('F',0.,0)[141]; ctr=p.pos*.4;ctr[0]=4.
 X=u.C.mesh(p.name)[...,0]*.4
 assert np.allclose(np.array([X.min(),X.max()]),[-12,12])
 # local radial axes Y,Z form native cylindrical/clip-loop geometry around the actual pin
 L=u.C.mesh(p.name)*.4
 def ring_layer(z):
  P=L.reshape(-1,3);rr=np.linalg.norm(P[np.isclose(P[:,0],z)][:,1:],axis=1)
  return sorted(np.unique(np.round(rr,6)).tolist())
 tail=ring_layer(-4.);lip=ring_layer(4.)
 def rim_count(name,i):
  row=u.module('F',0.,0)[i];g=A[i][3]
  uv=p.rot[:,1:].T
  C=(g.reshape(-1,3)-ctr)@uv.T
  rad=np.linalg.norm(C,axis=1)
  return len(np.unique(np.around(g.reshape(-1,3)[np.abs(rad-2.4)<.001],7),axis=0))
 fit=[dict(id=A[i][0],name=A[i][1],X_span_mm=[float(u.box(A[i][3])[0][0]),float(u.box(A[i][3])[1][0])],
          nominal_true_radius_2p4_point_count=rim_count(nm,i)) for i,nm in [(136,'32449'),(120,'32524'),(137,'32449')]]
 assert [r['X_span_mm']for r in fit]==[[-8.,-4.],[-4.,4.],[4.,8.]]
 assert all(r['nominal_true_radius_2p4_point_count']>=16 for r in fit)
 return dict(stock_pin_true_local_radii_at_shoulder_x_minus4_mm=tail,stock_short_tip_reference_radii_at_local_x_plus4_mm=lip,
     pin_projected_shoulder_station_X_mm=8.,opposite_pin_tip_X_mm=-8.,
     original_two_forks_and_7L_central_native_round_holes=fit,
     shoulder_retains_inward_form_fit_only_and_axial_pullout_not_proven=True,
     pinned_joint_not_altered_except_insertion_direction=True)

def same_arm_no_added_sample_pair():
 evidence=[]
 for q in np.linspace(0.,O,25):
  o=u.arm('F',float(q),0);p=pin(float(q))
  a,b=u.box(p[3]);S=[r for r in o if r[0]!=p[0]]
  x,y=u.packed(S)
  found=[]
  for i in np.flatnonzero(u.dist(a,b,x,y)<=1e-9):
   w=u.native(p[3],S[i][3])
   if w:found.append((S[i][0],w))
  expected={'F:120','F:136','F:137'}
  assert {r[0]for r in found}==expected,(q,found)
  evidence.append((float(q*.4),found))
 return evidence

def main():
 fit=fit_geometry();bb=comp_probes();cg=gauge_study();main,select=close_necessary(48)
 ib=u.independent_timing(48);self_=same_arm_no_added_sample_pair()
 safe=select['new_pin_true_min_z']-ib['max_Z_motion_union_of_active_B_mm']
 assert abs(main['other_F_non_mating'][0]-4.4)<1e-9 and abs(select['target_distance']-4.418504831844753)<1e-9
 assert safe>0.
 print(json.dumps(dict(status='REVERSED_EXISTING_F141 RETAINED AS GEOMETRY CANDIDATE ONLY; REAL CUSTODY HOLD',
    pinned_previous_audit_sha256=prior_sha,
    first_topology='Reverse the same OEM 32054 in the exact original hole stack, maintaining the other attachment and 56 mm registration.',
    fit=fit,nominal_external_F_closure_48_bounds=main,
    direct_affected_pin_pair_and_dynamic_Z=select,
    reversed_pin_vs_moving_B_untimed_Z_separation_mm=safe,
    reversed_pin_vs_ideal_56mm_box_signed_Z_separation_mm=select['new_pin_true_min_z']-28.,
    signed_and_service=bb,local_fork_nominal_pin_fit_sampling_only=self_,
    second_topology_same_roots_index_32526_away=cg,
    limitations=['No certificate for F65-to-0 after the fastener flip, nor tray descent, return, whole solve or force/axial retention. Do not inherit the existing F return cert.', 'Adjacent module, high tray, both keys and ideal cube remain at their exact nominal stationary roles. No external mechanisms or altered stock parts. Nominal bore overlap is assembly intent, not proof of elastomer or pin slip.', 'Synthetic shifts are not tolerances. Order does not solve real grip/load transfer, and neither key is authorized for removal.'],
    fixed_board_cube_or_arm_reference_was_not_moved=True,hardware_changes=0,controller_changes=0,remote_changes=0),indent=2,allow_nan=False))
if __name__=='__main__':main()
