#!/usr/bin/env python3
"""OEM 7229 rotor cap with two real driven peg holes; axial study, not hardware."""
import json,sys,itertools
from pathlib import Path
import numpy as np
from bottom_D_external_geometry import rz,candidates
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
from compare_32209_3706_key_sections import rays,segments,metrics
CENTER=np.array([40.,0.,0.])
def n(label,id,x,y,z,q=None):return dict(id=label,meshId=str(id)+'.dat',parent='frame',position=[x,y,z],quaternion=q or d.I)
def posearray(S,native):
 P={'table':90.,'drive':8.5-270.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 V={k:b.mv(s,S,P,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,s in S.items() if s.get('meshId') and s['parent']=='frame' and k!='motor-drive-axle'}
 return P,V
def main():
 S,*_=lay();assert sum(bool(n.get('meshId')) for n in S.values())==600
 for f in [H/'assets'/'99008.dat',H/'assets'/'axleho12.dat',H/'assets'/'axleho10.dat',*[(H/'rotor-compare-assets'/u) for u in ('7229.dat','18654.dat','24316.dat','8168.dat')]]:
  b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 P,V=posearray(S,0);hull0=b.mv(S['motor-table'],S,k='99617c01.dat')
 VB={k:bounds(t) for k,t in V.items()}
 pinrot=d.rot('z',90);flatro=d.rot('y',90)
 ax=b.mv(n('99008',99008,40,0,0,d.rot('z',-90)),S); ax=ax+[0,-44.2-bounds(ax)[1][1],0]
 H0={};ring_answer={}
 for y in (-64.,-62.,-60.,-58.,-56.):
  A0=b.mv(n('centered-7229',7229,40,y,0,flatro),S)
  O={};R={};counts={}
  # Rotor/cap relative phase constant. Axial path intentionally split:
  # 7229 as a genuine cap cannot pass its centered 99008 shoulder from
  # below but its own shaft can be offered from above in assembly.
  for i,a in enumerate(np.linspace(0,360,73)):
   phi=float(a+P['drive'])
   T=rz(A0,phi,CENTER)
   matches={}
   for k in candidates(T,VB):
    if w:=crossing(T,V[k]):matches[k]=w
   for k,w in matches.items():
    O.setdefault(k,dict(phase_relative_deg=float(a),point=w))
    counts[k]=counts.get(k,0)+1
   if i==0:
    R={'cap_lower_upper_Y_mm':[float(bounds(T)[0][1]),float(bounds(T)[1][1])],
       'own_shaft_99008_contact_geometry':crossing(T,rz(ax,phi,CENTER)),
       'true_rotor_contact_not_yet_attributed':crossing(T,rz(hull0,phi,CENTER))}
   j=0
  if y==-64.:
   yy=-64.13;phi=P['drive'];Q0=rz(A0,phi,CENTER);Ax=rz(ax,phi,CENTER)
   inner=rays(segments(Q0,yy),3.0);outer=rays(segments(Ax,yy),3.0)
   R['same_axis_solid_section_proof_even_when_crossing_returns_none']={'y_mm':yy,'native_axis_containment_gap':metrics(inner,outer)}
   assert R['same_axis_solid_section_proof_even_when_crossing_returns_none']['native_axis_containment_gap']['most_negative_radial_mm']<-.5
  ring_answer[str(y)]={'unchanged_stationary_original_frame_strict':O,'pose_counts_for_each_fixed_hit':counts,
                      'separate_local_shaft_and_rotor_at_alignment':R}
  print(y,ring_answer[str(y)],flush=True)
 for m in (24316,8168):
  D=b.mv(n('low-cap',m,40,0,0,d.rot('z',-90)),S)
  # shoulder low orientation means reverse if original source flange on positive raw X.
  D=D+[0,-44.2-bounds(D)[1][1],0]
  hit=crossing(rz(D,P['drive'],CENTER),rz(hull0,P['drive'],CENTER))
  sY=[float(bounds(D)[0][1]),float(bounds(D)[1][1])]
  H0[str(m)]={'nominal_Y_span':sY,'local_rotor_hard_mesh':hit,
              'note':'Minimal molded-stop axle only; too-short/not-end-keyed in rotor is not torque. No torque and no suitable separate cap are implied.'}
 # Verify port datum against OEM rotor triangle vertex rings exactly.
 pts=hull0.reshape(-1,3)
 ports=[]
 for u,v in ((-8,0),(8,0),(0,-8),(0,8)):
  rs=np.hypot(pts[:,0]-40-u,pts[:,2]-v)
  ma=(abs(pts[:,1]+68)<1e-7)&(abs(rs-3.2)<1e-5)
  mb=(abs(pts[:,1]+68.8)<1e-7)&(abs(rs-2.4)<1e-5)
  assert ma.any() and mb.any()
  ports.append({'X_Z_mm':[40+u,v],'Y_mouth_plane_mm':-68.,'Y_inner_start_mm':-68.8,'native_R3p2_outer_mouth_vertex_count':int(ma.sum()),'native_R2p4_inner_vertex_count':int(mb.sum())})
 out=dict(physicalAcceptance=False,poweredRelease=False,no_gear_top_contact_used=True,stator_thrust_supported=False,
          nominal_annular_cover_requires_7229_ends_in_two_native_rotor_ports=True,
          true_EV3_multiport_source='99617c01.dat contains double 99617.dat; native rotor 54725.dat, two annular socket levels per genuine mouth',
          rotor_port_alignment_cad_only=ports,relative_phase_static_sleeve_picks_without_real_mount=ring_answer,
          original_molded_stop_shaft_nominal_check=H0,
          scope='Native local unpowered bench CAD only. 73 rotations of real 7229 alone against original fixed frame, then separate same-phase shoulder/rotor comparisons. No acceptable installed combination claimed, no receiver shoulder or force transferred to absence of CAD mesh.')
 (H/'600-D-7229-true-EV3-rotor-axial-precheck.json').write_text(json.dumps(out,indent=2)+'\n')
 print('rotor ports',ports,'molded shaft',H0,flush=True)
if __name__=='__main__':main()
