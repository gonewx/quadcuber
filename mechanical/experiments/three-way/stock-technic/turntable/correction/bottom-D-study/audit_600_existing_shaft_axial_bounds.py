#!/usr/bin/env python3
"""Existing 3706 hypothetically translated along its actual axis; no new part, no release."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from d_geometry import turn_y
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);A=p.parse_args()
 sys.path.insert(0,str(A.source.resolve()))
 from native_check import bounds,crossing
 from build_572_four_point_preload_trial import lay,b
 S,*_=lay();N='motor-drive-axle';Z=np.array([40.,-64.,0.]);H=b.mv(S[N],S);h=bounds(H)
 G={k:b.mv(n,S,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items()
     if n.get('meshId') and k not in (N,'pinion-20')}
 RC=np.max(np.linalg.norm((H-Z)[:,:,[0,2]],axis=2)); minR=40.-RC
 cuplist=[k for k,n in S.items() if n.get('meshId') and n['parent']=='table']
 CUP={k:{'bottom_y_mm':float(bounds(G[k])[0][1]),'radius_upper_mm':float(np.max(np.linalg.norm(G[k][:,:,[0,2]],axis=2)))} for k in cuplist}
 gear=b.mv(S['pinion-20'],S); motor=b.mv(S['motor-table'],S,k='99617c01.dat')
 span=lambda v:list(float(u[1]) for u in bounds(v))
 GA,GB=span(gear);RA,RB=span(motor)
 g=40.;withClip=[]; # Neither through-bore gross axial overlap is a measured load surface.
 for mm in (0.,3.8,4.,4.8,5.,6.):
  L,HIGH=h[0][1]-mm,h[1][1]-mm
  gaps={}
  for k,x in CUP.items():
   # Literal separation using one of two scalar support directions. At least one strict positive bound is needed.
   y=float(x['bottom_y_mm']-HIGH)
   r=float(minR-x['radius_upper_mm'])
   gaps[k]={'vertical_mm':y,'radial_mm':r,'one_axis_separation_lower_mm':max(y,r)}
  best=min(gaps,key=lambda k:gaps[k]['one_axis_separation_lower_mm'])
  withClip.append({'down_axis_mm':mm,'shaft_ends_nominal_y_mm':[L,HIGH],'global_strict_cup_clear_from_envelope':gaps[best]['one_axis_separation_lower_mm']>1e-8,
    'smallest_conservative_separation_mm':gaps[best]['one_axis_separation_lower_mm'],'limiting_cup_instance':best,
    'not_a_proof_if_nonpositive':True,'gross_20t_axial_overlap_mm':max(0,min(HIGH,GB)-max(L,GA)),
    'gross_ev3_hub_axial_overlap_mm':max(0,min(HIGH,RB)-max(L,RA)),
    'per_existing_cup_instance':gaps})
 original_closed=withClip[0];assert not original_closed['global_strict_cup_clear_from_envelope']
 for mm in (4.,4.8):
  r=next(c for c in withClip if c['down_axis_mm']==mm);assert r['global_strict_cup_clear_from_envelope']
 # Single installed yaw=0 vertical slide; compare stock hard bodies at fixed 600 pose while both shafts share the same hypothetical tooth index.
 lo=np.array([bounds(v)[0] for v in G.values()]);hi=np.array([bounds(v)[1] for v in G.values()]);NAMES=list(G)
 sweep={}
 for phase in (0.,8.5):
  Z0=np.array([40.,-80.,0.]);m=(motor-Z0)@turn_y(phase).T+Z0
  T=(H-Z)@turn_y(phase).T+Z
  contacts={};housing={};fits=[]
  for q in np.linspace(0,5.,51):
   W=T+[0,-q,0];x,f=bounds(W)
   for i in np.flatnonzero(np.maximum(x-hi,lo-f).max(1)<-1e-7):
    k=NAMES[i]
    if k in contacts:continue
    if (w:=crossing(W,G[k])) is not None:contacts[k]={'down_axis_mm':float(q),'witness_xyz_mm':w}
   if (j:=crossing(W,m)) is not None:fits.append({'offset_mm':float(q),'first_mesh_point_mm':j})
  sweep[str(phase)]={'named_housing_and_other_installed_stock_crossings':contacts,'named_co_rotating_EV3_hub_interface_separate':fits,
    'installed_depths_only':[0,5,.1],'gear_bore_excluded_from_other_stock':True}
 A.output.write_text(json.dumps({'physicalAcceptance':False,'actuatorCommand':False,'stickerCommit':0,
   'hypothesis_not_installation':'Same 3706 with changed axial stack only. The original phase/fixture has not been physically installed. Sleeve/positive stop, real insertion corridor, rotation of coupled actual motor and load margins unmeasured. One installed axial range is NOT a from-outside assembly proof.',
   'pure_cup_clearance_logic':'For every rotating cup mesh at every angle, use whole original max XZ radius or lowest Y (both invariant). The axially displaced, inward-most shaft radial distance is bounded under any rotation about its own current Y axis. Separation positive if either bound excludes all overlap. Bounds are sufficient not necessary.',
   'asset_ids':'600 original shaft3706 gear32269 cup18938 and true output rotor99617c01; cases still 99550c01',
   'stock_shaft_radial_upper_from_local_axis_mm':RC,'min_radial_from_cup_center_mm':minR,'pinion_gross_axial_bounds_mm':[GA,GB],'motor_rotor_gross_axial_bounds_mm':[RA,RB],
   'nominal_same_stock_axial_cases':withClip,'sampled_yaw_zero_axial_move':sweep},indent=2)+'\n')
 for r in withClip:print(r['down_axis_mm'],r['smallest_conservative_separation_mm'],r['limiting_cup_instance'],r['gross_20t_axial_overlap_mm'],r['gross_ev3_hub_axial_overlap_mm'])
 print('other nearby stock crossings',[(k,v['named_housing_and_other_installed_stock_crossings']) for k,v in sweep.items()])
if __name__=='__main__':main()
