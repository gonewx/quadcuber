#!/usr/bin/env python3
"""Original bearing seats, captive-face geometry and centre choke only. No new assembly."""
import json,math,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def clip(poly,level,up):
 if len(poly)<3:return []
 Q=[]
 for a,c in zip(poly,np.roll(poly,-1,axis=0)):
  x,y=((a[1]-level)*up,(c[1]-level)*up)
  if x>=-1.e-10:Q.append(a)
  if x*y<0:Q.append(a+x/(x-y)*(c-a))
 return Q
def c2(a,b):return a[0]*b[1]-a[1]*b[0]
def radial_dist(X):
 if len(X)<3:return float('inf')
 q=np.asarray(X)[:,[0,2]]
 d=sum(c2(x,y) for x,y in zip(q,np.roll(q,-1,axis=0)))
 s=np.array([c2(c-a,-a) for a,c in zip(q,np.roll(q,-1,axis=0))])
 if abs(d)>1e-8 and (s.min()>=-1e-9 or s.max()<=1e-9):return 0.
 r=float('inf')
 for a,c in zip(q,np.roll(q,-1,axis=0)):
  dx=c-a;v=float(dx@dx)
  t=float(np.clip(-a@dx/v,0,1)) if v>1e-20 else 0.
  r=min(r,float(np.hypot(*(a+t*dx))))
 return r
def sleeve(A,lo,hi):
 return min(radial_dist(clip(clip(T,lo,1),hi,-1)) for T in A if T[:,1].min()<=hi and T[:,1].max()>=lo) if len(A) else float('inf')
def section_mesh(T):
 A=T[:,0];D=T[:,1]-A;E=T[:,2]-A
 det=D[:,0]*E[:,2]-D[:,2]*E[:,0];valid=abs(det)>1e-10
 return A[valid],D[valid],E[valid],det[valid]
def intervals(X,Z,T):
 A,D,E,Q=T
 u=((X-A[:,0])*E[:,2]-(Z-A[:,2])*E[:,0])/Q
 v=(D[:,0]*(Z-A[:,2])-D[:,2]*(X-A[:,0]))/Q
 inside=(u>1e-8)&(v>1e-8)&(u+v<1-1e-8)
 y=np.unique((A[:,1]+u*D[:,1]+v*E[:,1])[inside].round(7))
 if len(y)%2 or len(y)<2:return None
 return y.reshape(-1,2)
def ring_conditions(A,B):
 X,Y=section_mesh(A),section_mesh(B);vs={};stats={'xy_rays':0,'closed_even_pairs':0,'initial_overlap_skipped':0,'pairs_with_upward_axial_face':0,'pairs_with_downward_axial_face':0,'pairs_with_both':0}
 for rr in np.linspace(16.13,27.14,93):
  for theta in np.arange(96)*(2*math.pi/96)+.001213:
   x,z=rr*math.cos(theta),rr*math.sin(theta); stats['xy_rays']+=1
   up=intervals(x,z,X);low=intervals(x,z,Y)
   if up is None or low is None:continue
   stats['closed_even_pairs']+=1
   if any(max(s,u)<min(t,v)-1e-6 for s,t in up for u,v in low):
    stats['initial_overlap_skipped']+=1;continue
   def hit(sign):
    K=([(u-t,[s,t],[u,v]) for s,t in up for u,v in low if u-t>=-1e-7] if sign=='up' else
       [(s-v,[s,t],[u,v]) for s,t in up for u,v in low if s-v>=-1e-7])
    if not K:return
    q,a,b=min(K)
    k='pairs_with_'+('upward' if sign=='up' else 'downward')+'_axial_face';stats[k]+=1
    if sign not in vs or q<vs[sign]['axial_gap_mm']:
     vs[sign]=dict(axial_gap_mm=float(q),XZ_mm=[x,z],radius_mm=float(rr),moving_ring_native_material_Y=a,stationary_ring_native_material_Y=b)
    return True
   p=hit('up');q=hit('down')
   if p and q:stats['pairs_with_both']+=1
 return {'closed_ray_witnesses':stats,'separate_sampled_candidate_shoulder_pairs':vs}
def box(v):return [q.round(6).tolist() for q in bounds(v)]
def main():
 S,*_=lay();assert sum(bool(n.get('meshId')) for n in S.values())==600
 p={'table':90.,'drive':8.5-270.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 N={k:b.mv(v,S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,v in S.items() if v.get('meshId')}
 ring={}
 for k in ('rotating-ring','fixed-ring'):
  t=N[k];y,h=bounds(t);ring[k]={'OEM':S[k]['partId'],'YMM':[float(y[1]),float(h[1])],'certified_empty_radial_prism_to_mm':sleeve(t,y[1],h[1]),'world_aabb':box(t)}
 center={}
 targets=('cross-bed--1--80-0','fix-underpan-right-0','ring-bearer--8--56','ring-bearer-8--56','ring-bearer--8--40','ring-bearer-8--40','seat-0','seat-8','seat--8')
 for k in targets:
  if k not in N:continue
  V=N[k];y,h=bounds(V)
  center[k]=dict(original_parent=S[k]['parent'],OEM=S[k]['partId'],hard_box=box(V),nearest_radius_to_cup_axis_mm=sleeve(V,y[1],h[1]))
 corridors={}
 for y0,y1 in [(-116,-108),(-100,-92),(-83,-76),(-72,-64),(-60,-52),(-48,-42),(-34,-27)]:
  E={k:sleeve(T,y0,y1) for k,T in N.items() if k not in ('rotating-ring','fixed-ring') and bounds(T)[0][1]<=y1 and bounds(T)[1][1]>=y0 and bounds(T)[0][0]<=8 and bounds(T)[1][0]>=-8 and bounds(T)[0][2]<=8 and bounds(T)[1][2]>=-8}
  corridors[f'{y0},{y1}']=[dict(original=k,radial_solid_distance_mm=q) for q,k in sorted((r,k) for k,r in E.items() if r<8)[:10]]
 shoulders={}
 for yaw in (0.,45.,90.):
  u=b.mv(S['rotating-ring'],S,{**p,'table':yaw})
  shoulders[str(yaw)]=ring_conditions(u,N['fixed-ring'])
  print('thrust shoulder samples',yaw,shoulders[str(yaw)],flush=True)
 known={k:S[k]['position'] for k in S if 'ring-pin' in k and S[k]['parent']=='table'}
 out={'physicalAcceptance':False,'automaticPoweredRelease':False,'same_original_stock_without_removal':True,
      'ring_and_shell_standing_clearances':ring,'original_named_center_members':center,'all_actual_center_solid_protected_slabs':corridors,
      'existing_rotor_ring_ports_occupied_by_original_pins_mm':known,
      'native_thrust_material_column_probe_not_load_acceptance':shoulders,
      'plan':'Side horizontal EV3; a self-supported central drive transfers torque through separately gated rotor attachment. Original 60T ring remains at original height as intended bearing only. No current central support or occupied ring hole may be removed or called unused. Center bore clear by itself does not prove a through-axis corridor or two axial bearing faces are rated.',
      'scope':'Primitive genuine solid projections and selected material columns, not force, complete annularity, wear, thrust release, gear, fitting or a built module. When no closed ray support is found, do not infer retaining geometry. Support modifications precluded.'}
 (H/'center-drive-original-bearing-and-choke.json').write_text(json.dumps(out,indent=2)+'\n')
 print('rings',ring,'original named',center,'cavities',corridors,flush=True)
if __name__=='__main__':main()
