"""Independent reference check for 10197 + 32123 + 59895 (stock LEGO parts).

Rebuilds archived front with original target pose/asset meshes. Pressure is
sensitivity, not a LEGO tolerance, material characterization or release.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import argparse
import json
import math
import numpy as np
import sweep as S
import sweep_samples as sat
import sweep_assembly as tree
import tyre_rot90 as arch

C=S.C
M=C.m
P=Path(__file__).resolve().parent
for f in (P/'stockassets').glob('*.dat'):
    C.files[f.name]=f.read_text().splitlines()
open_mm=M.OPEN_S*.4
W=56./6.
HC=np.array([W,W,W])
EPS=1e-7

@dataclass
class Part:
    id:str
    part:str
    kind:str
    tri:np.ndarray


def candidate_parts(variant,arm,opening_fraction=0.,roll=0.,include_fixed=False):
    import sys
    sys.path.insert(0,'/tmp/qc-stock-only/one')
    if variant in ('B2-cage','B2'):
        sys.path.insert(0,'/tmp/qc-stock-only/one/b2')
        import b2_head
        return b2_head.parts(arm=arm,opening_fraction=opening_fraction,roll_deg=roll,coord='ldraw',include_fixed=include_fixed)
    import stock_head
    return stock_head.parts(variant,arm=arm,opening_fraction=opening_fraction,roll_deg=roll,
                            coord='ldraw',include_fixed=include_fixed)

@lru_cache(maxsize=16)
def arms(arm,stroke_mm,roll,variant):
    if variant not in ('old','stock'):
        rows=candidate_parts(variant,arm,stroke_mm/open_mm,roll,False)
        return [Part(p['id'],p['part_id'],p['material'],p['triangles_mm']) for p in rows]
    s=stroke_mm/.4
    pp=C.module(s,roll,False,True)
    if variant=='stock':
        pp=arch.apply(M,pp,s,roll)
    stats=[]
    for i,p in enumerate(pp,1):
        if not p.head:
            continue
        G=C.world(p)@M.ARM_ROT[arm].T
        stats.append(Part(f"{arm}-{i:03d}",p.name,"rubber" if p.name in ("50945_nominal.dat","59895.dat") else "hard",G))
    return stats


def neighbour(variant,lateral,roll,dy=0.,stroke=0.):
    target=arms('L',stroke,0.,variant)
    T,d=S.pose({'dz_mm':lateral,'roll_deg':roll,'dy_mm':dy})
    sides={}
    for side,sign in (("positive",1),("negative",-1)):
        data={'hard':None,'rubber':None}
        witnesses=[]
        for p in target:
            tri=(p.tri-S.PIVOT)@T.T+S.PIVOT+d
            v,pt,ti=S.extremum(tri,S.RADIUS,sign)
            if v is None:continue
            if v>=S.HALF:
                if (sign*tri[:,:,2]).min()>=S.HALF:continue
                raise RuntimeError('Exceeded original test bounds: needs far axial clipping')
            score=S.LAYER-v
            w=S.math_witness(tri,sign) if score< -EPS else None
            row={"axial_margin_mm":score,"part":p.part,"id":p.id,"triangle":ti,
                 "limit_point_mm":pt.tolist(),"strict_witness":w}
            if data[p.kind] is None or data[p.kind]['axial_margin_mm']>score:
                data[p.kind]=row
            if w is not None:
                witnesses.append({**row,"kind":p.kind})
        sides[side]={**data,"any_part_witnesses":witnesses}
    return {"variant":variant,"dz_mm":lateral,"roll_deg":roll,"dy_mm":dy,"stroke_mm":stroke,"parts":len(target),
            "triangles":sum(len(p.tri) for p in target),"sides":sides}


def verify_active(variant,lateral,roll,dy=0.,step=2.):
    target=arms('L',0.,0.,variant)
    T,_=S.pose({'roll_deg':roll})
    tri=[(p,(p.tri-S.PIVOT)@T.T+S.PIVOT) for p in target]
    d=np.array([0.,dy,lateral])
    cases=[]
    for yo in (-1,0,1):
        for zo in (-1,0,1):
            cases.append(((-1,yo,zo),np.array([-1,yo,zo])*56./3.))
    phases={'+90':(0.,90.),'-90':(-90.,0.),'+180':(0.,180.),'-180':(-180.,0.)}
    smallest={k:{m:(math.inf,None,None,None) for m in ('hard','rubber')} for k in phases}
    hits={k:{'hard':None,'rubber':None} for k in phases}
    intended={}
    N=math.ceil(360./step)
    for angle in np.linspace(-180,180,N+1):
        D=M.rot_x(-angle)@d
        active=[k for k,(start,end) in phases.items() if start-EPS<=angle<=end+EPS]
        for p,X in tri:
            qlo=X.reshape(-1,3).min(0)+D
            qhi=X.reshape(-1,3).max(0)+D
            for idx,ctr in cases:
                intended_contact=p.kind=='rubber' and idx[1]!=0 and idx[2]==0
                sep=max(float(np.maximum((ctr-HC)-qhi,qlo-(ctr+HC)).max()),0.)
                local=X+D-ctr
                witness=None
                if sep<=2.0:
                    g=sat.sat(local,HC)
                    sep=max(sep,float(g.min()),0.)
                    if sep<=EPS:
                        for j in np.flatnonzero(g<=EPS):
                            w=sat.interior(local[j],HC)
                            if w is not None:
                                witness={"triangle":int(j),"co_rotating_mm":(w+ctr).tolist(),
                                         "point_depth_mm":float((HC-np.abs(w)).min())}
                                break
                if intended_contact:
                    if witness and p.id not in intended:
                        intended[p.id]={"part":p.part,"angle_deg":float(angle),"cubie":idx,**witness}
                    continue
                for k in active:
                    if sep<smallest[k][p.kind][0]:
                        smallest[k][p.kind]=(sep,float(angle),p,idx)
                    if witness and (hits[k][p.kind] is None or abs(angle)<abs(hits[k][p.kind]['angle_deg'])):
                        hits[k][p.kind]={"id":p.id,"part":p.part,"angle_deg":float(angle),"cubie":idx,**witness}
    guard=2.*np.linalg.norm(d)*math.sin(math.radians(360./N)/4)
    ans={}
    for k, r in smallest.items():
        ans[k]={}
        for m,(lb,ang,p,idx) in r.items():
            ans[k][m]={"sample_separation_lower_bound_mm":lb,"at_deg":ang,"id":p.id,"part":p.part,"cubie":idx,
                "sample_motion_guard_mm":guard,"witness":hits[k][m],"certified_separation_lower_bound_mm":max(0.,lb-guard),
                "classification":"strict_box_interior" if hits[k][m] else ("continuous_relative_separation" if lb>guard+EPS else "unresolved")}
    return {"variant":variant,"lateral_mm":lateral,"roll_deg":roll,"dy_mm":dy,"sample_step_deg":360./N,
            "scope":"One actively rotating head relative to its own target slab. Same world-axis roll on both. No other neighboring pieces, stationary head or fixture; relative move arises only from fixed shaft offset.",
            "strokes":ans,"intended_soft_contacts_separately":intended}


def lever_check(arm,angle,stroke_mm):
    blocks=[(p.note,p.name,C.world(p)) for p in C.core_parts(0) if tree.B.ROLE[p.note]=='lever']
    head=arms(arm,stroke_mm,angle,'stock')
    rows=[]
    for p in head:
        for note,name,T in blocks:
            result=tree.mesh_cross(p.tri,T)
            if result is not None:
                pt,i,j=result
                rows.append({"id":p.id,"head_part":p.part,"kind":p.kind,"other":note,"other_part":name,
                             "triangles":[i,j],"world_mm":pt.tolist()})
    return {"arm":arm,"roll_deg":angle,"stroke_mm":stroke_mm,"witnessed_pairs":rows}


if __name__=='__main__':
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument('-o','--output',type=Path)
    pa.add_argument('--no-active',action='store_true')
    ns=pa.parse_args()
    qs=((0.,0.),(1.,2.),(-1.,-2.),(1.,-2.),(-1.,2.),(1.5,2.),(-1.5,-2.),(2.,3.),(-2.,-3.))
    out={"basis":"Original mechanism from local feat/three-way-end-to-end. Stock replacement logic and all 11 archived additional true LDraw meshes from cfc3f5f7e455d58954c985870f76935af0cd0f7f, no modified/custom physical part.",
         "limits":"Squared unchamfered 56 mm cube, pure rigid nominal meshes (rubber separated). Perturbations are assumed test conditions, not physical error ranges. Strict intrusion witnesses do not infer force/slip, and no production qualification is implied.",
         "neighbor_continuous":[neighbour(mode,*s) for mode in ('old','stock') for s in qs],
         "active_own_arc":[] if ns.no_active else [verify_active(mode,*s) for mode in ('old','stock') for s in ((0.,0.),(1.,2.),(-1.,-2.))],
         "old_U_lever_upper_tray_samples":[lever_check(a,ag,open_mm) for a in 'FB' for ag in (0.,10.,20.,30.,40.,50.)]+
             [lever_check(a,0.,open_mm*f) for a in 'FB' for f in (.25,.5,.75)]}
    data=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if ns.output:ns.output.write_text(data)
    else:print(data,end="")
