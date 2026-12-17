"""Original wheel and applicable forward shape, no dependency on neighboring scratch paths."""

import hashlib, subprocess

from pathlib import Path

import numpy as np

import geometry as g

STOCK='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'

DAT='mechanical/experiments/three-way/stock-technic/four-arm/b2/ldraw/24316.dat'

SHA='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'

UPDOWN=((137,138,143),(146,147,152))

def load(b,s):
 M=g.load(b)
 B=subprocess.check_output(['git','-C',str(s),'show',f'{STOCK}:{DAT}'])
 assert hashlib.sha256(B).hexdigest()==SHA
 M.files['24316.dat']=B.decode().splitlines()
 return M

def pmesh(M,n,x,r):
 assert np.linalg.det(r)>.999999
 return n,M.mesh(n)@r.T*.4+x

def ready(A):return {i:(n,T,np.zeros(3))for i,(n,T) in A.items()}

def state(M,q=0.):
 P=dict(enumerate(M.state_parts({'R':(q,0.)}),1))
 A={i:(p.name,M.world(p))for i,p in P.items() if p.arm=='R'and p.head}
 assert len(A)==73 and [A[i][0] for i in (137,138,143,144,145)]==['32449.dat','32449.dat','32062.dat','42610.dat','50945_nominal.dat']
 return P,A

def shaped(M,P,A,sg,h=.8):
 O=dict(A); roots=[]
 for ip,im,i in UPDOWN:
  k=ip if sg>0 else im
  p=P[k];w=P[i];J=np.array([0.,0.,float(sg)])
  rr=w.rot
  if rr[:,0]@J<0:rr=rr@np.diag([-1.,1.,-1.])
  assert np.allclose(rr[:,0],J)
  O[k]=(p.name,A[k][1]-8*p.rot[:,2])
  rootIDs=[i-1,i-4]
  centres=np.array([P[rrr].pos*.4 for rrr in rootIDs]);centres[:,2]=p.pos[2]*.4
  # Native 32449 uses axle holes at z=-30,+30 and ordinary circular holes at z=-10,+10.
  old= np.array([p.pos*.4+p.rot[:,2]*x*.4 for x in (-10.,-30.)])
  new= np.array([p.pos*.4+p.rot[:,2]*x*.4-8*p.rot[:,2] for x in (10.,-10.)])
  assert np.allclose(old,centres)and np.allclose(new,centres)
  O[i]=pmesh(M,'24316.dat',w.pos*.4+(-7.2-h)*J,rr)
  roots.append(dict(wheel_axle_id=i,removed_radial_support_cheek_id=k,supported_only_on_remaining_32449_id=(im if sg>0 else ip),
   world_axis_centre_unchanged_mm=(w.pos*.4).tolist(),new_axle_world_extents_W_mm=[float(O[i][1][...,2].min()),float(O[i][1][...,2].max())],
   original_two_back_mount_axis_ids=rootIDs,original_and_reindexed_axis_centre_points_mm=centres.tolist(),
   old_housing_hole_style=["round","cross"],new_housing_hole_style=["round","round"],
   original_axis_support_centres_W_mm=[-6,6],new_one_support_CAD_usable_span_W_mm=sorted([-4*sg,-8*sg]),
   axle_plus_or_minus_stem_end_capture_not_added=True))
 return O,roots

def face_area(A,B,W):
 def cross(a,b): return float(a[0]*b[1]-a[1]*b[0])
 def sarea(P):return sum(cross(a,b)for a,b in zip(P,P[1:]+P[:1]))/2. if len(P)>2 else 0.
 def clip(P,Q):
  Q=Q if sarea(Q)>0 else Q[::-1]
  for a,b in zip(Q,Q[1:]+Q[:1]):
   m=[]
   for x,y in zip(P,P[1:]+P[:1]):
    d,e=cross(b-a,x-a),cross(b-a,y-a)
    if d>=0.:m.append(x)
    if d*e<0.:m.append(x+(y-x)*(d/(d-e)))
   P=m
   if not P:break
  return P
 i,j=(np.flatnonzero(np.all(abs(T[...,2]-W)<1e-8,axis=1)) for T in (A,B))
 inside=[]
 for k in i:
  for l in j:
   u=abs(sarea(clip(list(A[k,:,:2]),list(B[l,:,:2]))))
   if u>1e-7: inside.append([u,int(k),int(l)])
 return dict(axial_W_face_plane_mm=W,triangle_patch_area_sum_mm2=sum(a[0]for a in inside),
             largest_patch_and_ids=max(inside)if inside else None)
