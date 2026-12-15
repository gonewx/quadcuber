"""Geometric reaction faces on RK, separate from pin-end overshoot."""
from pathlib import Path
import argparse
import s1_g24_rk_model as RK
import s1_g24_r2_frontsplit as F
import s1_g24_r2 as G
from s1_g24_r2_contact import face
from bare_s1_full import save_atomic
H=G.H

def run(o,base):
    F.setup(base);RK.model.cache_clear()
    out=dict(no_release=True,scope=__doc__,reference=G.REF,arms={})
    for arm in 'RLFB':
        a={i:z for i,n,z in sum(RK.model(arm,0.,0.,'inner-splice',False),[])}
        b={i:z for i,n,z in sum(RK.model(arm,16.,0.,'inner-splice',True),[])}
        d=[]
        for side in 'NP':
            l=a[arm+'-G24-RS1-monolithic-32278-rear']
            m=a[arm+'-G24-rear-U12-two-hole-stop-'+side]
            n=a[arm+'-G24-outer-vertical-sliding-bearing-'+side]
            z=b[arm+'-G24-FR1-inner-keyed-U36-stop-'+side]
            k=b[arm+'-lower-moving-round-crossbar']
            v=b[arm+'-dock-lower-fixed-bridge-48']
            d.append(dict(side=side,rear_aim_to_travel_guide=face(m,n,12.),
                          rear_support_into_monolithic_tie=face(l,m,4.),
                          front_aim_to_low_crossbar=face(z,k,36.),
                          front_support_into_old_fixed_40490=face(z,v,44.),
                  grade='positive projected net polygons only, no proof load, strength, motion release, or actual deformation'))
        out['arms'][arm]=d;save_atomic(o,out)
        print(arm,[[v[k]['mesh_intersection_areas_sum_mm2'] for k in (
            'rear_aim_to_travel_guide','rear_support_into_monolithic_tie','front_aim_to_low_crossbar','front_support_into_old_fixed_40490')] for v in d],flush=True)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-rk-stop-reaction-faces.json')
    a=p.parse_args();run(a.output,a.base)

