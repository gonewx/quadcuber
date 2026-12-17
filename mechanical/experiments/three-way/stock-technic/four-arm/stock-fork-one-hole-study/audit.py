#!/usr/bin/env python3
"""Original R/L, one real OEM hole back.  No tray or original first-bite replay."""
import argparse,hashlib,importlib.util,itertools,json,math,sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
BASE="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
EPS=1e-6
H=28.; SEAM=H/3.; DISK=H*math.sqrt(2)
TOL=(.12,1.25,2.,.4) # abs V, W, world U roll, independent per tire W walk; not LEGO tolerance
ARMS={'R':(1,0),'L':(-1,167)}
def load(base):
 rows=[line.split('  ',1) for line in (HERE/'SOURCE-SHA256SUMS').read_text().splitlines()]
 for sh,rel in rows: assert hashlib.sha256((base/rel).read_bytes()).hexdigest()==sh,rel
 assert {p.name for p in (base/'mechanical/parts').glob('*.dat')}=={Path(q).name for _,q in rows if q.startswith('mechanical/parts/')}
 s=importlib.util.spec_from_file_location("reposition_native",base/'mechanical/candidate.py')
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 assert m.LDU_MM==.4 if hasattr(m,'LDU_MM') else True
 return m

def clip(poly,k,level,s):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  u,v=s*(a[k]-level),s*(b[k]-level)
  if u>=0:out.append(a)
  if u*v<0:out.append(a+(b-a)*(u/(u-v)))
 return out

def recthit(T,l,h,strict=True):
 eps=EPS if strict else 0.
 lo,hi=l+eps,h-eps
 ix=np.flatnonzero(np.all(T.max(axis=1)>=lo,axis=1)&np.all(T.min(axis=1)<=hi,axis=1))
 best=None
 for i in ix:
  s=list(T[i])
  for k in range(3):
   s=clip(clip(s,k,lo[k],1),k,hi[k],-1)
   if not s:break
  if s:
   v=np.mean(s,axis=0)
   if not strict:return(int(i),v.tolist())
   gap=float(np.minimum(v-l,h-v).min())
   if best is None or gap>best[0]:best=(gap,int(i),v.tolist())
 return best

def rU(a):
 c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
 return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def into_layer_T(T,a):
 c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
 return T@np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def moveN(T,dv,dw,phi,walk=0.):
 return T@rU(phi).T+[0.,dv,dw+walk]

def native_points(m):
 P=dict(enumerate(m.state_parts({}),1))
 holes=sorted(set(int(x.split()[4]) for x in m.files['32524.dat'] if x.endswith('beamhole.dat') and x.startswith('1 '))|{60})
 assert holes==list(range(-60,61,20))
 tracks={}
 for arm,(s,b) in ARMS.items():
  assoc={}; maps=[]
  for carrier,nose,pin,axle,tyre in [(121,(137,145),142,139,145),(129,(146,154),151,148,154)]:
   carrier,pin,axle,tyre=map(lambda a:a+b,(carrier,pin,axle,tyre)); l,h=[i+b for i in nose]
   assert [P[i].name for i in (carrier,pin,axle,tyre)]==['32524.dat','32054.dat','4519.dat','50945_nominal.dat']
   body=P[carrier]; shift= -body.rot[:,2]*8
   assert np.sign(shift[0])==s
   stations=np.array([body.pos*.4+body.rot[:,2]*z*.4 for z in holes])
   info=dict(carrier=carrier,station_local_z_LDU=holes,shift_mm=shift.tolist(),native_physical_stations=[])
   for i in range(l,h+1):assoc[i]=shift/8
   for pinid,before,after in ((pin,60,40),(axle,40,20)):
    p=P[pinid]; ctr=p.pos*.4; ctr[2]=0
    assert np.allclose(ctr,stations[holes.index(before)],atol=1e-8)
    assert np.allclose(ctr+shift,stations[holes.index(after)],atol=1e-8)
    assert np.allclose(abs(p.rot[:,0]),abs(body.rot[:,1]),atol=1e-8)
    info['native_physical_stations'].append(dict(id=pinid,old_local_Z_LDU=before,new_local_Z_LDU=after,
         old_world_axis_point_mm=ctr.tolist(),new_world_axis_point_mm=(ctr+shift).tolist()))
   maps.append(info)
  A={i:(p.name,m.world(p),assoc.get(i,np.zeros(3))) for i,p in P.items()if p.arm==arm and p.head}
  assert len(A)==73 and len(assoc)==18 and sum(n=='50945_nominal.dat' for n,*_ in A.values())==2
  tracks[arm]=(A,maps)
 # Count the accepted four original 39790 from unchanged retained base, not the 668 wing-only list.
 frames=[p.pos.astype(float).tolist() for p in m.retained_base() if p.name=='39790.dat']
 assert len(frames)==4
 return tracks,frames

