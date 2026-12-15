"""Continuous projected separation for the outgoing shaft/adaptor versus the two actual 18654 sleeves.
Analytic trig extrema over intervals, no claim about other pairs, clearance loading or measured tolerances.
"""
import importlib.util,json,math
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('h',P/'turntable-rocker-servo-head-relay.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
r=h.r;X,Y,Z=r.X,r.Y,r.Z

def find_sleeves():
    old,new,wh,z=h.geometry(0,48,1,24,'tube')
    hostF={a['id']:a for a in old}
    center=hostF['mounted-full-crank-axle']['xyz_mm']
    sizes=[];offs=[]
    for hand in ('L','R'):
        f=hostF['crosshead-cap-thickness-'+hand]
        N=r.mesh(f).reshape(-1,3)-f['xyz_mm']
        R=float(np.max(np.hypot(N[:,0],N[:,2])))
        sizes.append(R);offs.append(float(f['xyz_mm'][0]-center[0]))
        assert abs(f['xyz_mm'][2]-center[2])<1e-12
    N=r.native('15462.dat')
    T1=np.stack((16.-N[:,:,0],N[:,:,1]),axis=2)
    N=r.native('6536.dat')
    T2=np.stack((24.+N[:,:,0],N[:,:,1]),axis=2)
    return sizes,offs,T1,T2

def trig(lo,hi,f,targets):
    t=[lo,hi]+[x for x in targets if lo<=x<=hi]
    y=[f(x) for x in t]
    return np.array([min(y),max(y)])

def bound(phi_rad,delta,segments=386):
    radii,offset,shaft,collar=find_sleeves()
    X0=math.radians(r.angle(12))-phi_rad
    X1=math.radians(r.angle(0))+phi_rad
    cuts=np.linspace(X0,X1,segments+1)
    res=[]
    for name,P in (('shaft',shaft),('right-angle connector',collar)):
        a=P.min(1);b=P.max(1)
        best=1e12;wit=None;critical=0
        for low,high in zip(cuts,cuts[1:]):
            aa=np.radians([math.degrees(low),math.degrees(high)])
            C=trig(low,high,math.cos,(0.,math.pi))
            S=trig(low,high,math.sin,(math.pi/2.,-math.pi/2.))
            for o,R in zip(offset,radii):
                x=o*C;t=-o*S
                lower=np.array([x.min(),t.min()])
                upper=np.array([x.max(),t.max()])
                g=np.maximum.reduce([a-upper,lower-b,np.zeros(a.shape)])
                d=np.hypot(g[:,0],g[:,1])-R-delta
                m=float(d.min());critical+=int(np.sum(d<=0))
                if m<best:
                    best=m;i=int(d.argmin())
                    wit=dict(part_triangle=i,interval_deg=np.degrees(aa).round(5).tolist(),spacer_offset_x_mm=o,
                             part_projection_bounds=[a[i].round(5).tolist(),b[i].round(5).tolist()])
        res.append({'part':name,'continuous_nominal_projection_lower_mm':round(best,6),'non_separated_triangle_intervals_not_collisions':critical,'limiting_projection':wit})
    return dict(signed_mount_shift_disk_mm=delta,phase_pad_deg=math.degrees(phi_rad),angle_cell_count=segments,results=res)
if __name__=='__main__':
    rows=[]
    for s,d in [(0.,0.),(1.,0.5),(2.,1.),(3.,1.5)]:
        a=bound(math.radians(s),d);rows.append(a);print(s,d,a['results'],flush=True)
    (P/'turntable-rocker-head-relay-continuous.json').write_text(json.dumps({'scope':'Separate original transverse shaft and original 6536 from two fixed compact 18654 spacers only, projected native triangle boxes. Analytic trig boxes cover each full interval; positive exact conservative bound. Negative does not prove collision. Assumed errors not official manufacturing tolerances. No other geometry or forces inferred.','runs':rows},indent=2)+'\n')
