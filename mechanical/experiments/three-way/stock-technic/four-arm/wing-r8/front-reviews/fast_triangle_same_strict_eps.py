"""Batched AABB and exact same strict segment/triangle epsilon as source."""
import numpy as np
E=1.e-7
def directional(a,b):
    sa=a.min(1);ta=a.max(1)
    sb=b.min(1);tb=b.max(1)
    bb=b[:,0];e1=b[:,1]-bb;e2=b[:,2]-bb
    for i in range(0,len(a),96):
        j,k=np.nonzero(np.all(sb[None,:,:]<=ta[i:i+96,None,:]+E,axis=2)&
                       np.all(sa[i:i+96,None,:]<=tb[None,:,:]+E,axis=2))
        if not len(j):continue
        j+=i
        s=a[j]; o=b[k,0]; pe=e1[k];qe=e2[k]
        for v in range(3):
            p=s[:,v]; d=s[:,(v+1)%3]-p
            q=p-o
            x=np.cross(d,qe)
            det=np.einsum('ij,ij->i',pe,x); good=np.abs(det)>E
            z=np.where(good,det,1.)
            u=np.einsum('ij,ij->i',q,x)/z
            by=np.cross(q,pe)
            w=np.einsum('ij,ij->i',by,d)/z
            t=np.einsum('ij,ij->i',qe,by)/z
            ok=good&(u>E)&(w>E)&(u+w<1.-E)&(t>E)&(t<1.-E)
            take=np.flatnonzero(ok)
            if len(take):
                n=int(take[0]);return p[n]+t[n]*d[n],int(j[n]),int(k[n])
    return None
def mesh_cross(a,b):
    if np.any(a.min((0,1))>b.max((0,1))+E) or np.any(b.min((0,1))>a.max((0,1))+E):
        return None
    k=directional(a,b)
    if k is not None:return k
    h=directional(b,a)
    return (h[0],h[2],h[1]) if h is not None else None
