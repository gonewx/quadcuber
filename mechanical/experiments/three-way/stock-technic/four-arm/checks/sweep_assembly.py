"""Supplemental nominal head vs other mechanism parts.

Surface meshes: all 73 rotating head instances. A full-axis radial/axial
separating box can prove clearance for selected pairs. Remaining pairs are
tested at sampled angles for strict mesh intersections only. This is not
a substitute for sweep.py (mesh vs ideal adjacent cube layer).
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
import sweep as S
sys.path.insert(0,str(S.ROOT / "mechanical/experiments/three-way/four-arm"))
import build as B

E=1e-7


def hit_segment(a,b,faces):
    e1=faces[:,1]-faces[:,0]
    e2=faces[:,2]-faces[:,0]
    d=b-a
    x=np.cross(d,e2)
    det=np.einsum('ij,ij->i',e1,x)
    ok=np.abs(det)>E
    safe=np.where(ok,det,1.)
    q=a-faces[:,0]
    u=np.einsum('ij,ij->i',q,x)/safe
    y=np.cross(q,e1)
    v=(y@d)/safe
    t=np.einsum('ij,ij->i',e2,y)/safe
    keep=np.flatnonzero(ok&(u>E)&(v>E)&(u+v<1-E)&(t>E)&(t<1-E))
    if len(keep):
        i=keep[0]
        return a+t[i]*d,int(i)
    return None


def one_direction(moving,fixed):
    lo,hi=fixed.min(1),fixed.max(1)
    center=(lo+hi)/2
    radius=np.linalg.norm(hi-center,axis=1).max()
    tree=cKDTree(center)
    vlo,vhi=moving.min(1),moving.max(1)
    origin=(vlo+vhi)/2
    candidates=tree.query_ball_point(origin,radius+np.linalg.norm(vhi-origin,axis=1)+E)
    for i,ids in enumerate(candidates):
        if not len(ids):
            continue
        ns=np.asarray(ids)
        ns=ns[np.all(hi[ns]>=vlo[i]-E,axis=1)&np.all(vhi[i]>=lo[ns]-E,axis=1)]
        if not len(ns):
            continue
        for j in range(3):
            got=hit_segment(moving[i,j],moving[i,(j+1)%3],fixed[ns])
            if got is not None:
                q,k=got
                return q,i,int(ns[k])
    return None


def mesh_cross(a,b):
    alo,ahi=a.reshape(-1,3).min(0),a.reshape(-1,3).max(0)
    blo,bhi=b.reshape(-1,3).min(0),b.reshape(-1,3).max(0)
    if np.any(ahi < blo-E) or np.any(bhi < alo-E):
        return None
    got=one_direction(a,b)
    if got is not None:
        return got
    got=one_direction(b,a)
    return (got[0],got[2],got[1]) if got is not None else None


def cylinder_bound(mesh):
    flat=mesh.reshape(-1,3)
    lo,hi=flat.min(0),flat.max(0)
    radial_near=np.linalg.norm(np.maximum(0.,np.maximum(lo[1:],-hi[1:])))
    radius=np.linalg.norm(flat[:,1:],axis=1).max()
    return np.array([[lo[0],radial_near],[hi[0],radius]])


def separate(a,b):
    return float(max(np.max(a[0]-b[1]),np.max(b[0]-a[1])))


def audit(case,arm,stroke,robs,angle,modifiers=()):
    matrix=B.M.ARM_ROT[arm]
    move=[(f"{arm}-{i:03d}",p.name,S.C.world(p)) for i,p in enumerate(S.C.module(stroke,0),1) if p.head]
    ob=[(part,p.name,S.C.world(p)@matrix) for part,p in robs]
    mbr=[cylinder_bound(t) for _,_,t in move]
    obr=[cylinder_bound(t) for _,_,t in ob]
    pairs=[]; best=None
    for i,a in enumerate(mbr):
        for j,b in enumerate(obr):
            d=separate(a,b)
            if d<=E:
                pairs.append((i,j))
            elif best is None or d<best["universal_radial_axial_clearance_lower_bound_mm"]:
                best={"pair":[move[i][0],ob[j][0]],"universal_radial_axial_clearance_lower_bound_mm":d}
    samples=[];witnesses={}
    for ag in angle:
        turn=B.M.rot_x(float(ag))
        pos={i:move[i][2]@turn.T for i,_ in pairs}
        count=0
        for i,j in pairs:
            found=mesh_cross(pos[i],ob[j][2])
            if found is not None:
                count+=1
                key=f"{move[i][0]}/{ob[j][0]}"
                if key not in witnesses:
                    q,u,v=found
                    witnesses[key]={"at_deg":ag,"moving":move[i][:2],"static":ob[j][:2],
                                    "triangles":[u,v],"world_mm":(q@matrix.T).tolist()}
        samples.append({"angle_deg":ag,"strict_intersecting_pairs":count})
    return {"id":case,"modifiers":modifiers,"head_instances":len(move),"external_static_instances":len(ob),
            "all_pairs":len(move)*len(ob),"all_rotation_separating_bound_pairs":len(move)*len(ob)-len(pairs),
            "remaining_pairs_need_angle_check":len(pairs),"closest_certified_pair":best,
            "samples":samples,"witnesses":list(witnesses.values()),
            "unresolved_pairs_without_observed_hit":len(pairs)-len(witnesses)}


def inputs():
    down=B.TRAVEL
    core=[(f"core-{i}",p) for i,p in enumerate(S.C.core_parts(down),1) if B.ROLE[p.note]!="lever"]
    frame=[(f"frame-{i}",p) for i,p in enumerate(B.frame_parts(),1)]
    lever=[(f"new-lift-{i}",p) for i,p in enumerate(B.pivot_parts()+B.lever(down),1)]
    native=S.C.state_parts({})
    arms=[]
    for i,part in enumerate(native):
        if part.arm!="R":
            arms.append((f"{part.arm}-{i%167+1:03d}",part))
    yield "R_closed_drive_external_neighbours","R",0.,core+frame+lever+arms,list(range(-180,181,15)),(
        "tray down; original closed head R rotates; external L/F/B all closed vertical; exclude R's same-arm mating hardware and cube, handled separately",)
    upper=[(f"core-{i}",p) for i,p in enumerate(S.C.core_parts(0),1) if B.ROLE[p.note]!="lever"]
    old=[(f"old-lever-{i}",p) for i,p in enumerate(S.C.core_parts(0),1) if B.ROLE[p.note]=="lever"]
    new=[(f"new-lever-{i}",p) for i,p in enumerate(B.pivot_parts()+B.lever(0),1)]
    for version,fixture in (("old",old),("new",new)):
        yield f"F_open_insertion_upper_tray_{version}","F",B.M.OPEN_S,upper+frame+fixture,[50,40,30,20,10,0],(
            "upper tray; one open F rolls 50→0; equipment fixture only, not joint move of other heads nor deflections",)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o","--output",type=Path)
    args=parser.parse_args()
    out={"scope":__doc__,"method":"Parametrically exact rigid-axis cylindrical bounds; strict segment-through-triangle interior witness only for sampled angles. Unresolved pairs are never certified missing contacts. Tangency or coplanar overlap can escape these strict witnesses.",
         "audits":[audit(*args) for args in inputs()]}
    text=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text,end="")

if __name__=="__main__":
    main()

