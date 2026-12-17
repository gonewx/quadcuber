"""Conservative sphere broad phase; native strict-edge predicate from repository, not a solver."""
import numpy as np
from scipy.spatial import cKDTree

def _bounds(T):return T.reshape(-1,3).min(0),T.reshape(-1,3).max(0)
def _cropped(T,l,h):return T[((T.max(1)>=l-1e-8)&(T.min(1)<=h+1e-8)).all(1)]
def _edge(A,B):
    ca,cb=A.mean(1),B.mean(1)
    ra=np.max(np.linalg.norm(A-ca[:,None,:],axis=2),axis=1)
    rb=np.max(np.linalg.norm(B-cb[:,None,:],axis=2),axis=1)
    alo,ahi=A.min(1),A.max(1);blo,bhi=B.min(1),B.max(1)
    for lower,upper in zip([0.,1.,2.,4.,8.,16.,32.,64.,128.],[1.,2.,4.,8.,16.,32.,64.,128.,1e20]):
        group=np.flatnonzero((rb>=lower)&(rb<upper))
        if not len(group):continue
        tree=cKDTree(cb[group])
        graph=tree.query_ball_point(ca,ra+rb[group].max()+1e-7)
        counts=np.asarray([len(x) for x in graph])
        if counts.sum()==0:continue
        ia=np.repeat(np.arange(len(A)),counts)
        ib=group[np.fromiter((j for lst in graph for j in lst),dtype=int,count=counts.sum())]
        good=((alo[ia]<=bhi[ib]+1e-7)&(blo[ib]<=ahi[ia]+1e-7)).all(1)
        ia,ib=ia[good],ib[good]
        for k in range(3):
            p=A[ia,k];q=A[ia,(k+1)%3];m=B[ib]
            e,f=m[:,1]-m[:,0],m[:,2]-m[:,0];dr=q-p;u=np.cross(dr,f)
            det=(e*u).sum(1); good=abs(det)>1e-9
            inv=np.divide(1.,det,out=np.zeros_like(det),where=good)
            pq=p-m[:,0];v=(pq*u).sum(1)*inv;z=np.cross(pq,e)
            w=(dr*z).sum(1)*inv;k=(f*z).sum(1)*inv
            ok=good&(v>2e-4)&(w>2e-4)&(v+w<1-2e-4)&(k>2e-4)&(k<1-2e-4)
            if ok.any():
                j=np.flatnonzero(ok)[0]
                return (p[j]+dr[j]*k[j]).round(4).tolist()
    return None

def fast_test(A,B):
    l,h=_bounds(A);m,n=_bounds(B)
    if np.maximum(l-n,m-h).max()>=-1.e-7:return None
    L=np.maximum(l,m); H=np.minimum(h,n);A=_cropped(A,L,H);B=_cropped(B,L,H)
    if not len(A) or not len(B):return None
    return _edge(A,B) or _edge(B,A)
