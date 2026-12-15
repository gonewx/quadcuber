"""Counterexample: simultaneous signed station error and tilted cube feed."""
from __future__ import annotations
import importlib.util
import json
from math import cos,sin,radians
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("v",P/"coordinator-quarter-housing-screen.py")
Q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
SAT=Q.H.SAT
H=np.full(3,28.)
ANCHOR=np.array([104.,0.,0.])

def rz(a):
    u=radians(a)
    return np.array([[cos(u),-sin(u),0.],[sin(u),cos(u),0.],[0.,0.,1.]])

def pop_witness(seq,case):
    a=rz(case["station_Rz_deg"])
    b=rz(case["cube_Rz_deg"])
    move=np.array([case["station_world_X_mm"],0.,0.])
    move_q=case["cube_world_X_mm"]
    best=None
    for name,p,mesh in seq:
        m=(mesh-ANCHOR)@a.T+ANCHOR+move
        if m[:,:,0].min() >= move_q + 28.*(abs(b[0,0])+abs(b[0,1])):
            continue
        for yy in np.linspace(-78.,0.,313):
            cq=np.array([move_q,yy,0.])
            shifted=(m-cq)@b
            idx=np.flatnonzero(np.all(shifted.max(1)>-H,axis=1)&np.all(shifted.min(1)<H,axis=1))
            for j in idx[SAT.sat(shifted[idx],H)<1e-8]:
                w=SAT.interior(shifted[j],H)
                if w is not None and (d:=float((H-np.abs(w)).min()))>1e-8:
                    if best is None or d>best['nearest_cube_face_depth_mm']:
                        best=dict(part_id=name,part=p,native_world_point_mm=(w@b.T+cq).tolist(),
                                  cube_center_xyz_mm=cq.tolist(),nearest_cube_face_depth_mm=d,triangle=int(j))
    return best

def main():
    seq=[p for p in Q.static('R',104.,90.,16.) if 'fixed-structural-tie' in p[0]]
    cases=[
        ("nominal",0.,0.,0.,0.),
        ("cube error only",0.,0.,2.,1.),
        ("station error only",-2.,-1.,0.,0.),
        ("coupled same-direction adverse",-2.,-1.,2.,1.)
    ]
    r=[]
    for k,b,u,c,v in cases:
        one=dict(label=k,station_Rz_deg=b,station_world_X_mm=u,cube_Rz_deg=c,cube_world_X_mm=v)
        one["strict_witness"]=pop_witness(seq,one)
        r.append(one)
        print(json.dumps(one),flush=True)
    assert all(not q["strict_witness"] for q in r[:-1])
    assert r[-1]["strict_witness"],"expected combined feed regression"
    out={"status":"HOLD_JOINT_INSTALLATION_AND_INFEED_TOLERANCE",
         "source_geometry":Q.H.source_geometry(),
         "scope":"x104 vertical bare real R structural tie; one signed mounting+cube angle and translation collision example. Physical elastic response is unknown. 'No hit' isolated cases are not universal at their sampled angles; conservative separate envelope proof is kept separately.",
         "cube_path_centre_y_mm":[-78.,0.],"cube_mm":56.,
         "world_Z_is_yaw_axis_of_this_screen":"Rz in XY, a pitch of the feeding square around world Z; not the unrelated jaw roll.",
         "cases":r}
    (Q.H.output_dir()/'true-X104-coupled-feed-stress.json').write_text(json.dumps(out,indent=2)+"\n")

if __name__=='__main__':main()
