#!/usr/bin/env python3
"""Non-powered instrument access planning for both ends of both actual racks."""
import json
from pathlib import Path
import numpy as np
from native_check import bounds
from build_geekservo_slot_study import lay,H,b

def ray_first(A,o,aim):
    d=aim-o;L=np.linalg.norm(d)
    d=d/L
    e,f=A[:,1]-A[:,0],A[:,2]-A[:,0]
    u=np.cross(d,f);det=np.einsum('ij,ij->i',e,u)
    P=o-A[:,0];w=np.cross(P,e)
    zz=abs(det)>1.e-9
    den=np.divide(1.,det,where=zz,out=np.zeros_like(det))
    s=np.einsum('ij,ij->i',P,u)*den
    t=w@d*den
    a=np.einsum('ij,ij->i',f,w)*den
    good=zz&(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1+1.e-7)&(a>=-1.e-7)&(a<=L+1.e-7)
    return float(a[good].min()) if good.any() else None
# The lower/right pin-driven outer endpoint has positive X at closure. Upper is its mirror.
TARGETS={'lower-free':('jaw-rack-right',-29,39.2,1),
         'lower-driven':('jaw-rack-right',19,39.2,1),
         'upper-free':('jaw-rack-left',29,56.8,-1),
         'upper-driven':('jaw-rack-left',-19,56.8,-1)}

def main():
    S,_,_=lay()
    scope=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')]
    W={k:b.mv(S[k],S) for k in scope}
    R={k:bounds(v) for k,v in W.items()}
    observations={}
    for tag,(rack,x0,y0,motion) in TARGETS.items():
        for q in (0.,3.,6.,9.,12.):
            xi=x0+q*motion
            for z0,nm in ((-20,'front'),(-82,'rear')):
                hits={}
                end=np.array([xi,y0,-52.])
                beg=np.array([xi,y0,z0])
                for k,v in W.items():
                    si=(-1 if S[k]['parent']=='jaw-left' else 1 if S[k]['parent']=='jaw-right' else 0)
                    dx=np.array([q*si,0,0])
                    if k=='jaw-12t':
                        T=b.mv(S[k],S,{'jaw_gear':q*30/3.2})
                        a,h=bounds(T)
                    else:
                        T=None
                        a,h=R[k];a=a+dx;h=h+dx
                    if np.maximum(np.minimum(beg,end)-h,a-np.maximum(beg,end)).max()>1.e-7:
                        continue
                    u=ray_first(T if T is not None else v+dx,beg,end)
                    if u is not None:hits[k]=round(u,6)
                order=sorted(hits,key=lambda k:hits[k])
                observations[f'{tag}/{q:.0f}/{nm}']={
                    'from':beg.tolist(),'toward':end.tolist(),'first_native_surface':order[0] if order else None,
                    'rack_face_access':bool(order and order[0]==rack),'next_surfaces':[(k,hits[k]) for k in order[:4]]}
    conditional={}
    for tag in TARGETS:
        conditional[tag]={nm:sum(v['rack_face_access'] for k,v in observations.items() if k.startswith(tag+'/') and k.endswith('/'+nm))
                          for nm in ('front','rear')}
    out={'fixture_test_not_sensor_design':True,'physicalAcceptance':False,
         'coordinate_convention':'Home local coupler. Move and fixture locked at named nominal jaw travel (mm). A forward test ray is not a camera occlusion guarantee under tilt/load/tolerances.',
         'recordable_four_independent_channels':list(TARGETS),'body_q_samples':[0.,3.,6.,9.,12.],
         'two_views_each_root':conditional,'exact_ray_trace':observations,
         'conditional_use':'For each shot only first true native surface must be the intended rack end. Bearings, guides and rods are never relabeled as rack; move an external probe by hand if the safe fixture allows or lock out. One camera/readout for all racks has shared failure and is not four fully independent safety channels.'}
    (H/'wide-rack-preload-probe-access-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print(conditional,flush=True)
if __name__=='__main__':main()
