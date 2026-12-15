"""Independent triangular-mesh vs rotating-layer box spot audit and guard.

This does not replace the analytic complete quarter sphere in sweep.py. A
positive normalized SAT gap is a distance lower bound. Compare it to the
motion bound to certify unsampled gaps; never treat no sample hits as a pass.
"""
from __future__ import annotations
import argparse
import math
import json
from pathlib import Path
import numpy as np
import sweep as S

HALF=np.array([S.HALF,S.HALF,(S.HALF-S.LAYER)/2])
EYE=np.eye(3)
EPS=1e-7
CUTOFF=8.0


def sat(t, half):
    """Separating-axis distance lower bound for each triangle vs a centered box."""
    if not len(t):
        return np.empty(0)
    hi=t.max(1)
    lo=t.min(1)
    gap=np.maximum(lo-half,-hi-half).max(1)

    def update(a):
        length=np.linalg.norm(a,axis=1)
        valid=length>1e-12
        radius=np.abs(a)@half
        projection=np.einsum('nij,nj->ni',t,a)
        separation=np.maximum(projection.min(1)-radius,-projection.max(1)-radius)
        norm=np.where(valid,length,1.)
        np.maximum(gap,np.where(valid,separation/norm,-np.inf),out=gap)

    u=t[:,1]-t[:,0]
    v=t[:,2]-t[:,0]
    update(np.cross(u,v))
    for e in (u,v,v-u):
        for axis in EYE:
            update(np.cross(e,axis))
    return gap


def interior(t,half,inset=EPS):
    """A strict point of the stock triangular surface in the solid ideal box."""
    pts=t
    for a in range(3):
        for sign in (-1,1):
            if not len(pts):
                return None
            dst=sign*pts[:,a]-(half[a]-inset)
            result=[]
            for i,q in enumerate(pts):
                k=(i+1)%len(pts)
                if dst[i]<=0:
                    result.append(q)
                if (dst[i]>0)!=(dst[k]>0):
                    result.append(q+((pts[k]-q)*dst[i]/(dst[i]-dst[k])))
            pts=np.asarray(result)
    if len(pts):
        return pts.mean(0)
    return None


def prepare(params,sign):
    R,d = S.pose(params)
    center=np.array([0.,0.,sign*(S.LAYER+S.HALF)/2])
    rigs={"rigid":[],"rubber":[]}
    excluded={"rigid":math.inf,"rubber":math.inf}
    for meta,mesh in S.native_parts(params.get("jaw_opening_mm",0.)):
        tri=S.transform(meta,mesh,params,R,d)-center
        low=tri.min(1); high=tri.max(1)
        near=np.maximum(0.,np.maximum(low[:,:2],-high[:,:2]))
        by_radius=np.hypot(near[:,0],near[:,1])-S.RADIUS
        by_z=np.maximum(low[:,2]-HALF[2],-high[:,2]-HALF[2])
        bound=np.maximum(by_radius,by_z)
        keep=bound<CUTOFF
        kind=meta["material"]
        if np.any(keep):
            rigs[kind].append((meta,tri[keep],np.flatnonzero(keep)))
        if np.any(~keep):
            excluded[kind]=min(excluded[kind],float(bound[~keep].min()))
    return center,rigs,excluded


def per_angle(meshes,excluded,center,angle):
    q=math.radians(angle)
    c,s=math.cos(q),math.sin(q)
    rotate=np.array([[c,s,0],[-s,c,0],[0,0,1]])
    record={}
    for kind in meshes:
        minimum=excluded[kind]
        witnesses=[]
        for meta,tri,tri_ids in meshes[kind]:
            t=tri@rotate.T
            distance=sat(t,HALF)
            minimum=min(minimum,float(distance.min()))
            for k in np.flatnonzero(distance<=EPS):
                point=interior(t[k],HALF)
                if point is not None:
                    witnesses.append({"part":meta,"triangle_index":int(tri_ids[k]),
                        "point_mm":(point@rotate+center).tolist(),
                        "interior_depth_mm":float((HALF-np.abs(point)).min())})
                    break
        record[kind]={"separation_lower_bound_mm":max(0.,minimum),"witnesses":witnesses}
    return record


def audit(id,params,step=2.0):
    steps=math.ceil(90/step)
    actual_step=90/steps
    angles=np.linspace(0.,90.,steps+1)
    residual=2*S.RADIUS*math.sin(math.radians(actual_step)/4)
    sides={}
    for label,sign in (("positive",1),("negative",-1)):
        center,mesh,excluded=prepare(params,sign)
        samples=[per_angle(mesh,excluded,center,a) for a in angles]
        by_mat={}
        for kind in mesh:
            hits=[(float(a),b[kind]["witnesses"]) for a,b in zip(angles,samples) if b[kind]["witnesses"]]
            gap=min(b[kind]["separation_lower_bound_mm"] for b in samples)
            first={}
            if hits:
                first={"+90":{"angle_deg":hits[0][0],"witnesses":hits[0][1]},
                       "-90":{"angle_deg":hits[-1][0]-90.,"witnesses":hits[-1][1]}}
                # Sliding party is the same axis-aligned square after a
                # quarter turn: the first contact within 180 is already in its first quarter.
                first["+180"]=first["+90"]
                first["-180"]=first["-90"]
            by_mat[kind]={"classification":("sampled_strict_intersection" if hits else
                    "continuous_separation_certified_from_samples" if gap>residual+EPS else
                    "miss_possible_use_analytic_envelope"),
                "sampling_guard_mm":residual,"minimum_sample_lower_bound_mm":gap,
                "certified_clearance_lower_bound_mm":max(0.,gap-residual),
                "first_observed_sample_by_travel":first,
                "witness_sample_angles_positive_quarter_deg":[a for a,_ in hits]}
        sides[label]=by_mat
    return {"id":id,"params":params,"step_deg":actual_step,"sides":sides}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o","--output",type=Path)
    parser.add_argument("--step",type=float,default=2.)
    args=parser.parse_args()
    if not (0.1<=args.step<=15.):
        parser.error("0.1 <= step <= 15°")
    select={"ideal","offset_+1.34","mix_dz0.5_roll1","mix_dz0.8_roll1","two_jaw_loaded_pose"}
    out={
        "scope":"73 native rigid parts incl. 2 separably reported nominal tires, at each sampled rigid pose. No compliance, force, or physical tolerance estimate.",
        "method":"Independent 13-axis SAT lower bound for triangle/box at fixed angles, strict inward clipping witness; angular sampling guard 2*r*sin(step/4). First observed sample is not true first onset.",
        "cases":[audit(id,p,args.step) for id,p in S.cases() if id in select]
    }
    text=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text,end="")


if __name__=="__main__":
    main()

