#!/usr/bin/env python3
"""Native standstill comparison; not an assembled positive retainer."""
import json,sys,hashlib,math
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent
SRC=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(SRC))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
from bottom_D_external_geometry import *
def main():
 S,*_=lay()
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 for f in sorted((HERE/'assets').glob('*.dat')):
  b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 centers={'gearNm':'pinion-20','axleNm':'motor-drive-axle'}
 axis=np.array([40.,0.,0.])
 results={}
 P={'table':90.,'drive':8.5-3*90.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 rotor=b.mv(S['motor-table'],S,k='99617c01.dat')
 rotor=rz(rotor,P['drive'],axis)
 gear=b.mv(S['pinion-20'],S,P)
 M={k:b.mv(n,S,P,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and k not in ('pinion-20','motor-drive-axle')}
 MT={k:bounds(t) for k,t in M.items()}
 for part,ori,ytop in [('99008',1,-44.2),('99008',-1,-44.2),('99008',-1,-44.8),('32209',-1,-44.8),('59426',-1,-44.8),('59426',-1,-48.)]:
  Q=d.rot('z',90*ori);v=dict(id='trial-native-axle',meshId=part+'.dat',parent='frame',position=[40.,0.,0.],quaternion=Q)
  T=rz(b.mv(v,S),P['drive'],axis)
  x0,x1=bounds(T);T=T+[0,ytop-x1[1],0]
  low,high=bounds(T)
  local_shift=ytop-x1[1]
  f=lambda x:.4*ori*x+local_shift
  intv=lambda a,c:sorted([f(a),f(c)])
  if part=='99008':
   keys=[intv(-37.5,0),intv(20,37.5)]
   collar=intv(0,20); sleeve=collar
  else:
   keys=[intv(-55 if part=='32209' else -52.5,-37),intv(-27,50.5 if part=='32209' else 52.5)]
   collar=intv(-37,-35); sleeve=intv(-35,-27)
  keys.sort()
  id=f'{part}/{ori}/{ytop}'
  out={'position_min_max_y_mm':[float(low[1]),float(high[1])],
       'native_collar_interval_Y_mm':collar,'native_sleeve_interval_Y_mm':sleeve,'full_unbeveled_shaft_key_intervals_Y_mm':keys,
       'axis_full_sided_stock_key_upper_in_gear_ideal_veto_if_less_mm':overlap(keys[-1],[-52.,-44.]),
       'axis_full_sided_stock_key_lower_in_hub_envelope_only_mm':overlap(keys[0],[-92.,-68.]),
       'native_upper_gear_key_mesh_cross':crossing(T,gear),'native_lower_rotor_key_mesh_cross':crossing(T,rotor)}
  fits=[]
  for u in np.linspace(80.,0.,161):
   X=T+[0,u,0]
   W=[]
   for k in candidates(X,MT):
    if w:=crossing(X,M[k]):W.append((k,w))
   if w:=crossing(X,rotor):W.append(('EV3-rotor-key',w))
   if W:fits.append({'shaft_before_gear_Y_offset_mm':float(u),'pairs':W})
  out['bare_axle_before_gear_path_samples']=161
  out['bare_axle_path_strict_records']=len(fits)
  out['bare_axle_path_first_interference']=fits[0] if fits else None
  out['bare_axle_path_end_interference']=next((r for r in fits if r['shaft_before_gear_Y_offset_mm']==0),None)
  gf=[]
  for u in np.linspace(80.,0.,161):
   G=gear+[0,u,0]; W=[]
   for k in candidates(G,MT):
    if w:=crossing(G,M[k]):W.append((k,w))
   if w:=crossing(G,T):W.append(('shaft-key-or-shoulder',w))
   if w:=crossing(G,rotor):W.append(('EV3-rotor-key',w))
   if W:gf.append({'gear_after_shaft_Y_offset_mm':float(u),'pairs':W})
  out['gear_after_shaft_path_samples']=161
  out['gear_after_shaft_path_strict_records']=len(gf)
  out['gear_after_shaft_first_interference']=gf[0] if gf else None
  out['gear_after_shaft_path_end_interference']=next((r for r in gf if r['gear_after_shaft_Y_offset_mm']==0),None)
  results[id]=out
  print(id,out,flush=True)
 # Necessary clearance ceilings with no inferred thrust rating or physical contact.
 out=dict(physicalAcceptance=False,poweredRelease=False,positiveTwoSidedRetention=False,model_SHA='b02261da3c4a692feac8583e2d0aa5838958e2e1',fixed_world_axis=[40.,0.,0.],static_table_deg=90,
          phase_deg_nominal_prior=8.5,asset_SHA256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((HERE/'assets').glob('*.dat'))},local_candidates=results,
          note='Axis straight-mesh screen excluding old replaced shaft, initially absent gear; subsequently the true gear is translated at constant nominal angle with candidate fixed. Existing 600 frame not deleted. Full unchamfered shaft-key intervals intersect allowances: effective receiver contacting length/loads unmeasured. Unaccepted (no fixed shoulder housing, no phase indexing or coordinated installation proven).')
 (HERE/'600-D-low-axial-stop-native-precheck.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
