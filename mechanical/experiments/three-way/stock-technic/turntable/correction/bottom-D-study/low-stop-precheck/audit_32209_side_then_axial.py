#!/usr/bin/env python3
"""Alternative local insertion search: original frame not removed; no drive."""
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
 for f in (H/'assets').glob('*.dat'):b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 assert sum(bool(n.get('meshId')) for n in S.values())==600
 cmd="""const m=require('./mechanism'),i=m.initial();
 console.log(JSON.stringify([0,45,90].map(crank=>({v:crank,p:m.geom({...i,crank,jaw:12,deckDeg:90})}))));
 """
 samples=json.loads(subprocess.check_output(['node','-e',cmd],cwd=b.td,text=True))
 Z=np.array([40.,0.,0.]);out={}
 A=b.mv(dict(id='test-axle',meshId='32209.dat',parent='frame',position=[40,0,0],quaternion=d.rot('z',-90)),S)
 A=A+[0,-44.8-bounds(A)[1][1],0]
 for yaw,p0 in itertools.product((90.,270.),samples):
  p={**p0['p'],'table':yaw,'drive':8.5-3*yaw,'jaw_gear':112.5}
  g=b.mv(S['pinion-20'],S,p)
  rest={k:b.mv(n,S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and k not in ('pinion-20','motor-drive-axle')}
  D={k:bounds(t) for k,t in rest.items()};a=rz(A,p['drive'],Z)
  group={}
  def hit(xyz):
   T=g+xyz
   for k in candidates(T,D):
    if w:=crossing(T,rest[k]):return dict(interfering_original_instance=k,witness_xyz_mm=w)
   return None
  for h in (7.5,9.,12.):
   axial=None
   for dy in np.linspace(h,0,31):
    if x:=hit([0,dy,0]):
     axial=dict(offset_Y=float(dy),**x);break
   rr={'axial_leg_stock_nonmating_first':axial,'lateral':{}}
   for ax,sign in itertools.product((0,2),(-1,1)):
    for t in np.linspace(64.,0.,129):
     xyz=np.array([0.,h,0.]);xyz[ax]=t*sign
     if x:=hit(xyz):r=dict(offset_mm=float(t),**x);break
    else:r=None
    # Y offset above shaft tip, thus a full prior lateral slide cannot
    # collide its keyed blade. Report any native alignment contact in axial separately.
    rr['lateral'][('X' if ax==0 else 'Z')+('+' if sign>0 else '-')]=r
   group[str(h)]=rr
  k=f'cup{yaw:g}-crank{p0["v"]:g}';out[k]=group
  print(k,[(h,r['axial_leg_stock_nonmating_first'],[(s,None if v is None else v['interfering_original_instance']) for s,v in r['lateral'].items()]) for h,r in group.items()],flush=True)
 result={'physicalAcceptance':False,'poweredRelease':False,'same_frozen_original_frame':True,
         'specific_sweep_only':'32269 from one 64mm side at Y+7.5/+9/+12, then limited coaxial approach; original stationary 32209 short-key up; three actual frozen rocker poses as an assembly comparison, not a command to turn current jammed hardware. No tooth timing, load or snap/wall clearance beyond the inspected rigid samples.',
         'candidate_approaches':out}
 (H/'600-D-32209-stock-side-approach.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
