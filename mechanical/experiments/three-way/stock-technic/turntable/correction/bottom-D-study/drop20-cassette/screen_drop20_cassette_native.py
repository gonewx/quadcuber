#!/usr/bin/env python3
"""Read-only original stock lower ring / localized cage rejection. No build or release."""
import argparse,json,math,sys,itertools
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
pa=argparse.ArgumentParser()
pa.add_argument('source',type=Path)
pa.add_argument('--delta',type=float,default=-20)
O=pa.parse_args()
sys.path.insert(0,str(O.source.resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def box_data(T):
 return [list(map(float,p.round(8))) for p in bounds(T)]
def local_env(T):
 v=T.reshape(-1,3);lo,hi=bounds(T);return dict(world_box=box_data(T),max_XZ_radius_about_cup_mm=float(np.hypot(v[:,0],v[:,2]).max()))
def node(k,part,x,y,z,q=None):
 return dict(id=k,meshId=f'{part}.dat',partId=str(part),parent='frame',position=[x,y,z],quaternion=q or d.I)
def wide(a,h,b,c):return np.maximum(a-c,b-h).max()<-1.e-8
def old_nodes():
 S,*_=lay()
 assert sum(bool(N.get('meshId')) for N in S.values())==600
 return S
def classify(j,V):
 if j.startswith('motor-table') or j=='EV3-table-native-rotor':return 'retained_turntable_EV3'
 if j.startswith('motor-rocker') or j=='EV3-rocker-native-rotor':return 'retained_flip_EV3'
 if j.startswith('fix-underpan'):return 'original_underpan_family'
 if V.get(j,{}).get('partId')=='64179':return 'original_64179'
 if j.startswith('ring-bearer'):return 'original_ring_load_bearer'
 if V.get(j,{}).get('parent')=='table':return 'original_cup_other_than_moved_ring'
 if j=='motor-drive-axle':return 'legacy_direct_3706_to_be_replaced'
 return 'other_unchanged_stock'
def main():
 S=old_nodes()
 p0=dict(table=0.,drive=8.5,crank=0.,follower=0.,carriage_y=0.,carriage_z=0.,carriage_roll=0.,jaw_left=12.,jaw_right=12.,jaw_gear=112.5)
 D=np.array([0.,O.delta,0.])
 moved=('rotating-ring','fixed-ring','pinion-20')
 # This alone is the scope of the redesign sample; all original others remain.
 C={n:b.mv(v,S,p0,k='99550c01.dat' if n in ('motor-table','motor-rocker') else None) for n,v in S.items() if v.get('meshId') and n not in moved}
 C['EV3-table-native-rotor']=b.mv(S['motor-table'],S,k='99617c01.dat')
 C['EV3-rocker-native-rotor']=b.mv(S['motor-rocker'],S,k='99617c01.dat')
 L={n:bounds(t) for n,t in C.items()}
 key_classifier={k:classify(k,S) for k in C}
 M0={k:b.mv(S[k],S,p0)+D for k in moved}
 fixed_O={k:T for k,T in C.items() if S.get(k,{}).get('parent')!='table'}
 def rotor(T,deg,c):
  a=math.radians(deg);cs=math.cos(a);sn=math.sin(a)
  return (T-c)@np.array([[cs,0,-sn],[0,1,0],[sn,0,cs]])+c
 P0=local_env(M0['rotating-ring'])
 P1=local_env(M0['fixed-ring'])
 raw0={}
 for j,V in M0.items():
  a,h=bounds(V);hits={}
  for k,W in C.items():
   u,v=L[k]
   if wide(a,h,u,v) and (w:=crossing(V,W)):hits[k]=dict(category=key_classifier[k],point=w,other_native_box=box_data(W))
  raw0[j]=hits
 print('initial pieces',[(j,len(g),list(g)[:12]) for j,g in raw0.items()],flush=True)
 # Isolate unchanged fixed geometry swept by candidate. Existing 20T/60T
 # meshing and 18938/18939 mating are kept as separate independent problems.
 dynamic={}
 for yaw in np.linspace(0,360,73):
  vals={'rotating-ring':rotor(M0['rotating-ring'],yaw,[0,0,0]),
        'fixed-ring':M0['fixed-ring'],
        'pinion-20':rotor(M0['pinion-20'],-3*yaw,[40,0,0])}
  for j,A in vals.items():
   a,h=bounds(A)
   for k,B in fixed_O.items():
    key=(j,k)
    if key in dynamic:continue
    u,v=L[k]
    if wide(a,h,u,v) and (w:=crossing(A,B)):dynamic[key]=dict(first_sample_table_yaw_deg=float(yaw),category=key_classifier[k],point=w,other_native_box=box_data(B))
 print('moved vs fixed',[(j,[(k,v['point']) for (a,k),v in dynamic.items() if a==j][:12]) for j in moved],flush=True)
 # First genuine static closure geometry only. Nominated stop beam faces
 # are actual OEM 43857 webs. 64179 XZ frame is a real stock shell seed,
 # not a slip-lid or proof these three parts are assembled to each other.
 Q=d.rot('y',90)
 layout=[node('actual_64179_closed_frame_seed',64179,40,-76,0),node('upper_43857_hard_face_seed',43857,40,-52,0,Q),
         node('lower_43857_hard_face_seed',43857,40,-108,0,Q)]
 guide={'parts':[dict(x,stock_world_box=box_data(b.mv(x,S,p0))) for x in layout],'results':{}}
 installed={**C,**M0}
 for q in layout:
  A=b.mv(q,S,p0);a,h=bounds(A);hits={}
  for k,B in installed.items():
   u,v=bounds(B)
   if wide(a,h,u,v) and (w:=crossing(A,B)):hits[k]=dict(category=key_classifier.get(k,'relocated_ring_or_pinion'),point=w)
  guide['results'][q['id']]=hits
 guide['genuine_native_hard_cross_count']=sum(map(len,guide['results'].values()))
 print('nominal cap/frame',[(i,len(g),list(g)[:14]) for i,g in guide['results'].items()],flush=True)
 shaft_only=C['motor-drive-axle']+[0,-16.,0.]
 cap={q['id']:b.mv(q,S,p0) for q in layout if '43857' in q['id']}
 stop={}
 for key,sgn in (('lower',-1),('upper',1)):
  Z=next(q for k,q in cap.items() if k.startswith(key)); a,h=bounds(Z);cases=[]
  for phi in (0.,22.5,45.,67.5):
   V=rotor(shaft_only,phi,[40,0,0])
   for u in np.linspace(0.,.45,10):
    T=V+[0,sgn*u,0];m,n=bounds(T)
    if wide(a,h,m,n) and (w:=crossing(T,Z)):
     cases.append(dict(local_shaft_phase_deg=phi,first_sampled_signed_ejection_mm=float(u*sgn),point=w));break
  stop[key]=cases
 guide['independent_actual_3706_only_at_Y_minus80_end_probe']=dict(world_box=box_data(shaft_only),
      signed_first_hard_cross_with_each_end_web=stop,block_model_only=True,
      note='These true part surfaces are not an assembled/secure/strong cassette. This probe translates the design spindle, not the old directly driven shaft left in the original baseline.')
 unchanged_cup={k:V for k,V in C.items() if S.get(k,{}).get('parent')=='table'}
 assert len(unchanged_cup)==23
 cup_y=min(float(bounds(q)[0][1]) for q in unchanged_cup.values())
 assert cup_y>float(bounds(M0['rotating-ring'])[1][1])

 named={}
 for k,V in C.items():
  if key_classifier[k] in ('retained_turntable_EV3','retained_flip_EV3','original_underpan_family','original_64179','original_ring_load_bearer'):
   a,h=L[k]; g={}
   for j,T in M0.items():
    u,v=bounds(T)
    g[j]=float(np.maximum(a-v,u-h).max())
   named[k]=dict(classification=key_classifier[k],oem_native_id=S.get(k,{}).get('partId'),world_box=box_data(V),signed_AABB_axis_separation_mm_at_initial_pose=g)
 outcome=dict(source='b02261da3c4a692feac8583e2d0aa5838958e2e1',physicalAcceptance=False,automaticPoweredRelease=False,
    delta_Y_mm=O.delta,static_cup_rotation_deg=0,unmoved_cup_height_and_stock_remainder=True,closure_mount_built_or_strength_proven=False,
    cup_radial_suspension_not_implemented=dict(native_cup_other_parts=len(unchanged_cup),original_lowest_Y_mm=cup_y,dropped_upper_ring_top_Y_mm=float(bounds(M0['rotating-ring'])[1][1]),vertical_plane_gap_mm=cup_y-float(bounds(M0['rotating-ring'])[1][1]),old_moving_cup_remains_numerically_in_place_without_proposed_connection=True),
    moving_stock_ring=P0,fixed_stock_ring=P1,moved_pinion=local_env(M0['pinion-20']),
    static_parked_nonstrain_cross=raw0,moved_vs_stationary_frozen_parts_full_rotation_coarse={'samples':73,'true_cross_pairs':{j+' + '+k:v for (j,k),v in dynamic.items()}},
    classification_clearance_at_sample=named,actual_trial_OEM_closed_cage_sections_only=guide,
    caveats=['The 23 other cup pieces and all prior supports stay at earlier coordinates, so this model intentionally disconnects the moved low ring from the old cup height. It tests a simple relocation as a necessary geometric condition, not whether a real stock extender or modified motor mount can be assembled.',
             'Direct unchanged original 3706 is shown and labelled; it is not part of independent spindle proposal. No other original sample removed.',
             'Initial and fixed-stock 73 pose strict mesh crossings are evidence only of actual intersections found, not a no-collision certification between samples, loaded release, independent detent, axle end stop proof, or native performance.',
             'Original 18938/18939 mates & actual 20T/60T tooth phase not assessed by this source. Physical motor mounting modifications, actual twin motor response and sided assembly not tested.'])
 (P/f'cassette-drop{int(abs(O.delta)):02d}-native-necessary-window.json').write_text(json.dumps(outcome,indent=2)+'\n')
if __name__=='__main__':main()
