#!/usr/bin/env python3
"""Compare mating polygons to distinguish common CAD key overlap from shoulder intrusion."""
import math,json,sys
from pathlib import Path
import numpy as np
from bottom_D_external_geometry import rz
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from build_572_four_point_preload_trial import lay,b,d
from native_check import bounds
C=np.array([40.,0.,0.])
N=1440
THETA=np.arange(N)*2*np.pi/N
R=np.column_stack((np.cos(THETA),np.sin(THETA)))
def segments(A,y):
 # Avoid a coincident CAD facet at a depth sample: an exact transverse plane
 # in each local triangle interior intersects in 0 or 1 segments.
 D=[]
 for T in A:
  L=T[:,1]-y
  if np.min(L)>=0 or np.max(L)<=0:continue
  Q=[]
  for i,j in ((0,1),(1,2),(2,0)):
   if L[i]*L[j]<0:
    Q.append(T[i]+(T[j]-T[i])*(L[i]/(L[i]-L[j])))
  if len(Q)==2:
   v=np.array(Q)[:,[0,2]]-C[[0,2]];D.append(v)
 return np.asarray(D)
def rays(S,mask):
 d=S[:,1]-S[:,0];a=S[:,0]
 m=d[:,1][None]*R[:,0,None]-d[:,0][None]*R[:,1,None]
 u=a[None,:,0]*R[:,1,None]-a[None,:,1]*R[:,0,None]
 r=np.divide((a[:,0]*d[:,1]-a[:,1]*d[:,0])[None],m,out=np.zeros_like(m),where=abs(m)>1.e-10)
 f=np.divide(u,m,out=np.zeros_like(m),where=abs(m)>1.e-10)
 good=(abs(m)>1e-10)&(f>=-1e-7)&(f<=1.0000001)&(r>1e-6)&(r<mask)
 res=np.min(np.where(good,r,np.inf),axis=1)
 return res
def metrics(f,m):
 good=np.isfinite(f)&np.isfinite(m); assert np.count_nonzero(good)>1000
 q=np.where(good,f,0)-np.where(good,m,0); p=int(np.argmin(np.where(good,q,np.inf)));return dict(rays_having_two_comparable_inner_loops=int(good.sum()),most_negative_radial_mm=float(q[p]),max_axis_gap_mm=float(q[good].max()),degrees_for_min=float(p*360/N),negative_ray_count=int(np.count_nonzero(q[good]<-1.e-6)),geared_hole_radius_at_min_mm=float(f[p]),shaft_radius_at_min_mm=float(m[p]))
def main():
 S,*_=lay()
 for f in (H/'assets').glob('*.dat'):b.ac.RAW[f.name]=['0 FILE '+f.name,*f.read_text(encoding='utf-8-sig').splitlines()]
 p={'table':90.,'drive':8.5-270,'crank':0.,'jaw_left':12.,'jaw_right':12.}
 Q=rz(b.mv(dict(id='shaft',meshId='32209.dat',parent='frame',position=[40,-66.8,0],quaternion=d.rot('z',-90)),S),p['drive'],C)
 # Locate native top explicitly rather than assume centered LDraw datum.
 Q=Q+[0,-44.8-bounds(Q)[1][1],0]
 A=rz(b.mv(S['motor-drive-axle'],S),p['drive'],C)+[0,-4,0]
 G=b.mv(S['pinion-20'],S,p)
 rec=[]
 for off,y in ((7.15,-44.8273),(6.5,-45.1351),(4.25,-46.3237),(2.,-47.3327),(0.,-46.4013),(0.,-48.1293),(0.,-50.2637),(0.,-51.4361)):
  g=rays(segments(G+[0,off,0],y),4.)
  q=rays(segments(Q,y),3.)
  A0=rays(segments(A,y),3.)
  assert np.isfinite(q).all() and np.isfinite(A0).all()
  qa=metrics(g,q);old=metrics(g,A0)
  rec.append(dict(gear_world_up_offset_mm=off,world_y_mm=y,new_32209=qa,original_3706_offset_minus4=old,maximum_profile_difference_mm=float(abs(q-A0).max())))
  print(off,y,qa,old,flush=True)
 o=dict(no_hardware_acceptance=True,phase_axis_same=True,rays_per_slice=N,results=rec,
        limit='Uniform angular probe of exact native triangulated transverse sections, not measured ABS clearance. Near-entry differences between blunt 32209 and beveled 3706 are explicit. Both see any common section-bore mismatch separately as mating geometry. Does not evaluate torque, force, remaining square-key thickness, moisture, or molded tolerances.')
 (H/'600-D-32209-3706-local-key-profile.json').write_text(json.dumps(o,indent=2)+'\n')
if __name__=='__main__':main()
