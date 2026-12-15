#!/usr/bin/env python3
"""Directly compare all three local operations within one parked assembly pose."""
import itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
from bottom_D_external_geometry import candidates,rz
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def main():
 S,*_=lay()
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 for f in (H/'assets').glob('*.dat'):b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 cmd="""const m=require('./mechanism'),i=m.initial();
 console.log(JSON.stringify([45,90].map(crank=>({v:crank,p:m.geom({...i,crank,jaw:12,deckDeg:90})}))));
 """
 samples=json.loads(subprocess.check_output(['node','-e',cmd],cwd=b.td,text=True))
 Z=np.array([40.,0.,0.]);out={}
 A=b.mv(dict(id='test-axle',meshId='32209.dat',parent='frame',position=[40,0,0],quaternion=d.rot('z',-90)),S)
 A=A+[0,-44.8-bounds(A)[1][1],0]
 for yaw,p0 in itertools.product((90.,270.),samples):
  p={**p0['p'],'table':yaw,'drive':8.5-3*yaw,'jaw_gear':112.5}
  g=b.mv(S['pinion-20'],S,p);a=rz(A,p['drive'],Z)
  rest={k:b.mv(n,S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and k not in ('pinion-20','motor-drive-axle')}
  rotor=rz(b.mv(S['motor-table'],S,k='99617c01.dat'),p['drive'],Z)
  D={k:bounds(t) for k,t in rest.items()}
  R={}
  for tag,T,XYZ in (('A_axis_before_gear',a,[[0,y,0] for y in np.linspace(80,0,321)]),
                    ('B_stock_gear_from_+X_above_axis',g,[[x,7.5,0] for x in np.linspace(64,0,257)]),
                    ('C_stock_gear_down_7p5',g,[[0,y,0] for y in np.linspace(7.5,0,151)])):
   strict={}; named={}
   for i,xyz in enumerate(XYZ):
    q=T+xyz
    for k in candidates(q,D):
     if k not in strict and (w:=crossing(q,rest[k])):strict[k]=dict(index=i,xyz=w)
    for k,m in [('EV3_native_rotor',rotor)]+([] if tag.startswith('A') else [('OE_32209_key_or_shoulder',a)]):
     if k not in named and (w:=crossing(q,m)):named[k]=dict(index=i,xyz=w)
   R[tag]=dict(sample_count=len(XYZ),original_other_stock_strict=strict,separate_named_mating_strict=named)
  key=f'static_cup{yaw:g}_crank{p0["v"]:g}';out[key]=R
  print(key,R,flush=True)
 (H/'600-D-32209-stock-three-step-parked-path.json').write_text(json.dumps(dict(
   physicalAcceptance=False,automaticPoweredRelease=False,fixed_actual_rocker_and_cup_in_same_pose_each_candidate=True,
   phase_indexing_and_positive_fixed_axial_stops_still_unproven=True,loaded_real_key_unknown=True,
   original_stock_wall_unchanged=True,
   settled_same_one_pose_each=out),indent=2)+'\n')
if __name__=='__main__':main()
