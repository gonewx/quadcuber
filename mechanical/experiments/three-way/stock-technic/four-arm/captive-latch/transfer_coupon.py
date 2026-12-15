"""Isolated OEM 6:1 rocker/links. This is not coupled to the R24 or installed latch."""
import json,math
from pathlib import Path
import numpy as np
import captive as K
from sweep_assembly import mesh_cross
H=K.H
A=K.A; X,Y,W=np.eye(3);R=A.R
L=32.;short=8.;long=48.
THETA=math.asin(8./long)
def rot(u):
    co=math.cos(u);si=math.sin(u)
    return np.asarray([[co,0,si],[0,1,0],[-si,0,co]])
def points(t):
    rr=rot(t); S=rr@[0,0,short]; E=rr@[long,0,0.]
    # One input X track at W=8 and one output W track at X=48.
    a=S[0]-math.sqrt(L*L-(S[2]-short)**2)
    b=E[2]+math.sqrt(L*L-(E[0]-long)**2)
    return dict(S=np.array([S[0],-8.,S[2]]),E=np.array([E[0],16.,E[2]]),
                IN=np.array([a,-8.,short]),OUT=np.array([long,16.,b]))
def zrot(d):
    z=d/np.linalg.norm(d);return R(np.cross(Y,z),Y,z)
def rows(t):
    d=points(t);rr=rot(t)
    out=[]
    def add(n,k,p,r=np.eye(3),step=1,c=71):
        assert np.linalg.det(r)>.999
        out.append(dict(part=str(n)+'.dat',id=k,xyz_mm=list(p),rot=r.tolist(),group='isolated-rocker',step=step,color=c))
    # 32526 corner at its native Z32; short arm hole at native X8.
    add(32526,'ground-rocker-short-8mm',(rr@[32.,0.,0.]),rr@R(W,Y,-X),1,4)
    add(40490,'48mm-long-stock-rocker',(rr@[16.,8.,0.]),rr@R(-W,Y,X),1,4)
    for x in (8.,16.):
        add(2780,f'rocker-rigid-double-pin-{x}',rr@[x,4.,0.],R(Y,-X,W),1,0)
    add(32073,'stationary-pivot-Y',(0.,4.,0.),R(Y,-X,W),1,0)
    for k,q,offset in [('in','S',-4.),('out','E',12.)]:
        v=d['IN' if k=='in' else 'OUT']
        b=d[q]
        add(32316,f'32mm-{k}-round-link',(v+b)/2,zrot(v-b),2,71)
        add(4519,f'{k}-rocker-eye-Y',(b[0],offset,b[2]),R(Y,-X,W),2,0)
        add(32062,f'{k}-free-slider-eye-Y',v+[0.,-4. if k=='in' else 4.,0.],R(Y,-X,W),2,0)
    # Indicator sliders are actual parts, but their support rails and R24 supply
    # are deliberately not represented as installed/validated here.
    add(15100,'in-X-slider-pivot',d['IN']+[0.,-8.,0.],np.eye(3),3,72)
    add(15100,'out-W-slider-pivot',d['OUT']+[0.,8.,0.],R(W,Y,-X),3,72)
    return out
def inspect(t):
    ds=rows(t); go={x['id']:A.world(x) for x in ds};ret=[]
    for i,k in enumerate(ds):
        s=k['id']
        for q in ds[i+1:]:
            z=q['id']
            # Only two linkage beams vs opposite members; omit normal pin/key seat overlaps.
            if not any(t in ('32mm-in-round-link','32mm-out-round-link') for t in (s,z)):continue
            if any('eye' in t or 'rigid-double-pin' in t for t in (s,z)):continue
            x=mesh_cross(go[s],go[z])
            if x is not None:ret.append({'p':[s,z],'point_mm':x[0].round(6).tolist()})
    return ret
def run():
    items=[]
    for j in (-1.,-.75,-.5,-.25,0.,.25,.5,.75,1.):
        t=THETA*j; p=points(t)
        items.append(dict(radian=t,degrees=math.degrees(t),input_X_mm=float(p['IN'][0]),output_W_mm=float(p['OUT'][2]),
                          link_noncontact_crossings=inspect(t)))
    diffx=items[-1]['input_X_mm']-items[0]['input_X_mm'];diffw=abs(items[-1]['output_W_mm']-items[0]['output_W_mm'])
    o={'status':'HOLD isolated kinematic rocker, not connected to frame cage or R24',
       'native':'32526 3x5 L short hole r8, 40490 9L selecting actual r48, 32316 stock links r32, two pins rigid tie plates',
       'frame_mount_absent':'Ground pivot and source/target tracks defined only in geometry; no fixed mounting or passive phase-specific hookup.',
       'small_sector_theta_deg':math.degrees(THETA),
       'input_X_stroke_mm':diffx,'output_W_stroke_mm':diffw,'raw_R24_remaining_mm':3.042724138071037-diffx,
       'raw_ideal_input_force_over_B_force':diffw/diffx,
       'input_lateral_error_mm':short*(1-math.cos(THETA)),
       'output_lateral_error_mm':long*(1-math.cos(THETA)),
       'results':items}
    (H/'rocker-isolated-audit.json').write_text(json.dumps(o,indent=2)+'\n')
    from axial_core import mpd
    for j,n in [(-1,'minus'),(0,'mid'),(1,'plus')]:mpd(rows(THETA*j),H/f'rocker-isolated-{n}.mpd')
    print({k:v for k,v in o.items() if k!='results'})
    print('sample hits',[(i['degrees'],i['link_noncontact_crossings']) for i in items])
if __name__=='__main__':run()