def full_box(A,q):
 # For every true triangle, conservative sup displacement for every error in the independent box.
 # If a triangle can reach |W|>=seam, prove separation from the exact quarter-turn union disk.
 dv,dw,phi,walk=TOL;a=math.radians(phi);s=math.sin(a);c=1.-math.cos(a)
 out={}
 for i,(name,T0,d) in A.items():
  T=T0+q*d
  soft=name=='50945_nominal.dat'
  Y=np.abs(T[...,1]);Z=np.abs(T[...,2])
  bw=dw+(walk if soft else 0.)+Z*c+Y*s
  bv=dv+Y*c+Z*s
  lo=np.column_stack((T[...,0].min(1),(T[...,1]-bv).min(1)))
  hi=np.column_stack((T[...,0].max(1),(T[...,1]+bv).max(1)))
  rho0=np.linalg.norm(np.maximum(0.,np.maximum(lo,-hi)),axis=1)
  for side in (-1,1):
   zgap=SEAM-(side*T[...,2]+bw).max(1)
   rgap=rho0-DISK
   # Either a strict W-separation or a radial separation is sufficient; use the larger lower bound.
   value=np.maximum(zgap,rgap); j=int(np.argmin(value)); k=f'{side}:{("soft" if soft else "hard")}'
   if k not in out or out[k]['sufficient_lower_bound_mm']>value[j]:
    out[k]=dict(sufficient_lower_bound_mm=float(value[j]),id=i,oem=name,triangle=j,
         axial_bound_mm=float(zgap[j]),radial_bound_mm=float(rgap[j]),
         all_parameter_domain_and_full_signed_quarter_half_union_clear=bool(value[j]>0))
 return out

def layer_bounds(side,h=H):
 lo=np.array([-h,-h,SEAM if side==1 else -H]);hi=np.array([h,h,H if side==1 else -SEAM])
 return lo,hi

def projCandidates(A,q,dv,dw,phi,side):
 d={}
 lo,hi=layer_bounds(side)
 for i,(name,T,x) in A.items():
  soft=name=='50945_nominal.dat';z=np.sign(dw)*TOL[3] if soft else 0.
  T=moveN(T+q*x,dv,dw,phi,z)
  keep=(T[...,2].max(1)>lo[2])&(T[...,2].min(1)<hi[2])
  G=T[keep]; ix=np.flatnonzero(keep)
  if not len(G):continue
  r=np.linalg.norm(np.maximum(0.,np.maximum(G[...,:2].min(1),-G[...,:2].max(1))),axis=1)
  d[i]=(name,G[r<=DISK+1e-10],ix[r<=DISK+1e-10])
 return {i:x for i,x in d.items() if len(x[1])}

