#!/usr/bin/env python3
"""Same-pressure stock 4 mm relocation: actual hole axes, thin cheek, and shoulder fits."""
import argparse,hashlib,functools,importlib.util,io,json,math,subprocess,sys,zipfile
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
BASE="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
STOCK="c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f"
ZPATH="mechanical/experiments/three-way/stock-technic/turntable/gearless/ldraw/15462.zip"
ZSHA="6b01d94ea50ef1c002757fa153d96d1457ce103a3e780396144ad96597d86d85"
DATSHA="9c3f45c66ed94b70b7a308a24c22e3d79ce0da0d8d3451a05dbc01485c853edd"
EPS=1e-7
TOL=(.12,1.25,2.,.4)
DISK=28*math.sqrt(2); SEAM=28/3

def sha(b):return hashlib.sha256(b).hexdigest()
def load(b,s):
 for row in (HERE/'SOURCE-SHA256SUMS').read_text().splitlines():
  digest,rel=row.split('  ',1); assert sha((b/rel).read_bytes())==digest,rel
 assert len(list((b/'mechanical/parts').glob('*.dat')))==4
 spec=importlib.util.spec_from_file_location('authored_stock_variant',b/'mechanical/candidate.py')
 M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
 z=subprocess.check_output(['git','-C',str(s),'show',f'{STOCK}:{ZPATH}'])
 assert sha(z)==ZSHA
 with zipfile.ZipFile(io.BytesIO(z)) as zp:
  a=zp.read('parts/15462.dat');assert sha(a)==DATSHA
  M.files['15462.dat']=a.decode().splitlines()
  assert all(n.replace('p/','') in M.files for n in zp.namelist() if n.startswith('p/'))
 return M

def prep(T):
 return (T,T.min(1),T.max(1),T[:,1]-T[:,0],T[:,2]-T[:,0])

def line_hit(T,Q):
 P,l,h,e1,e2=Q
 for i,f in enumerate(T):
  cand=np.flatnonzero(np.all((l<=f.max(0)+EPS)&(h>=f.min(0)-EPS),axis=1))
  if not len(cand):continue
  for j,a in enumerate(f):
   d=f[(j+1)%3]-a
   c=np.cross(d,e2[cand]);det=np.einsum('ij,ij->i',e1[cand],c); div=np.where(abs(det)>EPS,det,1.)
   sd=a-P[cand,0];u=np.einsum('ij,ij->i',sd,c)/div
   group=np.flatnonzero((abs(det)>EPS)&(u>EPS)&(u<1-EPS))
   if not len(group):continue
   g=np.cross(sd[group],e1[cand[group]]);v=g@d/div[group]
   t=np.einsum('ij,ij->i',e2[cand[group]],g)/div[group]
   sel=np.flatnonzero((v>EPS)&(u[group]+v<1-EPS)&(t>EPS)&(t<1-EPS))
   if len(sel):
    ix=int(sel[0])
    return int(i),int(cand[group[ix]]),(a+t[ix]*d).tolist()
 return None

def strict(A,B):
 if np.any(np.minimum(A.max((0,1)),B.max((0,1)))-np.maximum(A.min((0,1)),B.min((0,1)))<=EPS):return None
 q=line_hit(A,prep(B))
 if not q:
  r=line_hit(B,prep(A))
  if r:q=(r[1],r[0],r[2])
 return q if q is None else dict(new_triangle=q[0],old_triangle=q[1],world_mm=q[2])

def ray_mesh(src,D,T):
 P,_,_,e1,e2=prep(T)
 E=np.cross(D,e2);det=np.einsum('ij,ij->i',e1,E)
 div=np.where(abs(det)>EPS,det,1.)
 O=src-P[:,0];u=np.einsum('ij,ij->i',O,E)/div
 q=np.cross(O,e1);v=q@D/div; t=np.einsum('ij,ij->i',e2,q)/div
 ix=(abs(det)>EPS)&(u>=-EPS)&(v>=-EPS)&(u+v<=1+EPS)&(t>0.)
 return np.unique(np.round(t[ix],7)).tolist()

def clip(poly,k,p,side):
 a=[]
 for x,y in zip(poly,poly[1:]+poly[:1]):
  u,v=side*(x[k]-p),side*(y[k]-p)
  if u>=0.:a.append(x)
  if u*v<0.:a.append(x+(y-x)*(u/(u-v)))
 return a

