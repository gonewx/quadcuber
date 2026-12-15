#!/usr/bin/env python3
"""Deliberately bad native pin stacking and misleading near-only preload reading."""
import json,math
import numpy as np
from native_check import crossing
from build_geekservo_slot_study import lay,b,d,H,round_Z

def pins():
    S,_,_=lay()
    left_right={}
    zy=[0,2**-.5,2**-.5,0]
    for sign in (-1,1):
        x=sign*32
        seed=S[f'GEK-slot-cross-pin-{sign}']
        def v(t,p,z):
            k=dict(seed,partId=str(p),meshId=str(p)+'.dat',position=[x,60,z],quaternion=round_Z)
            return b.mv(k,S)
        p=v(seed,2780,-112)
        q=v(seed,2780,-104)
        w=crossing(p,q)
        assert w is not None
        bad={'id':'rejected-keel','position':[x,44,-100],'quaternion':zy,'meshId':'32524.dat','partId':'32524','parent':'coupler'}
        y=b.mv(bad,S)
        r=b.mv(S[f'GEK-slot-cross-{sign}'],S)
        u=crossing(y,r)
        assert u is not None
        left_right[sign]={'opposed_2L_double_feed_native_witness_mm':w,'redundant_front_upright_vs_crossblock_native_witness_mm':u}
    return left_right

def racks():
    T,_,_=lay()
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    out={}
    for side in (-1,1):
        uses=R@np.array(d.mat(d.rot('z',0 if side>0 else 180))).T
        for dy in (.0,.2,.4,.6,.8,1.0):
            for ph in (-.75,0,.75):
                c=0;first=None
                rot=np.array(d.mat(d.rot('z',-math.degrees(math.asin(dy/48.)))))
                for q in np.linspace(0,12,49):
                    r=uses+[side*(-5+q),48-side*8.8,-52]
                    pivot=np.array([side*(19+q),48-side*8.8,-52])
                    rr=(r-pivot)@rot.T+pivot
                    g=G@np.array(d.mat(d.rot('z',13+ph+q*30/3.2))).T+[0,48,-52]
                    if (w:=crossing(rr,g)) is not None:
                        if first is None:first={'q_mm':float(q),'witness_mm':w}
                        c+=1
                out[f'{side}/{dy:.1f}mm/{ph:+.2f}deg']={'driven_end_reported_inward_mm':0,
                        'free_end_actual_inward_mm':dy,'actual_native_strict_intersections_per_49':c,'first':first}
    return out

def main():
    P=pins();R=racks()
    assert any(a['actual_native_strict_intersections_per_49'] for a in R.values() if a['free_end_actual_inward_mm']>.2)
    out={'physicalAcceptance':False,'first_iteration_corrected_old_home_hard_conflicts':P,
         'near_end_false_confirmation':R,
         'scope':'Rigid original stock meshes. Driven-end spherical pivot left unchanged while actual rack bends as a rigid tilt about Z; free end delta from 0 to 1mm measured 48mm away. Do not reproduce collisions under power. These are negative cases, not contact or deflection load predictions.'}
    (H/'geekservo-native-rejections-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    qs=[(k,v['first'],v['actual_native_strict_intersections_per_49']) for k,v in R.items() if v['first'] is not None]
    print('original physical-shape pin stacking repro',P,'first native near-only false confirmations',qs[:6],flush=True)
if __name__=='__main__':main()
