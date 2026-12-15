"""Independent continuous translation check on five unresolved L-station pairs.

An LDraw head triangle intersects a vertically swept locator triangle iff
there are barycentric points a and b and 0 <= travel <= 40.8 mm with
a=b+travel*y. Linear feasibility is solved per broadphase pair; an inner
barycentric margin with nonparallel planes witnesses a strict crossing.
Precision/contact/solid or physical qualification are separate concerns.
"""
from pathlib import Path
import json,sys
import numpy as np
from scipy.optimize import linprog
import two_fixture as G
import two_short_locator as S
TOL=1.e-7
Y=np.array([0.,1.,0.])

def audit(a,b,L):
    a0=a[0]; av,aw=a[1:]-a[0]
    b0=b[0]; bv,bw=b[1:]-b[0]
    n1=np.cross(av,aw);n2=np.cross(bv,bw)
    nprod=np.linalg.norm(n1)*np.linalg.norm(n2)
    transversality=np.linalg.norm(np.cross(n1,n2))/max(nprod,1e-14)
    eq=np.column_stack((av,aw,-bv,-bw,-L*Y,np.zeros(3)))
    coeff=np.array([[-1,0,0,0,0,1],[0,-1,0,0,0,1],[1,1,0,0,0,1],
                    [0,0,-1,0,0,1],[0,0,0,-1,0,1],[0,0,1,1,0,1],
                    [0,0,0,0,-1,1],[0,0,0,0,1,1]],float)
    v=linprog([0,0,0,0,0,-1],A_eq=eq,b_eq=b0-a0,A_ub=coeff,b_ub=[0,0,1,0,0,1,0,1],
        bounds=[(0,1)]*6,method='highs',
        options={'primal_feasibility_tolerance':1.e-9,'dual_feasibility_tolerance':1.e-9})
    if not v.success:return None
    u,w,s,t,p,m=v.x
    return dict(fraction=float(p),drop_mm=float(p*L),point_native_mm=(a0+u*av+w*aw).tolist(),barycentric_margin=float(m),
        transversality=float(transversality),strict_transverse=bool(m>TOL and transversality>TOL))

def scan(A,B,L):
    alo,ahi=A.min(1),A.max(1);blo,bhi=B.min(1),B.max(1)+L*Y
    candidates=np.transpose(np.nonzero(np.all((alo[:,None,:]<=bhi[None,:,:]+TOL)&(ahi[:,None,:]>=blo[None,:,:]-TOL),axis=2)))
    witness_edge=None
    did=0
    for i,j in candidates:
        did+=1
        r=audit(A[i],B[j],L)
        if r:
            r['triangles']=[int(i),int(j)]
            if r['strict_transverse']:
                return dict(aabb_pair_count=len(candidates),tested_pairs=did,strict=r,boundary=witness_edge)
            if witness_edge is None:witness_edge=r
    return dict(aabb_pair_count=len(candidates),tested_pairs=did,strict=None,boundary=witness_edge)

def run():
    start={i:T for i,n,T,r in S.short_fixture(0.)}
    end={i:T for i,n,T,r in S.short_fixture(G.T)}
    stem='z_locator_positiveZ_L'
    ref=start[stem]
    if not np.allclose(end[stem],ref+G.T*Y,rtol=0.,atol=1e-8):raise RuntimeError("actual mechanism is not pure tray translation")
    targets=('pressure-dogbone','positive-root-5713','inner-seat','4L-cheek-N','cheek-retain40-N')
    results=[]
    for p in G.head_cached('B5-retracted','L',1.,60.):
        if 'lower' not in p.id or not p.id.endswith(targets):continue
        r=scan(p.tri,ref,G.T)
        row=dict(arm_part=p.id,part_id=p.part,material=p.kind,fixture=stem,**r)
        print(p.id,r['aabb_pair_count'],r['tested_pairs'],bool(r['strict']),bool(r['boundary']),flush=True)
        results.append(row)
        Path('two_B5_park60_L_continuous_raise.json').write_text(json.dumps({'scope':__doc__,'results':results},indent=2)+'\n')
if __name__=='__main__':run()
