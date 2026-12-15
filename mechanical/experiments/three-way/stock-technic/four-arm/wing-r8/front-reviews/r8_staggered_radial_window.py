"""Continuous conservative radial windows for R8 new staggered movers."""
from pathlib import Path
from functools import lru_cache
import argparse,importlib.util,json
import numpy as np
import r8_front_41677 as V
import r8_staggered_true_key_bridge as S

D=Path(__file__).resolve().parent

def source(p):
    q=importlib.util.spec_from_file_location('original_native_twin_radial',p/'axial'/'coordinator-twin-port-cylinder.py')
    x=importlib.util.module_from_spec(q);q.loader.exec_module(x);return x

def model(o):
    H=V.Fit(o.baseline,o.stock_sources)
    radial=source(o.stock_sources)
    p,feet,_=S.model(H,0.,0.)
    t,_,_=S.model(H,16.,0.)
    a=V.by_id(p);b=V.by_id(t)
    # Forward map bench to world is proper 180 about Y, then 90 about U.
    Q=V.S.rot(90.,0.,0.)@V.S.Y180
    def bw(t):return (t-[104.,0.,0.])@Q
    stationary=[]
    for q in feet:
        i,n,j=H.points(q);stationary.append((i,n,bw(j),0.,'fixed R foot'))
    for i,n,j in H.workshop(48.8):stationary.append((i,n,bw(j),0.,'original low tray/base'))
    for i,n,j in H.neighbours('plate'):stationary.append((i,n,bw(j),0.,'fixed other R8 bare module'))
    for q in t:
        i,n,j=H.points(q)
        if q.get('group') in ('nose-slide-roll','roll-input-manual','twin-moving-port'):continue
        if i in a:
            amt=q['xyz_mm'][0]-a[i]['xyz_mm'][0]
            assert np.allclose(q['rot'],a[i]['rot']) and np.allclose(q['xyz_mm'][1:],a[i]['xyz_mm'][1:])
            assert round(abs(amt),6) in (0.,16.)
            stationary.append((i,n,H.points(a[i])[2],amt,'same-arm base/local slide'))
        else:stationary.append((i,n,j,16.,'named 16 locked only'))
    rows=[]
    for x in S.native(0.,0.):
        i,n,A=H.points(x)
        lo=float(A[...,0].min());hi=float(A[...,0].max());r=float(np.linalg.norm(A[...,1:],axis=2).max())
        for k,b,t,amt,kind in stationary:
            if kind=='named 16 locked only':
                ll,hh=lo+16.,hi+16.
            elif amt==16.:
                ll,hh=lo,hi
            else:
                ll,hh=lo,hi+16.
            d=radial.radial_min(t,ll,hh)
            if d is not None:
                rows.append(dict(mover=i,original_OEM_shape=n,stationary=k,stationary_part=b,type=kind,
                    window_U_mm=[ll,hh],real_vertex_radius_mm=r,nearest_stationary_triangle_radius_mm=d,
                    continuous_radial_lower_bound_mm=d-r))
    rows.sort(key=lambda k:k['continuous_radial_lower_bound_mm'])
    out=dict(status='HOLD_SIGNED_CUBE_HARD_TIP_COLLISION_STILL_APPLIES',paper_precision='True native triangulation, affine axial translation and maximum rotational radius. All angles analytically considered per axial window, classification separation only.',stationary_conditions='Other three original bare R8 arms at declared fixed pose, original tray lower, R8 static foot. Same-axis co-rotating assemblies are excluded and must be checked separately.',
       cannot_clear_checker_signed_cube_failure=True,least_separation_rows=rows[:20],
       unresolved_nonpositive_cylinder_pairs=[i for i in rows if i['continuous_radial_lower_bound_mm']<=1.e-8],total_bounded_stock_pairs_in_axial_overlap=len(rows))
    V.guardar(o.out,out)
    print(len(rows),len(out['unresolved_nonpositive_cylinder_pairs']), rows[:3],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'R8-staggered-continuous-radial-windows.json')
    model(p.parse_args())