def tire_gap(T,side):
 s=np.sign(T[...,1].mean())
 q=[]
 for f in T:
  p=list(f)
  for k,l,h in [(0,SEAM if side>0 else -28,28 if side>0 else -SEAM),(2,-28,28)]:
   p=clip(clip(p,k,l,1),k,h,-1)
   if not p:break
  if p:q.extend(s*x[1]-28 for x in p)
 return min(q)

def robust(parts):
 dv,dw,phi,walk=TOL
 a=math.radians(phi);s=math.sin(a);c=1.-math.cos(a)
 out={}
 for i,(o,T) in parts.items():
  tire=o=='50945_nominal.dat'
  Y=np.abs(T[...,1]);Z=np.abs(T[...,2])
  bw=dw+(walk if tire else 0.)+Z*c+Y*s;bv=dv+Y*c+Z*s
  l=np.column_stack((T[...,0].min(1),(T[...,1]-bv).min(1)))
  h=np.column_stack((T[...,0].max(1),(T[...,1]+bv).max(1)))
  rr=np.linalg.norm(np.maximum(0.,np.maximum(l,-h)),axis=1)-DISK
  for side in (-1,1):
   z=SEAM-(side*T[...,2]+bw).max(1);q=np.maximum(rr,z); j=int(np.argmin(q))
   k=f'{side}:{"soft" if tire else "hard"}'
   if k not in out or out[k]['lower_bound_mm']>q[j]:
    out[k]=dict(id=i,part=o,triangle=j,lower_bound_mm=float(q[j]),lower_W_mm=float(z[j]),lower_radius_mm=float(rr[j]))
 return out

def pose(M,n,O,R):
 assert np.linalg.det(R)>.999999
 return n,(M.mesh(n)@R.T)*.4+O

def hits(entry,L):
 a,T=entry
 return [dict(old_id=i,old_part=b,**z) for i,(b,H) in L.items() if (z:=strict(T,H)) is not None]

def points(M,P,j,d):
 a=P[j]
 O,R=a.pos*.4,a.rot
 X=1 if O[0]>0 else -1
 b=167 if X<0 else 0
 low=(j-b)==121
 U,V,W=R[:,2],R[:,0],R[:,1]
 oldnose=range((137 if low else 146)+b,(146 if low else 155)+b)
 move=np.array([X*d,0.,0.])
 at=lambda u,v,w:O+U*u+V*v+W*w
 rows=dict(j=j,b=b,X=X,low=low,U=U,V=V,W=W,move=move,oldnose=oldnose,at=at,R=R)
 rows['old']= {i:(a.name,M.world(a)) for i,a in P.items() if a.arm==P[j].arm and a.head}
 rows['move']=move
 return rows

def direct(M,P,j):
 q=points(M,P,j,0.)
 (b,low,U,V,W,X)=(q[k] for k in ('b','low','U','V','W','X'))
 T=M.world(P[j])
 out=[]
 for i in ((139,142) if low else (148,151)):
  p=P[i+b];r=p.pos*.4;r[2]=0.
  orig=ray_mesh(r-20*W,W,T);assert not orig
  for d in (4.,4.5,5.):
   a=np.array([X*d,0.,0.]);z=ray_mesh(r+a-20*W,W,T)
   hit=strict(M.world(p)+a,T)
   assert len(z)>=2 and z[0]<20<z[-1] and hit,(j,i,z,hit)
   out.append(dict(jaw=j,moved_shaft=i+b,part=p.name,world_U_only_mm=X*d,
       nominal_axis_original_ray_intersections=orig,offset_axis_ray_hits_over_20mm_origin=z,strict_native_hit=hit))
 return out

def shoulder_patch(M):
 def cross(a,b):return float(a[0]*b[1]-a[1]*b[0])
 def area(p):return sum(cross(a,b)for a,b in zip(p,p[1:]+p[:1]))/2 if len(p)>2 else 0.
 def tri_clip(p,q):
  q=q if area(q)>=0 else q[::-1]
  for a,b in zip(q,q[1:]+q[:1]):
   zz=[]
   for x,y in zip(p,p[1:]+p[:1]):
    u,v=cross(b-a,x-a),cross(b-a,y-a)
    if u>=0:zz.append(x)
    if u*v<0.:zz.append(x+(y-x)*u/(u-v))
   p=zz
   if not p:break
  return p
 n=M.mesh('6536.dat')*.4
 k=M.mesh('15462.dat')*.4@np.diag([-1.,1.,-1.])+[15.2,0.,0.]
 masks=[np.flatnonzero(np.all(abs(t[...,0]+4)<EPS,axis=1))for t in (n,k)]
 values=[]
 for i in masks[0]:
  for j in masks[1]:
   p,q=n[i,:,1:].tolist(),k[j,:,1:].tolist()
   p=list(map(np.asarray,p));q=list(map(np.asarray,q))
   w=abs(area(tri_clip(p,q)))
   if w>EPS: values.append((w,int(i),int(j)))
 assert len(values)>0
 return dict(nominal_one_sided_U_shoulder_true_contact_patch_sum_mm2=sum(z[0]for z in values),
      exact_largest_witness_area_and_ids=max(values),opposite_end_no_positive_cap_shown=True)

