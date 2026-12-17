#!/usr/bin/env python3
"""45590 two-key cross-W face-pad, with new rocker ratio but unchanged input and pivots."""
import argparse,hashlib,json,math,subprocess
from pathlib import Path

import numpy as np

import geometry as G
from face_helpers import face_area

S='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
PFX='mechanical/experiments/three-way/stock-technic/four-arm/'
BEAM=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
AXW=np.array([[0.,0.,1.],[0.,-1.,0.],[1.,0.,0.]])
# Canonical x towards cube, y outward from cube face, z along ±W. All 4x index matrices proper.
BRACKET=np.column_stack([[-1.,0.,0.],[0.,0.,1.],[0.,1.,0.]])
I=np.eye(3)
OLDREMOVE={137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152,153,154,159,160,161,162}
def sha(B):return hashlib.sha256(B).hexdigest()
def git(P,*arg):return subprocess.check_output(['git','-C',str(P),*arg])
def Z(a):
 c,s=math.cos(a),math.sin(a)
 return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def load(base,src):
 M=G.load(base)
 names=json.loads(git(src,'show',f'{S}:{PFX}asset-sources.json'))
 used={}
 for n in sorted(names):
  B=git(src,'show',f'{S}:{PFX}ldraw/{n}')
  assert names[n]['sha256']==sha(B)
  M.files[n]=B.decode('utf-8-sig').splitlines()
  used[PFX+'ldraw/'+n]=sha(B)
 n=PFX+'b2/ldraw/24316.dat'
 B=git(src,'show',f'{S}:{n}')
 assert sha(B)=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
 M.files['24316.dat']=B.decode().splitlines()
 used[n]=sha(B)
 for n in ['45590.dat','24316.dat','32316.dat','41677.dat','3705.dat','32524.dat','3673.dat']:
  assert len(M.mesh(n))>0
 return M,used
def mk(M,n,pos,r):
 assert abs(float(np.linalg.det(r))-1)<1e-9
 return n,M.mesh(n)*.4@r.T+pos
def beta(x):
 D=math.hypot(x-64.,32.)
 return math.atan2(-32.,x-64.)+math.acos((D*D+24.**2-40.**2)/(2*24.*D))
def build(M,f,tip):
 assert f>=0 and f<=1 and tip in (40,48)
 P={i:p for i,p in enumerate(M.state_parts({'R':(f*M.m.OPEN_S,0.)}),1) if p.arm=='R'}
 X=P[156].pos*.4
 angle=beta(X[0])
 old={i:(p.name,M.world(p))for i,p in P.items() if i not in OLDREMOVE}
 added={}
 data={}
 for sg,u,o,j,key in [(1.,121,159,160,'bottom'),(-1.,129,161,162,'top')]:
  # Native closed 32524 radius follows old angle; replace pose to drive revised output.
  Ax=np.array([64.,32.*sg,0.])
  # Lower jaw world x points inward, lower outward +V; upper flips z for proper orientation.
  J=Z(angle*sg)@np.diag([-1.,sg,-sg])
  j0=np.array([0.,0.,0.]); pivot=(P[u].pos*.4)
  assert np.allclose(pivot,Ax)
  # new arm uses unchanged central beam at pivot, private cross orientation about actual W
  Cmat=np.column_stack([J[:,1],J[:,2],J[:,0]])
  assert np.linalg.det(Cmat)>0
  added[str(u)+'-existing-rocker-reindexed']=mk(M,'32524.dat',Ax,Cmat)
  old.pop(u)
  def add(i,n,t,r):
   added[key+'-'+i]=mk(M,n,Ax+J@t,J@r)
  for wi in (-1.,1.):
   w=int(wi)
   for x0 in (16.,24.):
    add(f'root-strut-{int(x0)}-{w}','41677.dat',np.array([x0,0.,14.*w]),BRACKET)
   # 5L stock rail has five real circular axes u16,24,32,40,48.
   add(f'pad-side-rail-{w}','32316.dat',np.array([32.,8.,8.*w]),BEAM)
  for x0 in (16.,24.):
   add(f'root-long-axle-{int(x0)}','3705.dat',np.array([x0,0.,0.]),AXW)
   add(f'upper-root-link-axle-{int(x0)}','3705.dat',np.array([x0,8.,0.]),AXW)
  add('two-eye-pad','45590.dat',np.array([tip-8.,8.,0.]),I)
  # Heads opposite: each at one fixed end; existence of a second shaft-end stop is checked separately.
  for idx,xi in enumerate((tip-8.,float(tip))):
   flip=1 if idx==0 else -1
   R=AXW if flip==1 else AXW@np.diag([-1.,1.,-1.])
   add(f'pad-key-{idx}','24316.dat',np.array([xi,8.,.8*flip]),R)
  H=Ax+J@[-24.,0.,0.]
  Rvec=(H-X);Rvec[2]=0.;Rvec/=np.linalg.norm(Rvec)
  assert abs(np.linalg.norm(H-X)-40.)<=1e-9
  Ln=np.column_stack([np.cross([0.,0.,1.],Rvec),[0.,0.,1.],Rvec])
  assert np.linalg.det(Ln)>0.
  lv=P[o].pos[2]*.4
  Qpos=X+16.*Rvec+[0,0,lv]
  added[key+'-push-link']=mk(M,'32524.dat',Qpos,Ln)
  jp=P[j]
  jp0=H+[0.,0.,jp.pos[2]*.4]
  added[key+'-new-position-old-link-pin']=mk(M,jp.name,jp0,jp.rot)
  data[key]=dict(pivot_MM=Ax.tolist(), input_R156_MM=X.tolist(), swing_link_axis_MM=H.tolist(),
    original_pivot_id=122 if sg>0 else 130, original_front_root_local_x_mm=[16,24],
    arm_local_XYZ_matrix_to_world_R=J.tolist(),
    physical_rail_holes_local_X_mm=[16,24,32,40,48],rails_axis_and_pad_eye_direction_local=[0,0,1],
    root_strut_W_faces_outboard_mm=[-16,-12,12,16],two_pad_eyes_local_MM=[[tip-8,8,0],[tip,8,0]])
 old |= added
 return angle,data,old,added
