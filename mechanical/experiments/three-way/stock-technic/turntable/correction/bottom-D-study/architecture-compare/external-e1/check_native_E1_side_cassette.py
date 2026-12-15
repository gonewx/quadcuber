#!/usr/bin/env python3
"""One OEM full-width, below-gear shoulder pocket. Not new hardware acceptance."""
import json,math,sys
from pathlib import Path
from collections import Counter
import numpy as np
H=Path(__file__).resolve().parent
SRC=Path(sys.argv[1]).resolve()
assets=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(SRC))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def bb(T):return bounds(T)
def qb(T):return [z.round(6).tolist() for z in bb(T)]
def may(a,h,l,u):return np.maximum(a-u,l-h).max()<-1.e-7
def clip(Y,plane,up):
 if len(Y)<3:return []
 out=[]
 for a,c in zip(Y,np.roll(Y,-1,axis=0)):
  s,t=up*(a[1]-plane),up*(c[1]-plane)
  if s>=-1.e-10:out.append(a)
  if s*t<0:out.append(a+s/(s-t)*(c-a))
 return out
def axial_slab_vertices(T,lo,hi):
 W=T[(T[:,:,1].min(1)<=hi)&(T[:,:,1].max(1)>=lo)]
 return np.asarray([p for Q in W for p in clip(clip(Q,lo,1),hi,-1)])
def stock(id,k,xyz,q=None):
 return dict(id=id,parent='frame',partId=str(k),meshId=f'{k}.dat',position=list(xyz),quaternion=q or d.I)
def flange_normal_probe(A,S,raw_shift_Y):
 # The genuine shoulder is the two native disk faces and rim cylinder
 # at raw -37...-35 LDU. Exclude all ordinary shaft/key press witnesses.
 lo=raw_shift_Y-14.8;hi=raw_shift_Y-14.0
 F=A[(A[:,:,1].min(1)>=lo-2e-7)&(A[:,:,1].max(1)<=hi+2e-7)]
 assert len(F)>8
 results={}
 for tag,sgn,n in (('upper',1,'E1-upper-full-32523'),('lower',-1,'E1-lower-full-32523')):
  result=[]
  for ang in (0.,22.5,45.,67.5):
   rr=math.radians(ang);c,z=math.cos(rr),math.sin(rr)
   R=np.array([[c,0,z],[0,1,0],[-z,0,c]])
   O=np.array([48.,0.,0.])
   Q=(F-O)@R.T+O;V=S[n]
   for u in np.linspace(0,6.,121):
    if x:=crossing(Q+[0,sgn*u,0],V):
     result.append({'axis_rotation_deg':ang,'first_tested_axial_hard_mm':float(sgn*u),'witness_mm':x});break
  results[tag]=result
 return dict(stocks='32209 integral native 6.4mm diameter shoulder vs two 32523 full width stock centres',
             native_only_shoulder_bounds_mm=qb(F),sample_resolution_mm=.05,first_each_sampled_phase_direction=results,
             note='Only the native shoulder triangles participate. No bush friction credited. First mesh-crossing increments, not measured stop/play, load, free bore rotation or latch force.')
