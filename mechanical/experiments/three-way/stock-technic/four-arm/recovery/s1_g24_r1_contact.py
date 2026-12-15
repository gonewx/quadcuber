"""Nominal mating faces and unchanged datum for S1-G24 inner/crown8.

Projected native coplanar triangles establish finite stop face contact,
not proof load, full assemblability, deformation or measured repeatability.
"""
import argparse,json
from pathlib import Path
import numpy as np
import s1_g24_r1 as G
from bare_s1_full import save_atomic

EPS=1e-7
cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
def area(p):
    return abs(sum(cross(a,b) for a,b in zip(p,p[1:]+p[:1])))/2. if len(p)>=3 else 0.
def orient(q):
    return q if sum(cross(a,b) for a,b in zip(q,q[1:]+q[:1]))>=0 else q[::-1]
def clip(p,q):
    pp=orient(p)
    cc=orient(q)
    for a,b in zip(cc,cc[1:]+cc[:1]):
        now=[]; d=b-a
        for x,y in zip(pp,pp[1:]+pp[:1]):
            p=cross(d,x-a);r=cross(d,y-a)
            if p>=-EPS:now.append(x)
            if (p<-EPS and r>-EPS) or (p>EPS and r<-EPS):
                now.append(x+(y-x)*p/(p-r))
        pp=now
        if len(pp)==0:break
    return pp
def face(A,B,u):
    X=A[np.all(abs(A[...,0]-u)<EPS,axis=1)][:,:,1:].tolist()
    Y=B[np.all(abs(B[...,0]-u)<EPS,axis=1)][:,:,1:].tolist()
    X=[list(np.asarray(t)) for t in X];Y=[list(np.asarray(t)) for t in Y]
    areas=[]
    for i,a in enumerate(X):
        for j,b in enumerate(Y):
            h=area(clip(a,b))
            if h>EPS:areas.append((h,i,j))
    return dict(coplanar_U_mm=u,native_surface_triangles=[len(X),len(Y)],
        mesh_intersection_areas_sum_mm2=sum(q[0] for q in areas),
        largest_individual_patch_mm2=max((q[0] for q in areas),default=0.),
        caution='Area identifies rigid contact polygons in the file. It does not establish clearance sign under bending/load.')

def run(out,base):
    G.ready(base)
    e=dict(scope=__doc__,release=False,variant='inner-crown8',reference=G.REF,axes_UVW='U toward cube; V toward page up in fixture drawing as published; W transverse. Native world LDraw +Y down.',arms={})
    for arm in 'RLFB':
       rows=[]
       for i in (-1,1):
          side='N' if i<0 else 'P'
          aa={k:z for k,n,z in sum(G.local_body(arm,0.,0.,'inner-crown8'),[])}
          bb={k:z for k,n,z in sum(G.local_body(arm,16.,0.,'inner-crown8',True),[])}
          fixedU12=aa[arm+'-G24-rear-U12-two-hole-stop-'+side]
          movingU12=aa[arm+'-G24-outer-vertical-sliding-bearing-'+side]
          fixedU36=bb[arm+'-G24-front-U36-low-two-hole-stop-'+side]
          movingU36=bb[arm+'-lower-moving-round-crossbar']
          assert abs(fixedU12[...,0].max()-12)<EPS and abs(movingU12[...,0].min()-12)<EPS
          assert abs(fixedU36[...,0].min()-36)<EPS and abs(movingU36[...,0].max()-36)<EPS
          f0=face(fixedU12,movingU12,12.)
          f1=face(fixedU36,movingU36,36.)
          well=aa[arm+'-G24-raised-real-rear-top-tie']
          moving=aa[arm+'-G24-upper-7L-cross-moving']
          rear_origin_span=[float(fixedU12[...,0].max()),float(movingU12[...,0].min())]
          fwd_origin_span=[float(fixedU36[...,0].min()),float(movingU36[...,0].max())]
          crown_gap=float(well[...,1].min()-moving[...,1].max())
          r0=aa[arm+f'-G24-both-guide-end-half-bush-{side}--22']
          r1=aa[arm+f'-G24-both-guide-end-half-bush-{side}-54']
          rear={'faces':face(r0,aa[arm+'-input-back-bridge-lower'],-20.),'cap_U_limit':float(r0[...,0].max())}
          fr={'faces':face(r1,aa[arm+f'-fixed-guide-48.0-{i}'],52.),'cap_U_limit':float(r1[...,0].min())}
          rows.append(dict(side=side,zero_stop_rear=f0,final_stop_front=f1,
             stationary_and_moving_seat_U_rear=rear_origin_span,stationary_and_moving_seat_U_front=fwd_origin_span,
             rear_crown_V_clearance_mm=crown_gap,axis_longitudinal_inner_collar=rear,axis_longitudinal_forward_collar=fr,
             monotonic_nominal_pair_separation_during_stroke_mm=dict(rear='s as U displacement',front='16−s as U displacement')))
       e['arms'][arm]=rows;save_atomic(out,e)
       print(arm,[(v['zero_stop_rear']['mesh_intersection_areas_sum_mm2'],
           v['final_stop_front']['mesh_intersection_areas_sum_mm2'],
           v['rear_crown_V_clearance_mm'])for v in rows],flush=True)
    return e
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--base',type=Path,default=G.BASE)
    a.add_argument('-o','--output',type=Path,default=G.H/'s1-g24-r1-contact.json')
    p=a.parse_args();run(p.output,p.base)

