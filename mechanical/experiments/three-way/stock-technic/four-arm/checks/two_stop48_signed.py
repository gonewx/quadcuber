"""True-mesh signed contact-onset intervals of the two OEM 48.8-mm stops.

At each perturbation a translated sliding foot must share the toe's XZ
projection before contact. Triangle clipping to the foot's projection box
gives a conservative lower bound. Actual rays through both triangles give
a real contact-pose upper bound. Measured repeatability is intentionally
not inferred from these signed, artificial input cases.
"""
from pathlib import Path
from math import radians, sin, cos
from itertools import product
import argparse,json
import numpy as np
import two_oem_stop48 as E
from two_flip import clip

C=E.C
D0=np.array([0.,67.6,0.])
Y=np.array([0.,1.,0.])

def rot(angle,axis):
    t=radians(angle);s,c=sin(t),cos(t)
    if axis=='x':return np.array([[1,0,0],[0,c,-s],[0,s,c]],float)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]],float)

def alter(T,angles=(0.,0.),offset=(0.,0.,0.),pivot=D0):
    M=rot(angles[0],'x')@rot(angles[1],'z')
    return (T-pivot)@M.T+pivot+offset

def bounds(foot,toe,x,z):
    f0,f1=foot.min((0,1)),foot.max((0,1))
    candidates=[(i,p) for i,p in enumerate(toe) if np.all(p[:,[0,2]].max(0)>=f0[[0,2]]) and np.all(p[:,[0,2]].min(0)<=f1[[0,2]])]
    low=None
    for i,p in candidates:
        for a in (0,2):
            p=clip(clip(p,a,-f0[a],-1),a,f1[a],1)
            if len(p)==0:break
        if len(p):
            q=min(p,key=lambda k:k[1])
            b=f1[1]
            l=float(q[1]-b)
            if low is None or low['stroke_mm']>l:
               low=dict(stroke_mm=l,fixed_triangle=i,point_fixed_native_mm=q.tolist())
    ray=None
    for dx,dz in product((0.,-.4,.4,-1.,1.,-1.8,1.8),repeat=2):
        p,q=x+dx,z+dz
        f=E.y_hits(foot,p,q);t=E.y_hits(toe,p,q)
        if not len(f) or not len(t):continue
        up,down=float(max(f)),float(min(t));s=down-up
        if ray is None or ray['stroke_mm']>s:
            ray=dict(stroke_mm=s,actual_both_surfaces_native_mm=[[p,up,q],[p,down,q]])
    if low is None or ray is None:
        return dict(status='projection or contact ray missing',lower=low,upper=ray)
    return dict(status='certified contact-onset bracket under the assumed rigid signed inputs',
                lower=low,upper=ray,band_mm=max(0.,ray['stroke_mm']-low['stroke_mm']))

def score(case):
    C0={p.note:p for p in C.core_parts(0.)}
    out={}
    for name,toe,_,check in E.changes():
        s=1 if name=='R' else -1
        x,z=s*80.,-s*8.
        F0=C.world(C0[name+'_front_nativeL'])
        T0=C.world(toe)
        T=alter(T0,(case.get('seat_pitch_deg',0.) if s==1 else -case.get('seat_pitch_deg',0.),0.),
                case.get(name+'_toe_delta_mm',(0.,0.,0.)),[s*72.,108.,z])
        F=alter(F0,(case.get('tray_x_deg',0.),case.get('tray_z_deg',0.)),
                tuple(np.asarray(case.get('tray_xyz_mm',(0.,0.,0.)))+
                      np.asarray([0.,case.get(name+'_foot_local_y_mm',0.),0.])))
        out[name]=bounds(F,T,x,z)
    if any(out[a]['lower'] is None or out[a]['upper'] is None for a in out):
        return dict(inputs=case,stops=out)
    rang=lambda a:(out[a]['lower']['stroke_mm'],out[a]['upper']['stroke_mm'])
    l,r=rang('L'),rang('R')
    delta=[r[0]-l[1],r[1]-l[0]]
    first='R' if delta[1]<-1.e-8 else 'L' if delta[0]>1.e-8 else 'tie/uncertain interval'
    if abs(delta[0])<1.e-8 and abs(delta[1])<1.e-8:first='bilateral model tie'
    return dict(inputs=case,stops=out,R_minus_L_stroke_interval_mm=delta,first_side=first,
                first_stop_stroke_interval_mm=[min(l[0],r[0]),min(l[1],r[1])],
                warning='Do not drive past first contact to force second contact. Elastic twist is not represented.')

def cases():
    yield dict(id='nominal_no_perturbation')
    for g in (.25,.5,1.):
        for s in (-1,1):
            yield dict(id=f'R_toe_down_{s*g:+g}_mm',R_toe_delta_mm=[0.,s*g,0.])
            yield dict(id=f'R_foot_down_{s*g:+g}_mm',R_foot_local_y_mm=s*g)
    for a in (.1,.25,.5):
        for s in (-1,1):
            yield dict(id=f'tray_roll_about_Z_{s*a:+g}_deg',tray_z_deg=s*a)
            yield dict(id=f'tray_roll_about_X_{s*a:+g}_deg',tray_x_deg=s*a)
    for axis,name in ((0,'X'),(2,'Z')):
        for d in (-1.,-.5,.5,1.):
            vec=[0.,0.,0.];vec[axis]=d
            yield dict(id=f'tray_{name}_{d:+g}_mm',tray_xyz_mm=vec)
    for s in (-1,1):
        yield dict(id=f'roll_0p25_toe_pair_{s:+}',tray_z_deg=s*.25,R_toe_delta_mm=[0.,-s*.25,0.],
             L_toe_delta_mm=[0.,s*.25,0.])
        yield dict(id=f'toe_axle_roll_{s:+}_combined',seat_pitch_deg=s*.5,tray_x_deg=s*.5,tray_xyz_mm=[s*.5,0.,-s*.5])

def chosen(d):
    return dict(id=d['inputs']['id'],signed_R_L=d.get('R_minus_L_stroke_interval_mm'),first=d.get('first_side'),
          onset=d.get('first_stop_stroke_interval_mm'))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('-o','--output',type=Path,required=True)
    a=p.parse_args()
    rows=[score(c) for c in cases()]
    out=dict(scope=__doc__,units='mm, degrees; native Y down',scenarios=rows,
        measurement_pending=True,requested_observables='With tray unloaded and power disconnected, use a separate depth gauge at each toe. Always approach from the upper indexed direction with same gentle force; log order of first contact, both Y positions, remaining second-side gap, peak-to-peak over repeats and left/centre/right bench load. Stop at first contact; do not force simultaneous seating.',
        precision_note='Signed deterministic geometry case, not factory tolerance, rigidity/contact-force test, production limit or jam proof.')
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    for d in rows:print(chosen(d),flush=True)

if __name__=='__main__':main()
