"""S1-G24 frozen R2: same-axis tip contact at the two hard stops.

Exact end-plane geometric touch is not a positive clearance, not an
interference volume, and not a verified screw/pin load or stock tolerance.
"""
import argparse,json
import numpy as np
import s1_g24_r2 as G
from s1_g24_r2_contact import face
from s1_g24_r2_solid_axes import NativeSolid,solid_witness
from r3_pin_local import strict
from bare_s1_full import save_atomic
H=G.H

def axis_bound(T,k):
    return [float(T[...,k].min()),float(T[...,k].max())]

def trial(arm,edge,side):
    s=0. if edge=='rear' else 16.
    a,b=G.local_body(arm,s,0.,'inner-splice',False)
    D={i:(n,t) for i,n,t in a+b}
    if edge=='rear':
        i=arm+'-G24-rear-center-native-6558-through-'+side
        j=arm+'-G24-3749-inner-key-'+side
        u=4.;sg=-1.
    else:
        i=arm+'-G24-front-low-2780-'+side+'-16'
        j=arm+'-moving-dock-seat-guiding-axle-'+side
        u=36.;sg=1.
    A,B=D[i][1],D[j][1]
    l,r=axis_bound(A,0),axis_bound(B,0)
    assert abs(max(l[0],r[0])-min(l[1],r[1]))<1e-8
    z=face(A,B,u)
    cases=[]
    So=NativeSolid(i,D[i][0],A)
    for x in [-.5,-.2,0.,.1,.2,.4,.8]:
         t=B+[sg*x,0.,0.]
         h=strict(A,t)
         ov=max(0.,min(l[1],r[1]+sg*x)-max(l[0],r[0]+sg*x))
         q,_=solid_witness(So,NativeSolid(j,D[j][0],t),dense=True) if ov>.09 else (None,0)
         cases.append(dict(forced_motion_toward_past_nominal_stop_mm=x,positive_axial_projection_overlap_mm=ov,
                      strict_triangle=h,common_material_point_ball=q))
    return dict(side=side,location=edge,ids=[i,j],parts=[D[i][0],D[j][0]],native_U_AABB_mm=[l,r],
                original_stop_plane_U=u,nonzero_nominal_coplanar_patch=z,drift_artificial_not_stock_tolerance=cases)

def audit(out,base):
    G.ready(base)
    d=dict(no_release=True,reference=G.REF,scope=__doc__,arms={})
    for arm in 'RLFB':
        a=[trial(arm,e,q) for e in ('rear','front') for q in 'NP'];d['arms'][arm]=a;save_atomic(out,d)
        print(arm,[(x['location'],x['side'],round(x['nonzero_nominal_coplanar_patch']['mesh_intersection_areas_sum_mm2'],4),
                    [q['forced_motion_toward_past_nominal_stop_mm'] for q in x['drift_artificial_not_stock_tolerance'] if q['strict_triangle'] or q['common_material_point_ball']]) for x in a],flush=True)
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=G.Path,default=G.BASE)
    p.add_argument('-o','--output',type=G.Path,default=H/'s1-g24-r2-concurrent-tip-ends.json')
    a=p.parse_args();audit(a.output,a.base)

