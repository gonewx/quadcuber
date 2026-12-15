#!/usr/bin/env python3
"""Original cup relative axial assembly screen, not a fitting/stop claim or assembly instruction."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from d_geometry import turn_y
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);A=p.parse_args()
 sys.path.insert(0,str(A.source.resolve()))
 from native_check import bounds,crossing
 from build_572_four_point_preload_trial import lay,b
 S,*_=lay();nax='motor-drive-axle';npin='pinion-20';origin=np.array([40.,-64.,0.])
 run={}
 for off in (0.,8.5,-8.5):
  pose={'table':0.,'drive':off,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
  CUP={k:b.mv(n,S,pose) for k,n in S.items() if n.get('meshId') and n['parent']=='table'}
  REST={k:b.mv(n,S,pose,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and k not in CUP}
  REST[nax]=(REST[nax]-origin)@turn_y(off).T+origin+[0,-4,0]
  C={k:bounds(V) for k,V in CUP.items()};keys=list(REST)
  E=np.asarray([bounds(REST[k]) for k in keys]);L,H=E[:,0],E[:,1]
  out={'actual_tooth_pairs':{},'known_original_mating_bearing_only':{},'all_other_stock':{}}
  for mm in np.linspace(64.,0.,257):
   V=np.array([0,mm,0])
   for k,T in CUP.items():
    a,z=C[k];ls=np.maximum(a+V-H,L-z-V).max(1)
    for j in np.flatnonzero(ls<-1e-7):
     f=keys[j]
     g=('actual_tooth_pairs' if k=='rotating-ring' and f==npin else
        'known_original_mating_bearing_only' if k=='rotating-ring' and f=='fixed-ring' else 'all_other_stock')
     if (s:=crossing(T+V,REST[f])) is None:continue
     x=out[g].setdefault(k+' + '+f,{'upper_cup_separation_Y_mm_at_first_witness':float(mm),'first_native_witness_xyz_mm':s,
         'intersecting_sample_count':0,'final_seated_sample_has_this_intersection':False})
     x['intersecting_sample_count']+=1
     if mm==0:x['final_seated_sample_has_this_intersection']=True
  run[str(off)]=out
  print(off,{k:len(v) for k,v in out.items()},out['actual_tooth_pairs'],list(out['all_other_stock'].items())[:4],flush=True)
 A.output.write_text(json.dumps({'physicalAcceptance':False,'stickerCommit':0,'actuatorCommand':False,
 'scope':'One-axis vertical assembly approach of all 24 original cup pieces considered a rigid stock subassembly, original 600 total and idle jaws assumed, original shaft math lowered by 4 mm. Not a rebuild, force check, snap fit or installed drop safety. Checks strict crossings only in nominal position samples and treats the genuine 18938/18939 bearing separately.',
 'cup_vertical_start_mm':64,'sample_count_each':257,'vertical_step_mm':.25,'base_movie':'q=12 then no motion reported or authorized',
 'by_hypothetical_index_deg':run},indent=2)+'\n')
if __name__=='__main__':main()
