"""Material from real transverse cuts through the original key and ring."""
import argparse,numpy as np
from pathlib import Path
import r8_front_41677 as V
import r8_front_inward_41677 as I
import r8_rear_24316 as S
D=Path(__file__).resolve().parent
q90=lambda theta:np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])
def segments(mesh,u):
    out=[]
    for t in mesh:
        v=t[:,0]-u
        if v.min()>=0. or v.max()<=0.:continue
        pts=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if v[i]*v[j]<0.:
                a,b=t[i,1:],t[j,1:]
                pts.append(a+(b-a)*v[i]/(v[i]-v[j]))
        if len(pts)==2:out.append(pts)
    return np.array(out)
def in_material(seg,p):
    Q=q90(.123467); z=(seg-p)@Q.T
    a,b=z[:,0],z[:,1]; v=a[:,1]*b[:,1]<0.
    b,a=b[v],a[v]
    h=(a+(b-a)*(-a[:,1]/(b[:,1]-a[:,1]))[:,None])[:,0]
    d=seg[:,1]-seg[:,0]; v=p-seg[:,0]
    dd=(d*d).sum(1)
    proj=np.clip(np.divide((d*v).sum(1),dd,where=dd>0,out=np.zeros(len(dd))),0.,1.)
    dst=float(np.linalg.norm(v-proj[:,None]*d,axis=1).min())
    return bool(len(np.unique(np.round(h[h>0],7)))%2),dst
def run(p):
    A=V.Fit(p.baseline,p.stock_sources)
    v,k=A.basepose(16.,0.); d=V.by_id(v)
    old=A.points(d['twin-rail-P'])[2]
    new=A.points(S.replacement(d['twin-rail-P'],0.))[2]
    rows=[]
    for angle in (0.,30.,90.):
      z=V.by_id(I.inward(16.,0.,54.,'plate',angle)); plate=A.points(z['41677-front-P'])[2]
      c=I.inward(16.,0.,54.,'plate',angle)
      paired=A.H.first([A.points(c[0])],[A.points(c[1])])
      sleeve=A.points(d['twin-collar-P-30'])[2]
      for u in (60.35,62.125,63.65):
        for n,m in [('4519',old),('24316',new)]:
          for g,h in [('41677',plate),('32123a',sleeve)]:
            x,y=segments(m,u),segments(h,u)
            nu=0; best=0; pt=None
            for j in np.linspace(6.,10.,41):
              for l in np.linspace(-2.,2.,41):
                w=np.array([j+.0017,l+.0029])
                a,d0=in_material(x,w);b,d1=in_material(y,w)
                if a and b and min(d0,d1)>.020:
                    nu+=1
                    if min(d0,d1)>best:best=min(d0,d1);pt=w.tolist()
            rows.append(dict(angle=angle,plane_U=u,axle=n,receiver=g,double_material_points_beyond_margin_0p02=nu,
                deepest_material_overlap_from_both_transverse_boundaries_mm=best,
                example_VW_point_mm=pt,both_front_41677_strict_pair=paired))
    print([(x['angle'],x['plane_U'],x['axle'],x['receiver'],x['double_material_points_beyond_margin_0p02']) for x in rows],flush=True)
    V.guardar(p.out,dict(scope='Native transverse skin intersection and parity with minimum 0.020mm from either stock material boundary; excludes shoulder contact plane U64. Do not interpret modeled fit as actual tolerance.',checks=rows))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'R8-three-angle-stock-cross-sections.json')
    run(p.parse_args())
