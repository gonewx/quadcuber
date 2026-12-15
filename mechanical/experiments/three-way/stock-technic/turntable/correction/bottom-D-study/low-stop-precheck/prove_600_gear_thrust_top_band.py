#!/usr/bin/env python3
"""Continuous annular top-land trace; fit/loads not inferred."""
import itertools, math, json,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b
from native_check import bounds
TAU=2*math.pi
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm(a):return math.hypot(*a)
def open_touch_radius(lo,hi,edges):
 R={lo,hi}
 for a,b in edges:
  d=b-a;v=float(d@d);t=float(-a@d/v)
  for rr in [norm(a),norm(b)]+([norm(a+t*d)] if 0<t<1 else []):
   if lo<rr<hi:R.add(rr)
 for (a,z),(b,w) in itertools.combinations(edges,2):
  d=z-a;e=w-b
  u=cross(d,e)
  if abs(u)<1e-12:continue
  j=cross(b-a,e)/u;k=cross(b-a,d)/u
  if 0<=j<=1 and 0<=k<=1:
   rr=norm(a+j*d)
   if lo<rr<hi:R.add(rr)
 return sorted(R)
def angle_subs(r,E):
 B={0.,TAU}
 for a,b in E:
  d=b-a; v=d@d; x=2*(a@d);y=a@a-r*r;det=x*x-4*v*y
  if det<-1e-10:continue
  c=math.sqrt(max(0.,det))
  for t in ((-x+c)/(2*v),(-x-c)/(2*v)):
   if -1e-9<t<1+1e-9:
    j=a+t*d;B.add(math.atan2(j[1],j[0])%TAU)
 return sorted(B)
def arc_status(t1,t2,r,TR):
 th=(t1+t2)/2;xy=np.array([r*math.cos(th),r*math.sin(th)])
 E=np.roll(TR,-1,axis=1)-TR;C=xy-TR
 sign=E[:,:,0]*C[:,:,1]-E[:,:,1]*C[:,:,0]
 return bool(((sign.min(1)>=-1e-10)|(sign.max(1)<=1e-10)).any())
def prove(TR,lo,hi):
 K={}
 for T in TR:
  for a,b in zip(T,np.roll(T,-1,axis=0)):
   if norm(b-a)<1e-9:continue
   if not(min(norm(a),norm(b))<hi+norm(b-a)):continue
   n=tuple(sorted((tuple(a.round(10)),tuple(b.round(10)))))
   if n not in K:K[n]=(a,b)
 E=list(K.values()); del K
 R=open_touch_radius(lo,hi,E)
 points=sorted(set(R+[(a+b)/2 for a,b in zip(R,R[1:]) if b-a>1e-9]))
 bad=[]; az=0
 for r in points:
  A=angle_subs(r,E)
  for a,b in zip(A,A[1:]):
   if b-a<1e-9:continue
   az+=1
   if not arc_status(a,b,r,TR):bad.append((r,a,b))
 return dict(radius_mm=[lo,hi],triangulated_top_count=len(TR),critical_radii_count=len(R),
             tested_radius_and_midpoint_count=len(points),azimuth_intervals_checked=az,has_continuous_coverage=not bool(bad),first_gap=bad[0] if bad else None)
def main():
 S,*_=lay()
 p={'table':90.,'drive':8.5-270.,'crank':0.,'jaw_left':12.,'jaw_right':12.,'jaw_gear':112.5}
 T=b.mv(S['pinion-20'],S,p);axis=[40.,0.]
 top=T[((abs(T[:,:,1]+44.0)).max(1)<1.e-7)][:,:,[0,2]]-axis
 band=prove(top,7.04,7.28)
 wider=prove(top,7.04,7.45)
 negative=prove(top,8.6,8.7)
 assert band['has_continuous_coverage'] and not wider['has_continuous_coverage'] and not negative['has_continuous_coverage']
 Q=[]
 for name,z in [('fix-underpan-right-0',0),('fix-underpan-right-48',48)]:
  n=S[name]
  assert n['partId']=='32278' and n['position']==[24,-112,z]
  q=b.ac.RAW['32278.dat']
  # Native 15L long axis holes on x=24+8k, minus+positive 7.
  assert len(q)>0 and ((64-24)/8)==5
  Q.append(dict(native_instance=name,oem_part='32278',bore_axis='+Y',hole_centers_mm=[[56,-112,z],[64,-112,z],[72,-112,z]],evidence='native 15L 8mm drilled row; mount stock connectors without omission of the old bed; complete thrust bracket not designed or measured at either row'))
 o=dict(physicalAcceptance=False,automaticPoweredRelease=False,
        rotating_20T_y_top_annulus=band,wider_annulus_negative=wider,radial_tooth_negative=negative,
        possible_independent_force_return_native_hole_rows=Q,
        proof='Own top planar triangles only; exact circle/triangle split at edge-circle crossings. Radius intervals split at projected vertices, tangencies to individual edges, and intersections of those edges, so edge-order topology and existence of open angular gaps are invariant in each interval. Numerical feature collapse tested below 1e-9 mm/rad. No assembly or static fit implied for prospective return or roller. Gear/cube mechanically separate.',
        tentative='Top axial stop may react through genuine 20T top annulus and a separate original captive smooth roller span in [47.04,47.28] at Z=0, but a single point, sampled lip or attached-at-one-hole bracket is not acceptance. For a real direct stop need axial capture both directions, retractable use, all phases no binding, and actual load return to both known rows.')
 (H/'600-D-continuous-20T-top-annulus-and-return-holes.json').write_text(json.dumps(o,indent=2)+'\n')
 print(o)
if __name__=='__main__':main()