def occ(A,side,angle,extra=0.,strict=True):
 l,h=layer_bounds(side,H+extra)
 # Extra is rotation bound in radial plane only, not W.
 for i,(n,T,j) in A.items():
  G=into_layer_T(T,angle)
  w=recthit(G,l,h,strict)
  if w:
   ix=w[-2];p=w[-1];world=into_layer_T(np.array(p),-angle)
   return dict(id=i,part=n,triangle=int(j[ix]),world_point_mm=world.tolist(),layer_point_mm=p,
               cube_angle_deg=angle,angle_applied_about_W=True,minimum_strict_interior_depth_mm=w[0] if strict else None)
 return None

def first(A,side,sign):
 # Four-fold square permits reducing quarter and half signed sweeps to first 90 degrees.
 if not A:return dict(state='NO_TRIANGLE_POTENTIALLY_IN_DISK_AND_W_SLAB')
 ang=np.arange(0.,90.+.125,.25)
 checked=[]
 def interval(l,h,depth=0):
  mid=(l+h)/2; ext=2*DISK*math.sin(math.radians((h-l)/4))
  if occ(A,side,sign*mid,ext,False) is None:return None
  if depth==10:return [l,h]
  return interval(l,mid,depth+1) or interval(mid,h,depth+1)
 for i,t in enumerate(ang):
  val=occ(A,side,sign*t)
  if val:
   early=0. if not checked else checked[0][0]
   if not checked and i:
    early=float(ang[i-1])
   return dict(first_strict_sample_deg=sign*float(t),continuous_true_clear_before_abs_deg=early,
     sampled_interval_deg=.25,native_witness=val,range_scope="same sequence for first signed 90 and 180 due to the ideal solid square")
  if i+1<len(ang) and not checked:
   w=interval(t,ang[i+1])
   if w:checked.append(w)
 return dict(state='NO_STRICT_SAMPLE_AT_0p25_DEG',may_touch_start_interval_abs_deg=checked[0] if checked else None)

def target_tires(A,q,arm,dv=0.,dw=0.,roll=0.):
 s=ARMS[arm][0];l=np.array([SEAM if s==1 else -H,-H,-H]);h=np.array([H if s==1 else -SEAM,H,H])
 out=[]
 for i,(part,T,d) in A.items():
  if part!='50945_nominal.dat':continue
  G=moveN(T+q*d,dv,dw,roll)
  ti=recthit(G,l,h)
  side=np.sign(np.mean(G[...,1]))
  gap=None
  for j in np.flatnonzero(np.all(G[...,[0,2]].max(1)>=l[[0,2]],axis=1)&np.all(G[...,[0,2]].min(1)<=h[[0,2]],axis=1)):
   poly=list(G[j])
   for k in (0,2):
    poly=clip(clip(poly,k,l[k],1),k,h[k],-1)
    if not poly:break
   if poly:
    for p in poly:
     r=float(side*p[1]-H)
     if gap is None or r<gap[0]:gap=(r,int(j),p.tolist())
  out.append(dict(id=i,part=part,strict_target_contact_model_intersection=ti,
             signed_normal_gap_within_finite_UW_footprint=gap))
 return out

