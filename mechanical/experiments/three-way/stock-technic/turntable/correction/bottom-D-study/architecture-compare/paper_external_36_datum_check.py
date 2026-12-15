#!/usr/bin/env python3
"""OEM tooth axial-band/profile read and one housing interference rejection."""
import json,math,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def hard(rad,T,p):
 u=T.reshape(-1,3); a=np.hypot(u[:,0]-p[0],u[:,2]-p[1])
 return [[float(min(u[:,1])),float(max(u[:,1]))],float(a.max()),[float(z) for z in np.percentile(a,[25,50,75])]]
def at_y(T,y,c):
 out=[]
 for a,z in zip([T[:,i] for i in range(3)],[T[:,(i+1)%3] for i in range(3)]):
  l,h=a[:,1]-y,z[:,1]-y
  m=abs(l)<1e-8
  if m.any():out.extend(a[m][:,[0,2]])
  m=l*h<-1e-16
  if m.any():out.extend((a[m]+(z[m]-a[m])*(l[m]/(l[m]-h[m]))[:,None])[:,[0,2]])
 return np.max(np.linalg.norm(np.asarray(out)-c,axis=1)).item() if out else None
def rot(t,R):
 q=math.radians(t)
 M=np.array([[math.cos(q),0,math.sin(q)],[0,1,0],[-math.sin(q),0,math.cos(q)]])
 return R@M.T
def main():
 S,*_=lay();assert sum(bool(n.get('meshId')) for n in S.values())==600
 raw=H/'external-36-stock'
 for f in raw.glob('*.dat'):
  k=f.name
  if k.startswith('32498s'):k='s/'+k
  if k.startswith('48_'):k=k.replace('48_','48/',1)
  b.ac.RAW[k]=['0 FILE '+k,*f.read_text(encoding='utf-8-sig').splitlines()]
 p={'table':0.,'drive':0.,'crank':0.,'jaw_left':12.,'jaw_right':12.}
 # Both 20T and 36T native axes are gear-local Z. The frozen 20T
 # transform maps Z to world +Y/-Y. Copy its orientation for 36T.
 assert S['pinion-20']['parent']=='input_drive'
 var=dict(id='paper_stock_36',parent='frame',partId='32498',meshId='32498.dat',
          position=[48.,-48.,0.],quaternion=S['pinion-20']['quaternion'])
 q0=dict(id='paper_20_input',parent='frame',partId='32269',meshId='32269.dat',
          position=[76.,-48.,0.],quaternion=S['pinion-20']['quaternion'])
 R={'18938':(b.mv(S['rotating-ring'],S,p),[0.,0.],30.),'32498':(b.mv(var,S,p),[48.,0.],18.),'32269':(b.mv(q0,S,p),[76.,0.],10.)}
 G={}
 for name,(T,C,r) in R.items():
  assert np.isclose(bounds(T)[0][0]+bounds(T)[1][0],2*C[0],atol=.1)
  ax=hard(r,T,C)
  profile={str(d):at_y(T,-48+d,C) for d in (-6.,-4.,-3.8,-3.,-2.,-1.,0.,1.,2.,3.,3.8,4.,6.)}
  G[name]={'nominal_center_X_Y_Z_and_pitch_radius_mm':[C[0],-48,C[1],r],
  'OEM_native_body_Y_mm':ax[0],'maximum_true_outer_radius_all_vertex_mm':ax[1],
  'tooth_outer_radius_by_world_Y_relative_to_minus48_mm':profile,
  'slices_with_outer_radius_at_least_pitch_plus_point5_mm':[float(d)-48 for d,a in profile.items() if a is not None and a>=r+.5]}
  print(name,G[name],flush=True)
 cup={k:b.mv(n,S,p) for k,n in S.items() if n.get('meshId') and n['parent']=='table'}
 # One actual OEM box-depth proxy (not a proposed running axle bushing).
 # Native 6536 at this orientation has X±4 and cross bore along Y.
 q=[.5,.5,.5,.5]
 n=dict(id='actual-round-width-box-seed-6536',parent='frame',partId='6536',meshId='6536.dat',
        position=[48.,-42.,0.],quaternion=q)
 K=b.mv(n,S,p);a,z=bounds(K)
 assert abs(a[0]-44.)<1e-8 and abs(z[0]-52.)<1e-8
 example={}; phases=0
 for theta in np.linspace(0,360,73):
  any_=False
  for name,T0 in cup.items():
   T=rot(theta,T0);r,s=bounds(T)
   if np.maximum(a-s,r-z).max()>=-1e-8:continue
   if w:=crossing(K,T):
    any_=True
    example.setdefault(name,dict(first_table_angle_deg=float(theta),xyz_mm=w))
  phases+=any_
 out=dict(physicalAcceptance=False,automaticPoweredRelease=False,gear_material_same_axial_band_observation_only=True,
  two_theoretical_pitches_mm=[48.,28.],raw_gear_native_tooth_axial_profiles=G,
  prospective_nominal_common_material_slice_Y_minus48_mm=all(-48.0 in g['slices_with_outer_radius_at_least_pitch_plus_point5_mm'] for g in G.values()),
  original_unmodified_cup_against_actual_OEM_4mm_R_stop_body_only=dict(native_stop_body=n,native_stop_body_world_aabb_mm=[a.tolist(),z.tolist()],
   sampled_yaw_count=73,poses_with_strict_hit=phases,first_each_original_cup_member=example),
  scope='Stock mold meshes only. Both new gear centres used as paper datums, no installed assembly. Coincident axial outer material is not phase-to-phase backlash, flank mesh, torque, pair mounting, or wear proof. 6536 is one genuine 4 mm inward envelope counterexample, not a proposed bearing bore or moving part. No gear-tip thrust credited.')
 (H/'external-36-paper-tooth-plane-and-stop-rejection.json').write_text(json.dumps(out,indent=2)+'\n')
 print('common edge width Y=-48',out['prospective_nominal_common_material_slice_Y_minus48_mm'],'stop',out['original_unmodified_cup_against_actual_OEM_4mm_R_stop_body_only'],flush=True)
if __name__=='__main__':main()
