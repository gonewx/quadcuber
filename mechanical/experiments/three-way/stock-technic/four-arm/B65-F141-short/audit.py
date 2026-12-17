"""Fixed F141 closed circular journal: lower-profile native pin screen, no controller."""
import importlib.util,sys,numpy as np
import math,json
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prev=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else here.parent/'B65-F141-return/audit.py'
prev_sha='af2fe8ccb87e724e7071b491b3ba4ca1dfaa156aac742d9604c8adcf51a7dd6f'
assert sha256(prev.read_bytes()).hexdigest()==prev_sha
s=importlib.util.spec_from_file_location('returnprobe',prev);u=importlib.util.module_from_spec(s);s.loader.exec_module(u)

C,B,M=u.C,u.u.B,u.M

def geom(n):return C.mesh(n+'.dat')*.4
def section(T,x):
 out=[]
 for ai,bi in [(0,1),(1,2),(2,0)]:
  a=T[:,ai];b=T[:,bi];eps=1e-8
  on=np.abs(a[:,0]-x)<=eps;edge=((a[:,0]-x)*(b[:,0]-x))<0.
  good=(b[:,0]-a[:,0])
  p=np.divide(x-a[:,0],good,out=np.zeros_like(good),where=np.abs(good)>eps)
  out+=list(a[on])+list((a+p[:,None]*(b-a))[edge])
 return np.unique(np.asarray(out).reshape(-1,3).round(8),axis=0)
def span(n):
 g=geom(n);lo,hi=np.min(g[...,0]),np.max(g[...,0])
 xs=np.linspace(lo,hi,241)
 rr=[]
 for x in xs:
  p=section(g,x)
  if not len(p):continue
  rr.append((round(float(x),4),round(float(np.linalg.norm(p[:,1:],axis=1).max()),7)))
 return (float(lo),float(hi),[(x,r)for x,r in rr if r>2.65],rr)

def pinworld(n,q,reverse=True,centre=None):
 m=u.u.module('F',q,0)[141]
 R=m.rot@(np.diag([-1.,-1.,1.])if reverse else np.eye(3))
 p=m.pos*.4;p[0]=4. if centre is None else centre
 return geom(n)@R.T+p
def collar_reject(n,q):
 assert n in ('2780','3673')
 g=section(geom(n),0.)
 m=u.u.module('F',q,0)[141]
 p=m.pos*.4;p[0]=0.
 w=g@((m.rot@np.diag([-1.,-1.,1.])).T)+p
 c=u.u.arm('F',q,0)[120]
 R=np.linalg.norm(g[:,1:],axis=1)
 count=0;out=[]
 for i in np.flatnonzero(R>2.65):
  hit=u.x_sections(c[3],w[i,1:])
  test_x=0. if n=='2780'else 3.6
  # Parity intervals from a ray starting outside the true BFC surface.
  if any(hit[j]<test_x<hit[j+1] for j in range(0,len(hit)-1,2)):
   count+=1
   point=w[i].copy();point[0]+=test_x
   out.append(dict(center_flange_local_radius_mm=round(float(R[i]),6),unshifted_native_world_vertex_mm=w[i].tolist(),contact_point_when_axially_positioned_mm=point.tolist(),stock_central_7L_surface_crossings_at_same_YZ_mm=hit))
 assert count
 return [count,out[0]]
def ext_probe(n):
 a=pinworld(n,M.OPEN_S,centre=0. if n=='32062'else 4.)
 S=u.base
 p,q=u.u.packed(S)
 rows=[]
 for lo in range(0,65,5):
  hi=lo+5;m=(lo+hi)*.5;R=u.roll(m);g=a@R.T
  A,Q=u.u.box(g);rho=np.linalg.norm(a[...,:2],axis=-1).max()
  h=(2*rho*math.sin(math.radians(1.25)))*np.array([1,1,0])
  z=u.u.dist(A-h,Q+h,p,q)
  j=int(np.argmin(z))
  rows.append([lo,hi,float(z[j]),u.u.idm(S[j])])
 return min(rows,key=lambda z:z[2]),rows
def slide(n):
 theta=32.5;R=u.roll(theta)
 d=np.array([1.,0.,0.])@R.T
 original=pinworld(n,M.OPEN_S,centre=0. if n=='32062'else 4.)@R.T
 ff=[r[:3]+(r[3]@R.T if u.F0[i].head else r[3],) for i,r in enumerate(u.u.arm('F',M.OPEN_S,0.)) if i!=141]
 S=list(u.base)+ff+[('CUBE:0','ideal 56 box','fixed seat',u.u.CUBE)]
 L,U=u.u.box(original)
 end=U+np.maximum(0.,d*24.);begin=L+np.minimum(0.,8*d)
 sl=[]
 for r in S:
  a,b=u.u.box(r[3])
  if u.u.dist(begin,end,a,b)>1e-9:continue
  w=u.u.swept_strict(original+8*d,r[3],16*d)
  if w:sl.append([u.u.idm(r),w])
 return sl
def header_names():
 model=[(C.resolve(n+'.dat'),C.files[C.resolve(n+'.dat')][0])for n in ('32054','6558','2780','3673','32062','4519','32002')]
 return dict(model)

def data_profiles():
 R={}
 for n in ('32054','6558','2780','3673','32062','4519','32002'):
  lo,hi,a,s=span(n)
  R[n]=dict(exact_native_length_mm=hi-lo,native_local_X_bbox_mm=[lo,hi],nominal_sampled_profile_radius_max_mm=max(v[1]for v in s),
     first_and_last_sample_with_radius_over_2p65_mm=(None if not a else [a[0],a[-1]]),
     probe_radius_by_local_X=[z for z in s if z[0] in (-12.,-8.,-4.,0.,4.,8.,12.)])
 assert R['32054']['exact_native_length_mm']==R['6558']['exact_native_length_mm']==24.
 assert R['2780']['exact_native_length_mm']==R['3673']['exact_native_length_mm']==R['32062']['exact_native_length_mm']==16.
 assert R['32002']['exact_native_length_mm']==12.
 return R