def target_box_proof(A,q,arm):
 s=ARMS[arm][0]
 l=np.array([SEAM if s==1 else -H,-H,-H]); h=np.array([H if s==1 else -SEAM,H,H])
 dv,dw,phi,walk=TOL; a=math.radians(phi); c=1.-math.cos(a); sn=math.sin(a)
 o=[];hard=[]
 for i,(part,T,d) in A.items():
  G=T+q*d
  Y=float(np.max(abs(G[...,1]))); W=float(np.max(abs(G[...,2])))
  soft=part=='50945_nominal.dat'
  b=np.array([0.,dv+c*Y+sn*W,dw+(walk if soft else 0.)+c*W+sn*Y])
  if soft:
   o.append(dict(id=i,full_bounded_motion_from_box_UVW_mm=b.tolist(),
    eroded_target_real_mesh_witness=recthit(G,l+b,h-b),
    expanded_target_real_mesh_witness=recthit(G,l-b,h+b,False)))
  else:
   hard.append(dict(id=i,oem=part,expanded_box_intersection=recthit(G,l-b,h+b,False)))
 return dict(tire=o,all_71_hard_against_static_own_expanded_box_clear=not any(j['expanded_box_intersection'] for j in hard),
    hard_expanded_box_candidates=[j for j in hard if j['expanded_box_intersection']])

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);args=p.parse_args()
 M=load(args.base.resolve()); A,frames=native_points(M)
 out=dict(native_snapshot=BASE,status="HOLD_one_oem_hole_improves_neighbor_clearance_but_loses_both_tire_contacts",
  comparison="unchanged stock tire 50945/42610, stock 32449 double cheeks, 32062, 32054, 4519, 32123a, unchanged carrier 32524 and same initial factory poses",
  axis="U=X positive toward R, V=Y positive down, W=Z toward F; both neighboring outer slabs rotate about axis W",
  degree_domain="neighboring F/B nominal ideal solid 56 cube layer at every signed angle in 0 to 90 or 180; workhead parked roll 0 with stress",
  TOL=dict(V_mm=TOL[0],W_mm=TOL[1],world_U_roll_degrees=TOL[2],per_tire_independent_W_walk_mm=TOL[3]),
  no_actual_lego_tolerances_or_force_proven=True,source_geometry_proof_only=True,
  no_tray_subject_no_first_bite_replay_no_hardware_command=True,frames_39790_before=len(frames),frames_39790_after=len(frames),retained_original_39790_centers_mm=(np.asarray(frames)*.4).tolist(),added_oem_budget={},same_stock_actuator_and_same_model_jaw_q0_fixed=True,
  results={})
 for arm,(parts,maps) in A.items():
  old=full_box(parts,0); new=full_box(parts,8)
  assert all(u['sufficient_lower_bound_mm']>0 for u in new.values()),(arm,new)
  comp=dict(carrier_positions=maps,original_whole_73_robust_lower=old,reposition_whole_73_robust_lower=new,
     nominal_target_faces_unchanged=target_tires(parts,0,arm),nominal_target_faces_after_one_true_hole=target_tires(parts,8,arm),
     new_position_full_shared_error_box_target_contact=target_box_proof(parts,8,arm),
     exact_old_witnesses=[],unbuilt_intermediate_diagnostics={})
  assert all(q['strict_target_contact_model_intersection'] for q in comp['nominal_target_faces_unchanged'])
  assert not any(q['strict_target_contact_model_intersection'] for q in comp['nominal_target_faces_after_one_true_hole'])
  for ds,ws,ps in itertools.product((-1,1),repeat=3):
   dv,dw,ph=ds*TOL[0],ws*TOL[1],ps*TOL[2]
   for si in (-1,1):
    if si!=ws:continue
    b=projCandidates(parts,0,dv,dw,ph,si)
    if not b:continue
    row=dict(delta_V_W_mm=[dv,dw],roll_about_U_deg=ph,neighbor_W_sign=si,turn_paths={str(sg):first(b,si,sg)for sg in (-1,1)})
    if any('first_strict_sample_deg' in x for x in row['turn_paths'].values()):
     row['same_error_reposition_robust_verified_using_whole_box']=True
     comp['exact_old_witnesses'].append(row)
  assert comp['exact_old_witnesses']
  assert not any(j['expanded_target_real_mesh_witness'] for j in comp['new_position_full_shared_error_box_target_contact']['tire'])
  for x in (2.,3.,4.,5.,6.,7.):
   comp['unbuilt_intermediate_diagnostics'][str(x)]=dict(no_nominal_mount_on_direct_old_carrier=True,
    conservative_nearest_W_clearance=min(j['sufficient_lower_bound_mm']for j in full_box(parts,x).values()),
    full_box_target_contact=target_box_proof(parts,x,arm),
    finite_nominal_face_tire_gaps={str(z['id']):z['signed_normal_gap_within_finite_UW_footprint'][0] for z in target_tires(parts,x,arm)})
  out['results'][arm]=comp
 print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