def main():
 N,*_=lay();assert sum(bool(v.get('meshId')) for v in N.values())==600
 for nm in ('32209.dat','axleho10.dat','axleho12.dat'):
  b.ac.RAW[nm]=['0 FILE '+nm,*(assets/nm).read_text(encoding='utf-8-sig').splitlines()]
 Q=d.rot('z',90)
 nodes=[stock('E1-upper-full-32523',32523,[48,-72,0]),
        stock('E1-lower-full-32523',32523,[48,-88,0]),
        stock('E1-oem-shaft-long-key-up',32209,[48,0,0],Q)]
 for z in (-8,8):
  nodes.append(stock(f'E1-width-return-43857-{z}',43857,[52,-80,z],d.rot('y',90)))
  nodes.append(stock(f'E1-full-6558-3-layers-{z}',6558,[48,-80,z],Q))
 p=dict(table=90.,drive=8.5-270.,crank=0.,follower=0.,carriage_y=0.,carriage_z=0.,carriage_roll=0.,jaw_left=12.,jaw_right=12.,jaw_gear=112.5)
 A={n['id']:b.mv(n,N,p) for n in nodes};ax='E1-oem-shaft-long-key-up'
 shift=-44.2-float(bb(A[ax])[1][1]);A[ax]=A[ax]+[0,shift,0.]
 probe=flange_normal_probe(A[ax],A,shift)
 print("shoulder-only both signed directions",probe,flush=True)
 past={'motor-table','motor-drive-axle','pinion-20'}
 B={k:b.mv(n,N,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in N.items() if n.get('meshId')}
 B['motor-table-actual-rotor']=b.mv(N['motor-table'],N,k='99617c01.dat');past.add('motor-table-actual-rotor')
 C={k:bb(v) for k,v in B.items()};L={k:bb(v) for k,v in A.items()}
 E={}
 # Track same stage separately with and without the existing *drive outputs*.
 # No fixed foundation, bearing, rocker or held cube / cup furniture removed.
 for mode in ('all_legacy_including_turntable_output_motor','independent_interface_after_withdrawal_of_legacy_turntable_output_only'):
  good=set(B)-(past if mode.startswith('independent') else set())
  ext=np.array([64.,0,0]);report={};count=0
  seeds={i:[k for k,(l,u) in C.items() if k in good and may(a,h+ext,l,u)] for i,(a,h) in L.items()}
  for off in np.linspace(64,0,129):
   P=[off,0,0];bad=False
   for i,T in A.items():
    a,h=L[i]
    for k in seeds[i]:
     if (i,k) in report:
      l,u=C[k]
      if may(a+P,h+P,l,u) and crossing(T+P,B[k]):bad=True
      continue
     l,u=C[k]
     if may(a+P,h+P,l,u) and (v:=crossing(T+P,B[k])):
      report[i,k]=dict(first_offset_X_mm=float(off),witness=v);bad=True
   count+=bad
  E[mode]=dict(sweep_samples=129,states_with_original_hard_crossing=count,
               first_each_actual_part_pair={i+' + '+k:w for (i,k),w in report.items()},
               stays_closed_and_translated_as_one_same_orientation=True)
  print(mode,count,list(E[mode]['first_each_actual_part_pair'].items())[:10],flush=True)
 O={}
 for k,S in A.items():
  if k==ax:continue
  O[k]={'nominal_world_aabb_mm':qb(S),'above_gear_bottom_Y_minus52':bb(S)[1][1]>-52}
 cup_ids=[k for k,n in N.items() if n.get('meshId') and n['parent']=='table']
 assert len(cup_ids)==24
 low=-52.;high=-44.2
 XR=axial_slab_vertices(A[ax],low,high)
 radius={}
 for k in cup_ids:
  T=axial_slab_vertices(B[k],low,high)
  if T.size:radius[k]=float(np.hypot(T[:,0],T[:,2]).max())
 assert XR.size and radius
 n=max(radius,key=lambda k:radius[k]);xa=float(XR[:,0].min()); rc=radius[n]
 cert=dict(slab_Y_mm=[low,high],bare_shaft_min_world_X_mm=xa,
           original_native_all_cup_max_radius_mm=rc,most_extreme_original_member=n,continuous_axis_box_lower_bound_mm=xa-rc,
           scope='Rotation about the cup world Y axis preserves the radial norm. Polygon slab clipping and convex norm bound; actual shaft and all unchanged cup parts, but no 36T or loaded tolerance included.')
 full_rotor_y={'whole_36T_pinion_included_in_this_assembly':False,'stock_supports_highest_y_mm':max(bb(v)[1][1] for k,v in A.items() if k!=ax),
               'full_stock_shaft_world_aabb_mm':qb(A[ax]),'bare_shaft_vs_original_cup_through_axial_slab':cert,'original_36T_pinion_mounting_not_claimed':True}
 o=dict(physicalAcceptance=False,automaticPoweredRelease=False,old_floor_and_rocker_unchanged=True,part_recipe=nodes,
        no_gear_tooth_used_as_axial_thrust=True,native_shoulder_pos_and_neg=probe,
        inspected_stock_e1_core_boxes=O,candidate_maximum_top_of_its_native_supports=full_rotor_y,
        same_parked_cup_and_rocker_for_entire_side_slide=dict(cup_yaw_deg=90,rocker_crank_deg=0,jaw_slide_mm=12),
        known_return_rows_not_a_completed_fixed_anchor={'native_32278_front_and_back':[('fix-underpan-right-0',[48,-112,0]),('fix-underpan-right-48',[48,-112,48])],
          'candidate_two_full_body_43857_outer_holes':[[56,-80,-8],[56,-80,8]],
          'note':'Need positive pinned continuation between these two genuine pairs, fore-aft torsion support and actual fit. Do not call existing floor proof of new mount.'},
        original_assembly_gate=E,
        E2_comparison='For a 360 degree rotating cup, a congruent fixture rotated by +90 about cup Y is merely a phase shift. A directly observed cup intersection cannot be erased by azimuth; a fixed frame counterpart or genuinely different height/envelope can differ, untested here.',
        release='All mechanical and physical acceptance withheld. This is one true closed shoulder study and its rigid side-cassette insertion test. Bore model, effective gear keys, full 36T runout/gears, motor relocation and native frame-lock continuation are separate.')
 (H/'external-E1-stock-below-gear-side-insertion.json').write_text(json.dumps(o,indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else str(v))+'\n')
 print('flange',probe,'housings',full_rotor_y,flush=True)
if __name__=='__main__':main()