def plane_axes(q):
 F=u.u.module('F',q,0);o=F[141];pts=[F[138].pos*.4,np.array([0.,o.pos[1],o.pos[2]])*.4,F[142].pos*.4]
 pts.insert(2,pts[1]+F[137].rot[:,2]*8)
 assert np.allclose(np.linalg.norm(np.diff(pts,axis=0),axis=1),[8.,8.,8.],atol=1e-10)
 assert abs(np.linalg.norm(np.array(pts)[2]-pts[0])-16.)<1e-10
 S=u.u.arm('F',q,0)
 supports=[S[i]for i in (136,120,137)]
 k=[[float(u.u.box(r[3])[0][0]),float(u.u.box(r[3])[1][0])] for r in supports]
 assert k==[[-8.,-4.],[-4.,4.],[4.,8.]]
 return dict(centres_by_role=dict(zip(['F138 rear fixation','F141 stock pin fixation','third same height free native bore','F142 wheel axle'],[r.tolist()for r in pts])),
   distances_axially_along_jaw_mm={'F138_F141':8.,'F138_third_hole':16.,'F141_third_hole':8.},
   solid_cross_stack_X_mm=k)
def main():
 axes=dict(closed=plane_axes(0.),open=plane_axes(M.OPEN_S))
 pr=data_profiles()
 throats={}
 for n in ('2780','3673'):
  C0=collar_reject(n,0.);Co=collar_reject(n,M.OPEN_S)
  assert C0[0]>0 and Co[0]>0
  throats[n]=dict(closed=C0,open=Co,center_insertion_exclusion_not_OEM_tolerance=True)
 assert throats['3673']['open'][1]['stock_central_7L_surface_crossings_at_same_YZ_mm']==[-4.,-3.2,3.2,4.]
 x={}
 for n in ('32054','6558','32062'):
  d,r=ext_probe(n);z=slide(n)
  assert not any(not v[0]['id'].startswith('F:')for v in z)
  x[n]=dict(original_13_no_shift_external_nominal_bands=r,limiting_row=d,
       theta_32p5_outward_8mm_to_24mm_native_contacts=z,
       span_after_travel_24mm_local_X_mm=[16.,40.]if n!='32062'else[16.,32.],
       independent_hard_positive_endstop_during_travel=False)
 assert abs(x['32054']['limiting_row'][2]-3.2816829814876884)<1e-9
 assert x['6558']['limiting_row'][3]['id']=='R:150'
 assert not x['32062']['theta_32p5_outward_8mm_to_24mm_native_contacts']
 print(json.dumps(dict(
  status='HOLD: NO SHORT TWO-SHOULDER DROP-IN FOUND IN THE CHECKED STOCK PARTS; DO NOT PRODUCE A CUSTOM PIN',
  same_version_previous_return_script_hash=prev_sha,stock_in_scope_header_names=header_names(),
  true_stations_and_bore_stack=axes,true_local_native_section_probes=pr,
  short_16mm_pin_2780_center_flange_is_inside_monolithic_7L=throats['2780'],
  short_16mm_pin_3673_can_appear_to_fit_at_center_but_fixed_7L_throat_blocks_straight_installation=throats['3673'],
  isolated_candidate_pin_outer_motion_not_whole_new_machine_geometry=x,
  comparative_findings={
     '6558':'Uses the same 24mm reach; wider center spacer shoulder on one side only, narrower outer face. Clip ends cannot be called independent hard stops.',
     '32062':'Can fit within +/-8mm, does not have a positive end shoulder in either sign. Physical shear or slip not tested.',
     '32002':'12mm solid axial length cannot cover the full 16mm stack.',
     'rear_4519':'Existing rear fixation uses 3L axle and half bushes, no second demonstrated positive retention.',
     'third_same_height_16mm_from_F138':'Real circle in both forks; previous native 2L spanning root intersects original untrimmed tire. Not a free opposed reaction route.',
     'topology_limit':'Both fork bores and the central 7L are intact closed holes. A one-piece rigid link with larger nonpassing heads at both ends has no coaxial or sideways installation path; it needs split/captive OEM geometry or a different, verified structural root. This does not exclude smaller elastic snap materials, but their retention cannot be credited.'},
  shared_requirements={
     'distinct_reference_values_mm':{'previous_closing_original_LOC_pair_lower':4.418504831844753,'previous_full_F_external_return_lower':2.027671678510069},
     'candidate_target':'For the complete proposed stock assembly with both respective poses, require separate measured positive retention and at least 2.0mm continuous nominal clearance from original exterior parts in each segment; actual mode and error budget checked separately.',
     'closing':'same high tray, F/B zero, full original closing stroke, both high keys; independent check ideal cube/neighbor-layer and original pin/shoulder interface',
     'return':'same high tray and keys, F fully open, all 13 continuous 65-to-0 intervals; include R150 and the unchanged lower OEM tire/upper locator',
     'stop':'No verified axial endplay or physical release. Geometric screens are not allowances. Do not replace proven fit with lower tolerance. Reject any requirement to force an intact bore, trim stock or borrow friction into a rigid stop.'},
  tested_on_hardware=False,hardware_or_firmware_writes=0,remote_writes=0
 ),indent=2,allow_nan=False))
if __name__=='__main__':main()
