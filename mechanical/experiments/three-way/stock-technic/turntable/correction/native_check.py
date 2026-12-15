"""Independent strict triangle witness, excluding edge-only and coplanar mating contact."""
import numpy as np

def bounds(v):
    p=v.reshape(-1,3)
    return p.min(0),p.max(0)

def gap(A,B):
    l,h=bounds(A); m,n=bounds(B)
    return float(np.maximum(l-n,m-h).max())

def _intersect(A,B):
    # Keep only edges and triangles that can share a 3-D point. A candidate batch never changes precision.
    m,n=bounds(B)
    A=A[((A.max(1)>=m-1e-8)&(A.min(1)<=n+1e-8)).all(1)]
    if not len(A):return None
    m,n=bounds(A)
    B=B[((B.max(1)>=m-1e-8)&(B.min(1)<=n+1e-8)).all(1)]
    if not len(B):return None
    lo,hi=B.min(1),B.max(1)
    P=np.concatenate([A[:,0],A[:,1],A[:,2]])
    Q=np.concatenate([A[:,1],A[:,2],A[:,0]])
    for i in range(0,len(P),64):
        p,q=P[i:i+64],Q[i:i+64]
        ia,ib=np.where(((lo[None]<=np.maximum(p,q)[:,None]+1e-7)&(hi[None]>=np.minimum(p,q)[:,None]-1e-7)).all(2))
        if not len(ia):continue
        m=B[ib]
        p=p[ia];q=q[ia]
        e,f=m[:,1]-m[:,0],m[:,2]-m[:,0]
        dr=q-p;u=np.cross(dr,f);det=(e*u).sum(1);good=abs(det)>1e-9
        inv=np.divide(1.,det,out=np.zeros_like(det),where=good)
        pq=p-m[:,0];v=(pq*u).sum(1)*inv
        z=np.cross(pq,e);w=(dr*z).sum(1)*inv;k=(f*z).sum(1)*inv
        ok=good&(v>2e-4)&(w>2e-4)&(v+w<1-2e-4)&(k>2e-4)&(k<1-2e-4)
        if any(ok):
            j=np.flatnonzero(ok)[0]
            return (p[j]+dr[j]*k[j]).round(4).tolist()
    return None

def crossing(A,B):
    return None if gap(A,B)>1e-8 else _intersect(A,B) or _intersect(B,A)
