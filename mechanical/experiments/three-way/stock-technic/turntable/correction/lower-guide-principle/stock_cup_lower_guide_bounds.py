#!/usr/bin/env python3
"""Bound full native cup yaw by exact radial triangle slices. This compares topology, not a stocked catcher stand."""
import argparse,json,math,sys
from pathlib import Path
import numpy as np

def clip(P,y,lo):
 out=[]
 if not len(P):return out
 a=P[-1];sa=(a[1]>=y if lo else a[1]<=y)
 for b in P:
  sb=(b[1]>=y if lo else b[1]<=y)
  if sa!=sb:out.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
  if sb:out.append(b)
  a,sa=b,sb
 return out

def radial(P):
 q=np.asarray(P)[:,[0,2]];h=np.linalg.norm(q,axis=1).max()
 D=np.roll(q,-1,axis=0)-q;C=D[:,0]*(-q[:,1])-D[:,1]*(-q[:,0]);
 if (C>1e-9).all() or (C< -1e-9).all():return 0.,h
 z=np.sum(D*D,1);r=(-np.sum(q*D,1)/np.where(z>0,z,1)).clip(0,1)
 return np.linalg.norm(q+r[:,None]*D,axis=1).min(),h

def main():
 a=argparse.ArgumentParser();a.add_argument('src',type=Path);a.add_argument('out',type=Path);A=a.parse_args();sys.path.insert(0,str(A.src.resolve()));
 import build_572_four_point_preload_trial as o
 S,*_=o.lay();b=o.b
 T={k:b.mv(n,S,{'table':0}) for k,n in S.items() if n.get('meshId') and n['parent']=='table'}
 F={k:b.mv(n,S,{'table':0},k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k,n in S.items() if n.get('meshId') and n['parent']=='frame'}
 assert len(T)==24 and len(F)==185
 tests=[(-24,-16),(-32,-24),(-40,-32),(-48,-40),(-56,-48),(-64,-56),(-72,-64),(-80,-72),(-88,-80),(-96,-88),(-104,-96),(-112,-104),(-120,-112),(-128,-120)]
 G=[]
 def calc(D,y0,y1):
   acc=[]
   for k,mesh in D.items():
    if max(y0-mesh[...,1].max(),mesh[...,1].min()-y1)>1e-8:continue
    for j in np.flatnonzero((mesh[...,1].min(1)<=y1)&(mesh[...,1].max(1)>=y0)):
       W=clip(clip(mesh[j],y0,True),y1,False)
       if W:
          u,v=radial(W);acc.append((round(u,5),round(v,5),k,int(j)))
   return {'count':len(acc),'min_radius_witness':min(acc,key=lambda t:t[0]) if acc else None,'max_radius_witness':max(acc,key=lambda t:t[1]) if acc else None}
 for lo,hi in tests:
  d={'y_slab_mm':[lo,hi],'stock_rotating_surfaces':calc(T,lo,hi),'stock_stationary_surfaces':calc(F,lo,hi)};G.append(d);print(d,flush=True)
 # Project the same published native admissible cube centre samples through the worst arbitrary tilt ball.
 A.out.write_text(json.dumps({'physicalAcceptance':False,'hardwareRelease':False,'N_minus_one':False,'method':'Exact radial extrema of plane-clipped native triangle faces. All existing rotating cup surface points remain on their radial orbit; outside max radius with extra measured error allowance is continuously disjoint from the cup. Does NOT bound other moving bodies, unknown volume between surfaces, support or guard integrity.', 'baseline_600':'2ab1e370aaf993b19829c6c44450ec9c0934828c','native_cup_instance_count':24,'native_stationary_instance_count':185,'slabs':G,'frozen_cube_center_radius_max_mm':2.88751108,'any_attitude_centered_cube_radius_mm':math.sqrt(3)*28},indent=2)+'\n')
if __name__=='__main__':main()
