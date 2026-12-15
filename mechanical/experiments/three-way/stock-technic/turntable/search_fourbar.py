"""Nominal enumeration only: planar 4-bar, no link thickness or packing proof."""
import numpy as np

def cross(a, b): return a[0]*b[1]-a[1]*b[0]
from itertools import combinations
def J(a): return np.array([-a[1],a[0]])
def mag(a):return np.linalg.norm(a)
rows=[]
verts=[np.array([y,z],float) for y in range(-64,1,8) for z in range(-48,25,8) if y or z]
fixed=[np.array([y,z],float) for y in range(-80,1,8) for z in range(-136,-15,8)]
for p in verts:
 for a in fixed:
  v=p-a; w=J(p)-a; n=mag(v)
  if n < 16 or n > 112 or abs(round(n/8)*8-n)>1e-8 or abs(mag(w)-n)>1e-8:continue
  d=np.arctan2(cross(v,w),v@w)
  if 0.25 < abs(d) < np.pi-0.05:rows.append((p,a,n,d))
sol=[]
t=np.linspace(0,1,361)
for (p,a,n,d),(q,b,s,e) in combinations(rows,2):
 for p,a,n,d,q,b,s,e in [(p,a,n,d,q,b,s,e),(q,b,s,e,p,a,n,d)]:
  f=b-a;k=q-p;r=mag(k); fp=mag(f)
  if r<16 or r>72 or fp<24 or np.allclose(p,q):continue
  if mag(p-J(q))<16:continue
  v=p-a
  M=a+np.outer(np.cos(t*d),v)+np.outer(np.sin(t*d),J(v))
  W=b-M
  l=np.linalg.norm(W,axis=1)
  if np.min(l)<1e-6:continue
  U=W/l[:,None]
  h=(r*r+l*l-s*s)/(2*l)
  c=r*r-h*h
  if np.min(c)<9: continue
  V=U[:,::-1]*[-1,1]
  sign=np.sign(cross(b-p,k))
  if abs(sign)<1e-8:continue
  K=h[:,None]*U+sign*np.sqrt(c[:,None])*V
  if mag(K[-1]-J(k))>1e-6:continue
  ang=np.unwrap(np.arctan2(K[:,1],K[:,0]))-np.arctan2(k[1],k[0])
  if abs(ang[-1]-np.pi/2)>1e-7:continue
  ratio=np.diff(ang)/(abs(d)/(len(t)-1))
  if np.min(ratio)<-0.01:continue
  C=M-np.outer(np.cos(ang),p)-np.outer(np.sin(ang),J(p))
  if np.min(C[:,0])<-.01 or np.max(C[:,0])>58 or np.max(abs(C[:,1]))>20:continue
  # Lowest cube corner vs the nominal y=-28 support plane.
  floor=float(np.min(C[:,0]+28-28*(np.abs(np.cos(ang))+np.abs(np.sin(ang)))))
  ratio_end=float((ang[-1]-ang[-2])/(abs(d)/(len(t)-1)))
  score=max(abs(ratio))+.025*np.max(abs(C[:,1]))+.015*np.max(C[:,0])
  sol.append((round(float(score),4),a.tolist(),b.tolist(),p.tolist(),q.tolist(),float(n),float(s),round(float(np.rad2deg(d)),4),float(max(abs(ratio))),float(np.sqrt(c).min()),float(np.max(C[:,0])),float(np.max(abs(C[:,1]))),floor,ratio_end))
assert any(x[1:5] == ([-48.,-48.],[-32.,-96.],[-48.,0.],[-32.,-16.]) for x in sol), "lost reference"
print('paired grid anchors:',len(rows),'candidates:',len(sol))
for x in sorted(sol)[:24]:print(x)
print('Columns: score,A,B,P,Q,AP,BQ,input_deg,peak_secant,min_branch_h_mm,max_lift_mm,max_abs_z_mm,min_cube_minus_floor_mm,end_secant')
