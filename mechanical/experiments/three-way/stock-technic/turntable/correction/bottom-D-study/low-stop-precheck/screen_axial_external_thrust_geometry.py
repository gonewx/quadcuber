#!/usr/bin/env python3
"""Geometric feasibility of offset +/- axial thrust pads, not a formed bracket."""
import math,json,sys
from pathlib import Path
from itertools import product
import numpy as np
from bottom_D_external_geometry import candidates
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds,crossing
def trim_triangle(T,plane,sign):
 if len(T)==0:return []
 pts=[]
 for v,w in zip(T,np.roll(T,-1,axis=0)):
  va=(v[1]-plane)*sign
  wa=(w[1]-plane)*sign
  if va>=-1e-9:pts.append(v)
  if va*wa<0:pts.append(v+(w-v)*(va/(va-wa)))
 return pts
def ring_in_slab(Ts,lo,hi):
 R=[]
 for T in Ts:
  R+=trim_triangle(trim_triangle(T,lo,1),hi,-1)
 return max((math.hypot(t[0],t[2]) for t in R), default=-1.)
def vertical_hit(T,x,z):
 # Intersect at fixed x,z in the projected individual triangular faces.
 a,v,w=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]
 det=v[:,0]*w[:,2]-v[:,2]*w[:,0];m=abs(det)>1e-9
 D=np.where(m,det,1.)
 u=((x-a[:,0])*w[:,2]-(z-a[:,2])*w[:,0])/D
 s=(v[:,0]*(z-a[:,2])-v[:,2]*(x-a[:,0]))/D
 w=m&(u>=-1.e-8)&(s>=-1.e-8)&(u+s<=1+1.e-8)
 ys=(a[:,1]+u*v[:,1]+s*(T[:,2]-T[:,0])[:,1])[w]
 return max(ys,default=None)
def main():
 S,*_=lay();assert sum(bool(n.get('meshId')) for n in S.values())==600
 p={'table':90.,'drive':8.5-270.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 GT=b.mv(S['pinion-20'],S,p)
 cup={k:b.mv(n,S,p) for k,n in S.items() if n.get('meshId') and n['parent']=='table'}
 bands={}
 for yy in (-46.,-45.,-44.,-43.,-42.,-41.,-40.):
  q=sorted((ring_in_slab(v,yy,yy+1),k) for k,v in cup.items())
  bands[str(yy)]=dict(maximum_swept_radius_at_slab_mm=q[-1][0],from_instance=q[-1][1])
 profile={}
 for r in [4.,5.,6.,7.,7.5,8.,8.5,9.,9.5,10.,10.5]:
  ys=[]
  for t in np.linspace(0.,2*np.pi,721):
   z=vertical_hit(GT,40+r*np.cos(t),r*np.sin(t))
   if z is not None:ys.append(z)
  profile[str(r)]=dict(radial_sample_angle_count=721,native_stock_vertical_lines_hitting_top=len(ys),highest_mm=max(ys,default=None),lowest_mm=min(ys,default=None))
 out={'physicalAcceptance':False,'automaticPoweredRelease':False,'study':'Upper thrust might react via original 20T moved upward by integral flange, at +X away from cup. These are bounds only, not a mechanism or bearing fit. Tooth-top sampling does not prove uniform solid thrust land or simultaneous structural anchorage.',
  'continuous_rotating_cup_radial_envelope_by_Y_slab':bands,'original_32269_exposed_upper_edge_by_radius':profile}
 (H/'600-D-offset-gear-thrust-lane-precheck.json').write_text(json.dumps(out,indent=2)+'\n')
 print('cup sweep',bands)
 print('native gear upper',profile)
if __name__=='__main__':main()