def fork_frame(M,P,j,layout):
 # Keep V and W exactly at the original value. Use equal diagonal distance for both guide studs.
 near=layout==20
 L=24. if near else 32.
 j0=P[j].rot[:,2]
 d=L*abs(j0[0])-math.sqrt(layout**2-(L*j0[1])**2)
 Q=points(M,P,j,d)
 b,low,U,V,W,X,a,R,move=(Q[k] for k in ('b','low','U','V','W','X','at','R','move'))
 rm={j,(160 if low else 162)+b}
 pin0=(139 if low else 148)+b
 rm.update(range(pin0,pin0+4))
 old={i:(n,T+(move if i in Q['oldnose'] else 0.))for i,(n,T) in Q['old'].items()if i not in rm}
 # Shared actual source part variants. 32523 at u=-8 keeps both old pivots, 41677 has two stock keyed eyes 8 mm apart.
 fixed={'short-32523':pose(M,'32523.dat',a(-8,0,0),R)}
 for z in (-10.,10.):
  fixed[f'rail41677-{z}']=pose(M,'41677.dat',a(16,0,z)+move,R)
 body=[]
 def assemble(root,pin,w,sign,shafts=True):
  A=a(root,0,w);B=a(pin,0,w)+move
  u=(B-A)/layout
  assert np.isclose(np.linalg.norm(u),1.)
  v=np.cross(W,u)*sign;t=np.cross(u,v);R1=np.column_stack([u,v,t]); Xn=[A-8*v,B-8*v]
  K={'root6536':pose(M,'6536.dat',Xn[0],R1),'nose6536':pose(M,'6536.dat',Xn[1],R1)}
  H={}
  if shafts:
   # Native longitudinal axle with true stop starts at root shoulder -4 measured from root eye,
   # native local X=+19.2mm seat, X=-19.8mm opposite tip. Finite extents checked below.
   O=Xn[0]+15.2*u;S=np.column_stack([-u,v,-t])
   H['U15462']=pose(M,'15462.dat',O,S)
   R2=np.column_stack([v,t,u]);dist=[(8.,'3713.dat'),(16.,'3713.dat'),(22.,'32123a.dat')]if layout==28 else [(8.,'3713.dat'),(14.,'32123a.dat')]
   for x,n in dist:H[f'spacer{x}']=pose(M,n,Xn[0]+x*u,R2)
   go=-math.copysign(1,w)*W;Qw=np.column_stack([-go,V,np.cross(-go,V)])
   for label,D in [('root',A),('nose',B)]:
    face=D+math.copysign(4.,w)*W
    H[f'{label}W15462']=pose(M,'15462.dat',face+19.2*go,Qw)
  data=dict(root_axis_world_mm=A.tolist(),new_axis_world_mm=B.tolist(),shaft_world=u.tolist(),
     matching_two_eye_centres_distance_mm=float(np.linalg.norm(B-A)),w_local_center_mm=w,index_flip=sign,
     native_stack_part_u_axis_faces_mm=[[-4.,4.],[layout-4.,layout+4.]],
     same_upper_lower_target_face_pressure_geometry_only=True)
  return data,K,H
 for root,pin in ((-8,16),(0,24))if near else ((-16,16),(-8,24)):
  rows=[]
  for w in (-28,-24,-20,-16,16,20,24,28)if near else (-20,-16,16,20):
   for s in (-1,1):
    data,K,H=assemble(root,pin,w,s,not near)
    check={k:hits(v,old) for k,v in K.items()}
    add={k:hits(v,old)for k,v in H.items()}
    data.update(block_only_nonmating_vs_old=check,
                shaft_and_distance_pack_vs_old_must_not_hit_unrelated_geometry=add)
    rows.append(data)
  body.append(dict(root_local_u_mm=root,moved_old_nose_hole_local_u_mm=pin,states=rows))
 # Narrow fixture reference: symmetric actual compact w16 side positions and explicit axis/collars; it is rejected.
 data={}
 if not near:
  for root,pin in ((-16,16),(-8,24)):
   w=(-16 if root==-16 else 16)*(1 if low else -1)
   s=-1 if low else 1
   D,K,H=assemble(root,pin,w,s)
   data.update({f'{root}.{n}':z for n,z in (K|H).items()})
  envelope=robust(old|fixed|data)
 else:envelope=None
 row=dict(jaw=j,tested_pure_world_U_mm=float(X*d),nominal_unchanged_tire_Y_press_plane_gap_mm_proof=[
     dict(id=i,original=tire_gap(Q['old'][i][1],X),reference_with_exact_V_unchanged=tire_gap(old[i][1],X))
       for i in Q['oldnose']if Q['old'][i][0]=='50945_nominal.dat'],
     candidate_removed_old_ids=sorted(rm),short_rails_no_intended_old_pin_installed={
     k:hits(v,old)for k,v in fixed.items()if '41677' in k},
     roots=body,compatibility_reference_nearest_neighbor_under_shared_full_error_box_mm=envelope)
 if near and j==121:assert all(z['block_only_nonmating_vs_old']['root6536'] for z in body[1]['states'])
 if not near and j==121:
  assert any(not any(z['block_only_nonmating_vs_old'].values())for z in body[0]['states'])
  assert any(not any(z['block_only_nonmating_vs_old'].values()) and
     z['shaft_and_distance_pack_vs_old_must_not_hit_unrelated_geometry']['U15462'] for z in body[0]['states'])
 assert all(abs(i['original']-i['reference_with_exact_V_unchanged'])<1e-9 for i in row['nominal_unchanged_tire_Y_press_plane_gap_mm_proof'])
 return row, dict(removed=rm,nose=Q['oldnose'],move=move,introduced=fixed|data)

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True);v=p.parse_args()
 M=load(v.base.resolve(),v.stock.resolve());P=dict(enumerate(M.state_parts({}),1))
 assert [P[i].name for i in (121,129,288,296)]==['32524.dat']*4
 frames=sum(p.name=='39790.dat'for p in M.retained_base());assert frames==4
 h=n=M.mesh('15462.dat')*.4
 assert np.allclose([h[...,0].min(),h[...,0].max()],[-19.8,20])
 combo={}
 frames_out={}
 for l in (20,28):
  frames_out[str(l)]=[]
  props=[]
  for j in (121,129):
   rr,p0=fork_frame(M,P,j,l);frames_out[str(l)].append(rr);props.append((j,p0))
  if l==28:
   H={i:(p.name,M.world(p))for i,p in P.items()if p.arm=='R'and p.head}
   combo=dict(original=robust(H))
   for j,q in props:
    for i in q['removed']:H.pop(i)
    for i in q['nose']:
     if i in H:H[i]=(H[i][0],H[i][1]+q['move'])
    H.update({f'{j}.{k}':v for k,v in q['introduced'].items()})
   combo['rejected_bilateral_same_pressure_full_head']=robust(H)
 out=dict(status="HOLD: Same-pressure 4mm with real parts: direct web and selected root/shoulder assemblies rejected",
  orig=BASE,stockDated=STOCK,stock15462zipSHA256=ZSHA,actual_stock_nose_unchanged=True,
  scopes=["direct reading from four original forks","R lower/upper stock interface coupon only; L reflected experimental case isn't claimed fit",
    "whole R rotating original meshes plus candidate bits are combined only to bound theoretical F/B neighboring turn clearance, not to approve a collision-free mount"],
  existing_and_proposal_39790=[frames,frames],
  W15462=dict(tip_stop_axis_total_mm=39.8,native_stop_face_minus_free_tip_mm=39.0,shoulder_max_diameter_mm=6.4,
   second_hard_stop_for_each_axis_still_required=True,single_OEM_axle_legal_side_centres_with_41677_W8_12_and_6536_halfwidth_4_mm=[16.,20.],
   Ceye_outboard_bore_shoulder_span_at_W24_mm=40.,cap_or_ring_friction_not_used_as_stop=True,
   two_coaxial_shafts_cannot_share_old_W_drive_bore=True),
  direct=[x for j in (121,129,288,296)for x in direct(M,P,j)],
  fixtures=frames_out,full_R_with_both_original_noses_horizontal_restagger_and_candidate_hardware=combo,
  native_15462_6536_shoulder=shoulder_patch(M),
  finite_box_inputs_labelled_model_only=dict(abs_V_mm=TOL[0],abs_W_mm=TOL[1],abs_world_U_roll_deg=TOL[2],abs_tire_axial_walk_mm=TOL[3]),
  no_tray_no_device_no_drive_change=True)
 print(json.dumps(out,indent=2, sort_keys=True))
if __name__=="__main__":main()
