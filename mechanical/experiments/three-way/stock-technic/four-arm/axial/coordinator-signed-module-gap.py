"""Continuous pairwise packaging bound for X104 four vertical stock bare modules."""
from __future__ import annotations
from functools import lru_cache
import importlib.util
from itertools import combinations
import json
from math import acos,cos,radians,sin,sqrt
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("q",P/"coordinator-quarter-housing-screen.py")
Q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
H,N=Q.H,Q.N
X,INDEX=104.,90.

@lru_cache(None)
def bounds():
    # The affine P(s) input and rX(phi) are explicitly constructed by nose24.one().
    group={}
    for s,pin in [(0.,False),(16.,True)]:
        for p in N.one(s,0.,pin):
            raw=N.mesh(p).reshape(-1,3)
            group.setdefault(p['id'],(p['group'],[]))[1].append(raw)
    rows=[]
    lever=0.
    for name,(kind,rr) in group.items():
        mesh=np.concatenate(rr)
        lo,hi=mesh.min(axis=0),mesh.max(axis=0)
        lever=max(lever,float(np.max(np.linalg.norm(mesh,axis=1))))
        if kind in ('roll-input-manual','nose-slide-roll'):
            rr=float(np.max(np.linalg.norm(mesh[:,1:],axis=1)))
            lo[1:]=-rr
            hi[1:]=rr
        rows.append((name,lo,hi))
    return rows,lever

def axial_compass_boxes(a):
    A=H.M.ARM_ROT[a]@N.rX(INDEX)
    o=H.M.ARM_ROT[a]@np.array([-X,0.,0.])
    out=[]
    for name,lo,hi in bounds()[0]:
        c=(lo+hi)/2
        h=np.abs(A)@((hi-lo)/2)
        c=A@c+o
        out.append((a+':'+name,c-h,c+h))
    return out

def check(a,b):
    d=[]
    bb=axial_compass_boxes(b)
    lo=np.array([q[1] for q in bb])
    hi=np.array([q[2] for q in bb])
    for k,p,q in axial_compass_boxes(a):
        gap=np.maximum(0.,np.maximum(lo-q,p-hi))
        r=np.linalg.norm(gap,axis=1)
        j=int(r.argmin())
        d.append((float(r[j]),k,bb[j][0]))
    e=min(d)
    return {"pair":a+b,"nominal_swept_aabb_distance_lower_mm":e[0],"boundary_part_ids":[e[1],e[2]]}

def angular_bound(e_deg):
    a=radians(e_deg)/2.
    # Multiplication of the three unit quaternions for ordered world X,Y,Z.
    # Its scalar part is c_X c_Y c_Z +/- s_X s_Y s_Z. Lower bound holds for
    # every combination of independent signed Euler errors.
    q_min=cos(a)**3-sin(a)**3
    return 2*acos(min(1.,max(-1.,q_min)))

def main():
    angular=angular_bound(2.)
    lever=bounds()[1]
    one=2.*lever*sin(angular/2.)+sqrt(3.)
    out={"status":"HOLD_WIRES_MOUNTING_AND_OUTPUT_GRIP_ABSENT",
         "source_geometry":H.source_geometry(),
         "footprint":"Actual stock bare modules at X104 and +90 degree stator index. Only geometry loaded by nose24.one. No bridges or supports beyond those modeled.",
         "method":"Per-part conservative world-aligned bounds over every 0…16mm input and full rotary phase. Rotating rows are enclosed by a cylinder about U; nonrotating rows translate affinely between source endpoint positions. Endpoint dock pins included for whole envelope. The distance between enclosing boxes lower-bounds every underlying part distance. Per-module assumptions worsen both sides independently.",
         "independent_install_bound_deg_each_euler_axis":2.,
         "independent_install_bound_mm_along_each_translation_axis":1.,
         "lever_radius_from_stator_origin_mm":lever,
         "net_rigid_attitude_bound_degrees":angular*180/np.pi,
         "one_module_farthest_point_displacement_bound_mm":one,
         "part_pair_bounds":[]}
    for a,b in combinations("LRFB",2):
        n=check(a,b)
        n["after_two_full_install_reserves_lower_mm"]=n["nominal_swept_aabb_distance_lower_mm"]-2.*one
        out["part_pair_bounds"].append(n)
    assert all(x["after_two_full_install_reserves_lower_mm"]>0. for x in out["part_pair_bounds"]),out
    (H.output_dir()/'true-X104-signed-module-gap.json').write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
