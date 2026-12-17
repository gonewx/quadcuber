"""Exact coplanar overlap of original native triangle faces, with no private paths."""
import numpy as np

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
