"""Compares completed native 4-arm bridge/original models at named CAD poses.

Box/SAT/strict mesh intersection and explicit uncertainty. No drive commands.
Outputs must not be used for powered release or to infer a fit tolerance.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import argparse
import json
import math
import re
import sys
import numpy as np

PTH=Path(__file__).resolve().parent
sys.path[:0]=[str(PTH.parent/'tolerances'),str(PTH.parent)]
import sweep as old
import sweep_assembly as tree
import sweep_samples as sat
import sweep_plan as P
import head_model as new
B=tree.B
C=old.C
EPS=1e-6
W=P.PITCH/2
CUBE_HALF=np.array([W,W,W])
NOMINAL_PIVOT=np.array([-28.,0.,0.])


@dataclass
class Body:
    id:str
    arm:str
    part:str
    kind:str
    role:str
    tri:np.ndarray
    lo:np.ndarray
    hi:np.ndarray


def shape(id,arm,part,kind,role,tri):
    v=tri.reshape(-1,3)
    return Body(id,arm,part,kind,role,tri,v.min(0),v.max(0))


@lru_cache(maxsize=12)
def local_arm(variant,stroke):
    if variant=='bridge':
        return [(p['id'][2:],p['part_id'],p['material'],p['is_rotating'],p['triangles_mm'])
                for p in new.parts('L',stroke,0,include_fixed=True)]
    return [(f"{i:03d}",p.name,'rubber' if p.name=='50945_nominal.dat' else 'hard',bool(p.head),C.world(p))
            for i,p in enumerate(C.module(stroke/.4,0),1)]


@lru_cache(maxsize=12)
def arm_parts(variant,arm,stroke,roll,dz,slop,dy):
    a=P.arm_matrix(arm)
    rot=P.rotation(0,roll)
    error=P.rotation(0,slop)
    d=np.array([0.,dy,dz])
    out=[]
    for id,part,material,moves,t in local_arm(variant,stroke):
        tri=((t@rot.T-NOMINAL_PIVOT)@error.T+NOMINAL_PIVOT+d)@a.T if moves else t@a.T
        out.append(shape(f"{arm}-{id}",arm,part,material,'rotor' if moves else 'arm-fixed',tri))
    return tuple(out)


@lru_cache(maxsize=1)
def fixtures_fixed():
    fixed=[(f"base-{i:03d}",p) for i,p in enumerate(B.frame_parts(),1)]
    fixed+=[(f"pivot-{i:03d}",p) for i,p in enumerate(B.pivot_parts(),1)]
    fixed+=[(p.note,p) for p in C.core_parts(0) if B.ROLE[p.note]=='fixed']
    return tuple(shape(id,'',p.name,'hard','fixture-fixed',C.world(p)) for id,p in fixed)


@lru_cache(maxsize=8)
def fixtures_moving(tray):
    lever=[(f"lever-{i:03d}",p,'lever') for i,p in enumerate(B.lever(tray),1)]
    lift=[(p.note,p,'tray') for p in C.core_parts(tray) if B.ROLE[p.note]=='moving']
    return tuple(shape(id,'',p.name,'hard',role,C.world(p)) for id,p,role in lever+lift)


def rounded(v,n=7):return np.round(np.asarray(v),n).tolist()


def gap(la,ha,lb,hb):return np.maximum(lb-ha,la-hb).max(axis=-1)


def strict_cube(body,cell,world_tri):
    t=(world_tri-cell.center)@cell.rotation
    seps=sat.sat(t,CUBE_HALF)
    minimum=float(seps.min())
    proof=None
    for j in np.flatnonzero(seps<=EPS):
        hit=sat.interior(t[j],CUBE_HALF)
        if hit is None:
            continue
        proof={"point_mm":rounded(hit@cell.rotation.T+cell.center),
               "triangle":int(j),"inside_box_mm":round(float((CUBE_HALF-np.abs(hit)).min()),8)}
        break
    return max(0.,minimum),proof


def cube_checks(box,lo,hi,pose):
    best={"hard":None,"rubber":None}
    intent={}
    hits={}
    samples=0
    for cell in P.cubies(pose):
        radius=np.abs(cell.rotation)@CUBE_HALF
        dist=gap(lo,hi,cell.center-radius,cell.center+radius)
        # Keep actual nearest positive box gap for all uninspected instances.
        for i,part in enumerate(box):
            allowed=bool(part.arm and P.allowed_rubber(part.arm,part.kind,cell,pose))
            v=float(dist[i])
            mat=part.kind
            if v>EPS:
                if not allowed and (best[mat] is None or best[mat]["lb_mm"]>v):
                    best[mat]={"lb_mm":v,"part":part.id,"cubie":cell.i}
                continue
            samples+=1
            lb,proof=strict_cube(part,cell,part.tri)
            if allowed:
                if proof:
                    key=part.id
                    if key not in intent or intent[key]["inside_box_mm"]<proof["inside_box_mm"]:
                        intent[key]={"ldraw":part.part,"cubie":cell.i,**proof}
                continue
            if best[mat] is None or best[mat]["lb_mm"]>lb:
                best[mat]={"lb_mm":lb,"part":part.id,"cubie":cell.i}
            if proof:
                key=(part.id,cell.i)
                hits[key]={"part":part.id,"ldraw":part.part,"kind":mat,"cubie":cell.i,**proof}
    return best,intent,hits,samples


def machine_checks(bodies,lo,hi,moved,seen,deep=True):
    # Pair tests only when at least one body is nominally in motion within
    # this phase. Own-arm intended assembly interfaces are not certified.
    if not len(moved):return None,{},0
    moved=np.array(moved,dtype=int)
    l=lo[moved,None,:];h=hi[moved,None,:]
    g=gap(l,h,lo[None,:,:],hi[None,:,:])
    id_to=[b.arm for b in bodies]
    a=np.array(id_to)
    # Own arm filtered. Two fixture pieces are outside this head sweep.
    invalid=a[moved,None]==a[None,:]
    changed=np.full(len(a),False);changed[moved]=True
    invalid|=changed[None,:]&(moved[:,None]>np.arange(len(a))[None,:])
    g[invalid]=float(np.inf)
    ij=np.unravel_index(np.argmin(g),g.shape)
    lb=max(0.,float(g[ij]))
    best={"lb_mm":lb,"pair":[bodies[moved[ij[0]]].id,bodies[ij[1]].id]}
    cand=np.argwhere(g<=EPS)
    hits={}
    for ri,b in cand:
        r=moved[ri]
        A,Z=bodies[r],bodies[b]
        key=tuple(sorted((A.id,Z.id)))
        if key in seen or not deep:
            continue
        ans=tree.mesh_cross(A.tri,Z.tri)
        if ans is not None:
            q,i,j=ans
            hits[key]={"pair":[A.id,Z.id],"parts":[A.part,Z.part],"materials":[A.kind,Z.kind],
                       "point_mm":rounded(q),"triangles":[i,j],"motion_pair":[A.role,Z.role]}
    return best,hits,len(cand)


def guard(phase, tstep, max_head_radius=62.):
    a,b=phase.start,phase.end
    max_head=max(abs(b.rolls[k]-a.rolls[k]) for k in P.ARMS)
    h=2*max_head_radius*math.sin(math.radians(max_head*tstep)/4)
    cube=max([abs(b.spins.get(k,0.)-a.spins.get(k,0.)) for k in a.spins.keys()|b.spins.keys()] + [abs(b.whole[1]) if b.whole else 0.])
    c=2*(P.CUBE/math.sqrt(2))*math.sin(math.radians(cube*tstep)/4)
    tray=abs(b.tray-a.tray)*tstep/2
    insert=np.linalg.norm(b.cube_pos-a.cube_pos)*tstep/2
    # 64 mm lever reach with conservative dr=(max polar arm outer length),
    # giving an upper bound on angular speed for the allowed nose Y interval.
    lift=2*76*math.sin((tray/math.sqrt(64.**2-32.**2))/2)
    if phase.kind=='jaw':
        return {"cube_mm":None,"machine_mm":None,"certifies_jaw_derivative":False,
                "reason":"Nonlinear linkage extrema between jaw samples not yet solved; no clear bar for jaw phases."}
    return {"cube_mm":h+c+insert,"machine_mm":2*h+max(tray,lift),
            "head_radius_bound_mm":max_head_radius,"certifies_jaw_derivative":True}


def run_phase(variant,phase,pressure,degrees,mm,deep):
    ts=phase.times(degrees,mm)
    bCube={"rigid":None,"rubber":None}
    best_machine=None
    crossing={}; contacts={}; machine={}
    overlap=0; cb=0
    changed_stroke={a for a in P.ARMS if phase.start.strokes[a]!=phase.end.strokes[a]}
    changed_roll={a for a in P.ARMS if phase.start.rolls[a]!=phase.end.rolls[a]}
    fixed=fixtures_fixed()
    max_r=0.
    for t in ts:
        pp=phase.at(t)
        arms=[g for a in P.ARMS for g in arm_parts(variant,a,round(pp.strokes[a],9),round(pp.rolls[a],8),*pressure)]
        scene=tuple(arms)+fixed+fixtures_moving(round(pp.tray,9))
        l=np.array([p.lo for p in scene]);h=np.array([p.hi for p in scene])
        # AABB radial upper bound is conservative for cylinder motion even
        # after the fixed perturbation; axial coord omitted per facing arm.
        for j,p in enumerate(arms):
            if p.role=='rotor' and p.arm in changed_roll:
                ax=P.FACES[p.arm][0]
                coords=[i for i in range(3) if i!=ax]
                max_r=max(max_r,float(np.linalg.norm(np.maximum(abs(l[j,coords]),abs(h[j,coords])))))
        cube,intents,hits,cbcases=cube_checks(scene,l,h,pp); cb+=cbcases
        for k,x in intents.items():
            if k not in contacts or contacts[k]['inside_box_mm']<x['inside_box_mm']:
                contacts[k]={"fraction":t,**x}
        for k,x in hits.items():
            if k not in crossing:
                crossing[k]={"fraction":t,**x}
        for k in bCube:
            x=cube['hard' if k=='rigid' else k]
            if x and (bCube[k] is None or bCube[k]['lb_mm']>x['lb_mm']):
                bCube[k]={"fraction":t,**x}
        moved=[i for i,p in enumerate(scene) if
                 (p.arm in changed_roll and p.role=='rotor') or p.arm in changed_stroke or
                 (phase.kind=='tray' and p.role in ('lever','tray'))]
        apart, mh, ca=machine_checks(scene,l,h,moved,machine,deep)
        if apart and (best_machine is None or best_machine['lb_mm']>apart['lb_mm']):
            best_machine={"fraction":t,**apart}
        if ca:
            overlap+=ca
        for key,x in mh.items():
            machine[key]={"fraction":t,**x}
    proof_guard=guard(phase,max(np.diff(ts)),max_r+math.hypot(pressure[0],pressure[2]))
    hard_fail=any(x['kind']=='hard' for x in crossing.values()) or any('hard' in x['materials'] for x in machine.values())
    rubber_fail=bool(crossing or machine) and not hard_fail
    if hard_fail: state='strict_hard_witness'
    elif rubber_fail: state='strict_rubber_geometry_witness_unintended'
    elif ((proof_guard["cube_mm"] is not None and all(v and v["lb_mm"]>proof_guard["cube_mm"] for v in bCube.values())) and
          (best_machine is None or (proof_guard["machine_mm"] is not None and best_machine["lb_mm"]>proof_guard["machine_mm"]))):
        state='certified_separation_for_nominated_unintended_pairs'
    else: state='unresolved_between_samples_or_box_candidates'
    def pose_record(f):
        if f is None:return None
        loc=phase.at(f)
        return {"fraction":f,"tray_drop_mm":loc.tray,"native_rolls_deg":loc.rolls,
                "jaw_strokes_mm":loc.strokes,"cube_pos_mm":loc.cube_pos.tolist(),"cube_spin_deg":str(loc.spins),"whole":loc.whole}
    return {"variant":variant,"phase":phase.name,"kind":phase.kind,"pressure":{"cross_bias_mm":pressure[0],"roll_bias_deg":pressure[1],"dy_mm":pressure[2]},
            "scope":{"start":pose_record(0.),"end":pose_record(1.),"sample_fractions":ts},
            "status":state,"samples":len(ts),"max_sample_interval_fraction":max(np.diff(ts)),
            "guards":proof_guard,"mesh_pair_mode":"strict triangle tests after AABB" if deep else "AABB only",
            "unresolved_machine_box_candidate_samples":overlap,"cube_narrowphase_candidates":cb,
            "sample_minimum_cube_lower_bounds":bCube,"sample_minimum_machine_lower_bound":best_machine,
            "intentional_rubber_contacts":contacts,
            "first_sample_witness_per_cube_pair":list(crossing.values()),
            "first_sample_witness_per_machine_pair":list(machine.values())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--phase",default=".*")
    p.add_argument("--variant",choices=['original','bridge','both'],default="bridge")
    p.add_argument("--degrees",type=float,default=15.)
    p.add_argument("--mm",type=float,default=6.)
    p.add_argument("--pressure",choices=['nominal','coupled','all'],default='nominal')
    p.add_argument("--fast",action='store_true',help='Mesh-muscle pairing AABB only, cube still exact SAT.')
    p.add_argument("-o","--output",type=Path)
    a=p.parse_args()
    params=[(0.,0.,0.)]
    if a.pressure in ('coupled','all'): params.extend(((1.,2.,0.),(-1.,-2.,0.)))
    if a.pressure=='all':params.extend(((1.,-2.,0.),(-1.,2.,0.),(.8,2.,-.5)))
    cases=[ph for ph in P.phases(new.OPEN_STROKE_MM) if re.fullmatch(a.phase,ph.name)]
    res=[]
    for variant in ('original','bridge') if a.variant=='both' else (a.variant,):
        for stress in params:
            for ph in cases:
                result=run_phase(variant,ph,stress,a.degrees,a.mm,not a.fast)
                res.append(result)
                print(variant,ph.name,stress,result["samples"],result["status"],file=sys.stderr,flush=True)
    out={"scope":__doc__,"same_arm_exclusion":"Own-arm component interfaces and fixture internal mates not covered. Independent opposite sides' legal motions selected only.",
         "contact":"Rubber of sole owning head may touch a nominal intended outer-slice center-band cubie at <=1 mm residual stroke; other contacts recorded. Physical force and positive geometric closuring not established. Ideal 56 mm square cubies, no chamfer or real material shape beyond meshes.",
         "method":"Sampled stock triangles and actual CadQuery surfaces; strict triangle/cubie-box containment and mesh/mesh crossing. AABB gaps lower bounds. For exact-axis phases guard bounds BOTH bodies (inclusive max angular increments); jaw-sample guard unavailable. Zero pair samples is not necessarily continuous separation.",
         "results":res}
    s=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if a.output:a.output.write_text(s)
    else:print(s,end="")


if __name__=="__main__":
    main()
