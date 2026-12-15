#!/usr/bin/env python3
"""Rigid insertion route checks with existing 600 native stock geometry; no instructions for moving hardware."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from d_geometry import turn_y
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);A=p.parse_args()
 sys.path.insert(0,str(A.source.resolve()))
 from native_check import bounds,crossing
 from build_572_four_point_preload_trial import lay,b
 S,*_=lay();N='motor-drive-axle';wheel='pinion-20';Z=np.array([40.,-64.,0.]);O=np.array([40.,-80.,0.])
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 V=b.mv(S[N],S);L,U=bounds(V)
 # Original-stock wheel attached to its real bore and true motor hub, both captured separately.
 records={}
 for deg in (0.,90.,180.,270.):
  now={'table':deg,'drive':8.5-3*deg,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
  T=(V-Z)@turn_y(now['drive']).T+Z
  outlo,outhi=bounds(T)
  cup=[k for k,n in S.items() if n.get('meshId') and n['parent']=='table'];assert len(cup)==24
  base={k:b.mv(n,S,now,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None)
        for k,n in S.items() if n.get('meshId') and k not in (N,wheel)}
  hub=b.mv(S['motor-table'],S,k='99617c01.dat');H=(hub-O)@turn_y(now['drive']).T+O
  gear=b.mv(S[wheel],S,now)
  allp={}
  for mode in ('full_stock_model','during_assembly_before_rotating_cup_and_pinion_models'):
   sel=[]
   for k,W in base.items():
    if mode!='full_stock_model' and k in cup:continue
    e,f=bounds(W)
    if max((e-outhi)[[0,2]].max(),(outlo-f)[[0,2]].max())>=-1e-7:continue
    sel.append((k,W,e,f))
   result={}
   for tag,positions in {'from_modelled_outside_above_offsets_Y_mm':np.linspace(100.,-4.,417),
                         'from_modelled_outside_below_offsets_Y_mm':np.linspace(-100.,-4.,385),
                         'positive_axial_return_near_candidate':np.linspace(-4.,-3.0,21),
                         'extra_negative_axial_travel_near_candidate':np.linspace(-4.,-8.,81)}.items():
    hit={};first=None;poses=0;named={wheel:[],'true_EV3_rotor_hub':[]}
    if mode!='full_stock_model' and tag.startswith(('positive','extra')):continue
    for i,offset in enumerate(positions):
     V0=np.array([0,float(offset),0]);Q=T+V0;u,m=outlo+V0,outhi+V0; h=[]
     for k,W,a,b0 in sel:
      if np.maximum(u-b0,a-m).max()>=-1e-7:continue
      if w:=crossing(Q,W):
       if k not in hit:hit[k]={'Y_relative_to_original_mm':float(offset),'native_point_world_mm':w}
       h.append(k)
     if h:
      poses+=1
      if first is None:first={'Y_relative_to_original_mm':float(offset),'strict':h}
     for k,W in ((wheel,gear),('true_EV3_rotor_hub',H)):
      if mode!='full_stock_model' and k==wheel:continue
      if w:=crossing(Q,W):
       if not named[k]:named[k].append({'offset_mm':float(offset),'first_nominal_point':w})
     if i==len(positions)-1: atEnd=h
    result[tag]={'sample_count':len(positions),'number_of_poses_with_other_hard_interference':poses,'first_strict_pose':first,
                 'first_each_part_witness':hit,'last_pose_hard_interference':atEnd,'separate_named_fit_meshes':named}
   allp[mode]=result
  records[str(deg)]=allp
  print(deg,[(m,{n:(r['number_of_poses_with_other_hard_interference'],r['first_strict_pose']) for n,r in cuts.items()}) for m,cuts in allp.items()],flush=True)
 A.output.write_text(json.dumps({'physicalAcceptance':False,'actuatorCommand':False,'stickerCommit':0,'scope':'A necessary geometric condition of coaxial 3706 slide only: no cube, no force, no insertion authorization. Existing OEM model from 9b1bc611; inspection also tests temporarily absent rotating cup/pinion, not a version ready to solve.',
  'gear_and_motor_rotor_only_named_hole_pairs':True,'axis':'world Y at X40,Z0','nominal_target_y_from_original_mm':-4.,
  'hardwareRetention':'UNVERIFIED; no positive catch or axial stop proved by any path.','records_by_modelled_yaw_deg':records},indent=2)+'\n')
if __name__=='__main__':main()
