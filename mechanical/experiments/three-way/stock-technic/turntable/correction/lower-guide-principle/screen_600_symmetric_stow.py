#!/usr/bin/env python3
"""See whether frozen 600 leaves a clear manual Z-withdrawal line for either proposed unmounted OEM rail."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np

def main():
 a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);arg=a.parse_args();sys.path.insert(0,str(arg.source.resolve()))
 import build_572_four_point_preload_trial as o
 from native_check import bounds,crossing
 from build_551_return_cup_keeper import cube_box,exact_box_tri
 S,*_=o.lay();b=o.b
 J="const m=require('./mechanism'),s=m.initial();console.log(JSON.stringify([0,90].map(crank=>m.geom({...s,crank,jaw:12,deckDeg:90}))));"
 Q=json.loads(subprocess.check_output(['node','-e',J],cwd=b.td));series=[]
 C=cube_box([0,0,0],0)
 for nominal_crank_deg,p in zip((0,90),Q):
  p['jaw_gear']=p['jaw_left']*30/3.2
  X={k:b.mv(v,S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,v in S.items() if v.get('meshId')};Y={k:bounds(t) for k,t in X.items()}
  for sign in (-1,1):
   for y in (-28,-32):
    for x in (0,):
     D=dict(id='hypothetical-stock-32524',parent='frame',partId='32524',meshId='32524.dat',position=[x,y,32*sign],quaternion=o.d.rot('y',90));T=b.mv(D,S);lo,hi=bounds(T);Z={};K=[];G=[]
     for u in np.linspace(0,48,97):
      z=np.array([0,0,u*sign]);a,b0=lo+z,hi+z;H=[];U=[]
      for k,(c,d) in Y.items():
       if np.maximum(a-d,c-b0).max()>=-1e-7:continue
       if w:=crossing(T+z,X[k]):
        H.append(k)
        if k not in Z:Z[k]={'withdraw_mm':float(u),'witness_xyz_mm':w}
      if np.maximum(a-C[1],C[0]-b0).max()<-1e-7 and (w:=exact_box_tri(T+z,C)): U=w
      if H or U:K.append(float(u))
      if U:G.append({'withdraw_mm':float(u),'witness_xyz_mm':U})
     r={'planning_crank_deg':nominal_crank_deg,'geometry_joint_deg':p['crank'],'seat_yaw_deg':p['table'],'nominal_opening_mm':p['jaw_left'],'stock_start_xyz_mm':D['position'],'withdrawal_direction':'Z+' if sign>0 else 'Z-', 'samples_each_0p5mm':97,'blocked_stations':K,'machine_strict_witnesses':Z,'box_strict_witnesses':G};series.append(r)
     print((p['crank'],y,sign),len(K),min(K) if K else None,next(iter(Z.items()),None),flush=True)
 arg.output.write_text(json.dumps({'physicalAcceptance':False,'N_minus_one':False,'development_only':True,'scope':'Only a loose OEM 32524 shape moved from the nominated catch site along Z to a storage position. This is not a mount, latch, installed catcher, an automated operation, a continuous swept-contact proof, or permission to move hardware.', 'tested_paths':series},indent=2)+'\n')
if __name__=='__main__':main()