def gap(T,s,face='target'):
 # Clip original triangle surfaces to ideal R target layer face projection; interior depth means modeled
 # intrusion of rigid pad geometry, not contact pressure. Use finite true disc surfaces.
 lo,hi=([G.SEAM,-1e6,-G.SEAM],[28.,1e6,G.SEAM])
 hit=[]
 sx=(T[...,0].max(1)>=lo[0])&(T[...,0].min(1)<=hi[0])&(T[...,2].max(1)>=lo[2])&(T[...,2].min(1)<=hi[2])
 Q=np.flatnonzero(sx)
 for i in Q:
  A=list(T[i])
  for k in [0,2]:
   A=G.clip(G.clip(A,k,lo[k],1),k,hi[k],-1)
   if not A:break
  if A:
   q=min(A,key=lambda p:s*p[1])
   hit.append((float(s*q[1]-28.),int(i),q.tolist()))
 return min(hit) if hit else None
def hits(A,B,H):
 # Identify actual old or new collision without reporting a coarse envelope as a strict point.
 x={}
 for i in A:
  for j in B:
   if i==j:continue
   a,b=H[i][1],H[j][1]
   if np.any(np.minimum(a.max((0,1)),b.max((0,1)))-np.maximum(a.min((0,1)),b.min((0,1)))<=G.EPS):continue
   hit=G.strict(a,b)
   if hit:x[str(i)+' × '+str(j)]=dict(part_ids=[H[i][0],H[j][0]],**hit)
 return x
