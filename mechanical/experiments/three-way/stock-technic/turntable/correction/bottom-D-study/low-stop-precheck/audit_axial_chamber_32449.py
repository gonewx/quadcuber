#!/usr/bin/env python3
"""Check native thin-walled retainer envelope, hard stops, and mounting negatives."""
import json,sys,itertools
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
from bottom_D_external_geometry import candidates,rz
def qn(id,mesh,x,y,z,quat):
 return dict(id=id,meshId=mesh,parent='frame',position=[x,y,z],quaternion=quat)
def main():
 S,*_=lay()
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 for f in sorted((H/'assets').glob('*.dat')):
  b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 P={'table':90.,'drive':8.5-3*90.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 M={k:b.mv(n,S,P,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and k!='motor-drive-axle'}
 M['actual-rotor-99617c01']=rz(b.mv(S['motor-table'],S,k='99617c01.dat'),P['drive'],np.array([40.,0.,0.]))
 MT={k:bounds(t) for k,t in M.items()}
 # 32449 native inner holes @±10LDU = ±4mm. Its peghole bore's outer
 # mouth is larger than R2.4; the concentric canonical tight cylinder has R2.4.
 # Parked-only source invariant: 600, existing bearing and motor unchanged.
 stations={}
 for axis,s,y in itertools.product(('bridge_X','bridge_Z'),(-1,1),(-54.,-56.,-58.,-60.)):
  x,z,q=(40+s*4,0,d.rot('y',90)) if axis=='bridge_X' else (40,s*4,d.I)
  v=qn('candidate-wall','32449.dat',x,y,z,q)
  W=b.mv(v,S)
  R=[]
  for k in candidates(W,MT):
   if p:=crossing(W,M[k]):R.append([k,p])
  stations[f'{axis}/{s}/{y}']={'node':v,'strict_remainder':R,'Y_range':list(map(float,[bounds(W)[0][1],bounds(W)[1][1]]))}
 # One clear but unanchored X lower station is insufficient: a one-piece
 # shoulder is an intrinsic axial blocker; plates must themselves have a fixed force return.
 walls={y:b.mv(qn('wall','32449.dat',44.,y,0.,d.rot('y',90)),S) for y in (-54.,-56.,-60.)}
 A=b.mv(qn('low-shaft','32209.dat',40.,0.,0.,d.rot('z',-90)),S)
 T=rz(A,P['drive'],np.array([40.,0.,0.]))
 def shift(tt,dy):return tt+[0,dy,0]
 cases={}
 for ztop,yy,side in [(-44.8,-56.,-1),(-49.3,-54.,1),(-49.3,-60.,-1)]:
  ww=walls[yy]; se=ztop-bounds(T)[1][1]; Q=shift(T,se)
  signed=np.arange(0.,2.001,.05)*side;lo=next(((float(v),w) for v in signed if (w:=crossing(shift(Q,v),ww))),None)
  spins=[]
  for z in np.linspace(0.,360.,73):
   if w:=crossing(rz(Q,z,np.array([40.,0.,0.])),ww):spins.append([float(z),w])
  cases[f'{ztop}/{yy}/{side}']={'fixed_unanchored_sheet_phase_probe':len(spins),'first_if_any':spins[0] if spins else None,
    'first_intentional_axial_hard_cross_if_any':lo,'pose_sample_count_phase':73,'pose_sample_count_axial':41}
 o={'physicalAcceptance':False,'poweredRelease':False,'doublePositiveRetentionProven':False,'allFrozenNative600Retained':True,
    'parts':{'paired_walls':'32449 OEM thin liftarm R2.4 nominal interior hole; ends are keyed, not the bearing','shaft':'32209 machined geometry not modified (OEM integral R3.2 flange)'},
    'native_unsigned_bore_and_output_hub_theoretical':'R3.2 has an ideal radial blocking annulus over the nominal R2.4 interior pin bore, but its outer entry is counterbored. Intentional stop witness must be checked. Both plates would need axle-independent structural anchorage. Raw EV3 hub 54725.dat U-shaped ends were not substituted.',
    'clearances_between_stock_gear_bottom_and_shoulder_top_mm':{'32209_topY_-44p8':0.,'32209_topY_-49p3':4.5,'nominal_required_32449_body_depth':4.,
     'remaining_unbeveled_shaft_projection_in_true_gear_for_-49p3':2.7},
    'lower_and_upper_trial_wall_stations':stations,'actual_native_wall_axle_local_checks':cases,
    'scope':'Fixed 90 degree digital candidate, stock wall mechanically UNATTACHED unless assembly evidence separately demonstrated. No friction or motor housing is credited to compensate.'}
 (H/'600-D-32449-local-shoulder-chamber.json').write_text(json.dumps(o,indent=2)+'\n')
 print('wall stations',[(k,[q[0] for q in v['strict_remainder']]) for k,v in stations.items()],flush=True)
 print('shaft-wall',cases,flush=True)
if __name__=='__main__':main()