def model(M,f,tip):
 ang,detail,H,add=build(M,f,tip)
 localGeom={}
 # Native rail walls at local W±4, not an axial flange bond to the pad.
 for k,d in detail.items():
  C=np.array(d['pivot_MM']); R=np.array(d['arm_local_XYZ_matrix_to_world_R'])
  P=(H[k+'-two-eye-pad'][1]-C)@R
  localGeom[k]={}
  for w in (-1,1):
   Q=(H[k+'-pad-side-rail-'+str(w)][1]-C)@R
   index=0 if w>0 else 1
   J=(H[k+'-pad-key-'+str(index)][1]-C)@R
   inward_probes=[]
   if f==0.:
    for h in (0.,.4,.8,1.2):
     V=J-[0.,0.,w*h]
     hard=G.strict(V,Q)
     if hard:
      hard['rail_local_mm']=hard.pop('world_mm')
     inward_probes.append(dict(displacement_inward_mm=h, patch=face_area(V,Q,w*(12.-h)), strict_native_crossing=hard))
    assert inward_probes[2]['patch']['triangle_patch_area_sum_mm2']>13.
    assert inward_probes[3]['strict_native_crossing']
   localGeom[k][str(w)]={'inward_rail_seat_probes_closing_direction_only':inward_probes,'pad_rail_overlap':face_area(P,Q,w*4.),
      'true_molded_shoulder_rail_overlap':face_area(J,Q,w*12.),
      'original_stock_shaft_nominal_W_min_max':np.round([J[...,2].min(),J[...,2].max()],9).tolist(),
      'intended_shoulder_bears_toward_pad_only_not_escape_end_closed':True}
 geometr=dict(beta_deg=math.degrees(ang), input_MM=detail['bottom']['input_R156_MM'],
     details=detail, rails_axial_face_overlap_layout_only=localGeom)
 target={}
 for k,s in [('bottom',1.),('top',-1.)]:
  target[k]=dict(pad_clip=gap(H[k+'-two-eye-pad'][1],s),
   separately_hard_true_target_layer_intrusions={str(i):q for i,(n,T) in add.items() if n!='45590.dat' and (q:=gap(T,s)) and q[0]<-1e-6 and s*np.mean(T[...,1])>0.})
 geometr['ideal_56_target_plane_gaps_mm']=target
 if f==0.:
  old={i for i in H if type(i)==int}
  query=[i for i in add if 'pad-side-rail' in i or 'root-strut' in i or 'push-link' in i]
  # Raw unexpected collision witnesses; do not confuse pad plane checks with the moving rig.
  geometr['earliest_original_body_vs_new_brackets_or_link_strict_crossings']=hits(query,sorted(old),H)
  # Full native R moving envelope but preserve soft pad's independent axial-walk bound.
  # geometry.full_box knows the tag 50945_nominal; use label alias internally only, and restore true ID.
  P={i:('50945_nominal.dat' if n=='45590.dat' else n,T,np.zeros(3)) for i,(n,T) in H.items() if (type(i)==str or i>=121)}
  o=G.full_box(P,0.)
  for row in o.values():
   if row['oem']=='50945_nominal.dat':row['oem']='45590.dat'
  geometr['neighbor_full_signed_quarter_or_half_tolerance_box_conservative_bounds_not_physical_acceptance']=o
  witnesses={}
  for s in (-1,1):
   lo,hi=G.layer_bounds(s)
   hit=next(((i,n,z)for i,(n,T) in add.items() if n!='45590.dat' and 'rail' in i and (z:=G.recthit(T,lo,hi))),None)
   assert hit,(tip,s)
   witnesses[str(s)]=dict(part_id=hit[1],instance=hit[0],angle_deg=0.,strict_interior_minimum_DEPTH_mm=hit[2][0],tri=hit[2][1],world_mm=hit[2][2])
  geometr['neighbor_nominal_start_already_hard_inside_each_signed_layer']=witnesses
  oldP={i:p for i,p in enumerate(M.state_parts({'R':(0.,0.)}),1) if i in (156,159,161)}
  geometr['same_old_intended_link_pin_mesh_pairs_control']={str(i):G.strict(M.world(oldP[i]),M.world(oldP[156])) for i in (159,161)}

 return geometr
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True)
 a=p.parse_args()
 M, assets=load(a.base,a.stock)
 assert sum(n.name=='39790.dat'for n in M.retained_base())==4
 reports={str(tip):[model(M,f,tip)for f in (0.,.5,1.)] for tip in (40,48)}
 out=dict(frozen_source=G.BASE, stock_source=S, stock_native_asset_sha256=assets,
   status='HOLD: no proved closed grip and real retained fit; direct two-eye pad in both real pitch positions',
   official_aliases_not_invented=True,
   dimension_world_units="mm; U=X toward R, V=Y down, W=Z",
   no_device_command_or_repo_writes=True,no_new_39790=True, retained_original_pivot_ids=[122,130],
   retained_original_center_input_R156_and_stroke_mm=12.923070602083327,
   revised_true_link_spans_nominal_mm={'jaw_rocker':24.0,'32524_link_hole_spacing':40.0},
   signed_neighbor_geometry_tolerance_inputs_not_measured=G.TOL,
   new_24316_opposite_stock_heads_and_rail_faces_not_positive_shaft_escape_barrier=True,
   root_3705_ends_have_no_final_axial_captor=True,
   two_native_axle_centers_form_nominal_pad_anti_rotation_not_stiffness=True,
   tip_case_by_forward_eye_origin_u_mm=reports)
 print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
