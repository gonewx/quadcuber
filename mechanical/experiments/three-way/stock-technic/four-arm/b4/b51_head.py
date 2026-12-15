"""B5.1 sensitivity job: keep B5 closed geometry, remove an exposed root collar pair.

This is a CAD falsification of a known body pair. The flush through-pin loses
its separate W end catches, so this alone is not an operational solution.
"""
import argparse
from pathlib import Path
import json
import math
import numpy as np
import b5_head as D
A,B=D.A,D.B
HERE=Path(__file__).resolve().parent
VARIANT='B51-flush-root'
OPEN_STROKE_MM=D.OPEN_STROKE_MM
closed_angle=D.closed_angle
contact=D.contact
assets=D.assets

def parts(arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    p=D.parts(arm,opening_fraction,roll_deg,coord,include_fixed)
    r=[]
    for z in p:
        if 'root-end-32-' in z['id']:
            continue
        q=z.copy()
        if q['id'].endswith('-root-cross-32'):
            q['part_id']='4519.dat'
            q['role']=q['note']='root 3L cross-pin, flush outside ear, W clutch only'
            q['triangles_mm']=B.C.mesh(q['part_id'])*.4@q['rotation'].T+q['origin_mm']
        q['id']=q['id'].replace('-B5-','-B51-')
        r.append(q)
    return r

def signed_gap_for_soft_open(angle,roll=45):
    # Intersection measurement at the exact cube attitude, same nominal jaw
    # pivot. A comparison at extra jaw angle is not a command or kinematic proof.
    lo=np.full(3,-28.); hi=np.full(3,28.)
    evidence=[]
    for sy in (1,-1):
        m=D.pad_at(math.radians(angle),sy)@B.M.rot_x(roll).T
        floor=np.minimum(np.abs(m[...,0]),28.)
        for tri in m[np.all(m.max(axis=1)>=lo,axis=1)&np.all(m.min(axis=1)<=hi,axis=1)]:
            poly=list(tri)
            for ax in range(3):
                poly=B.S.poly_clip(poly,ax,-28.,-1.)
                poly=B.S.poly_clip(poly,ax,28.,1.)
            if poly:
                for x in [*poly,np.mean(poly,axis=0)]:
                    d=28.-max(abs(x))
                    if d>1e-6:
                        evidence.append((d,x))
    best=max(evidence,key=lambda w:w[0]) if evidence else None
    return dict(angle_deg=float(angle),roll_deg=roll,
        sampled_surface_cube_interior_depth_mm=0. if not best else float(best[0]),
        witness=None if not best else best[1].tolist())

def measured_stowness(sweep_tools):
    import sys
    sys.path.insert(0,str(sweep_tools))
    import sweep_assembly as sweep
    rows=[]
    for independent in (False,True):
        model=parts if independent else D.parts
        for ang in (-40,40,45,90):
            p=model('R',0,ang);q=model('F',0,0)
            hit=[]
            for a in p:
                if a['group']!='stock-front':continue
                x=a['triangles_mm'];xlo=x.min(axis=(0,1));xhi=x.max(axis=(0,1))
                for b in q:
                    y=b['triangles_mm']
                    if np.min(np.minimum(xhi,y.max(axis=(0,1)))-np.maximum(xlo,y.min(axis=(0,1))))<=1e-5:
                        continue
                    w=sweep.mesh_cross(x,y)
                    if w:
                        hit.append(dict(ids=[a['id'],b['id']],witness=w[0].tolist()))
            rows.append(dict(geometry='B5.1 flush' if independent else 'B5 before',R_roll_deg=ang,F_support_vertical=True,
                             cross_pairs=hit))
    return rows

def produce(out,sweep_tools):
    ps=parts(include_fixed=True)
    g=dict(id=VARIANT,release=False,B5_model_frozen=True,single_arm_count=len(ps),rotating_count=sum(x['rotating'] for x in ps),
        changed_front_to_back_axis_end_mm=[16.,12.],new_W_pin_retention='Two outer cross-shaped mounting holes rely on fit along W. The 5713 can lose its geometric U stop if this root cross-pin leaves; no physical/go recommendation.',
        conservative_action_clearance_note='Short sweep uses only closed held jaw pair at R-candidate roll vs F canonical vertical support.',
        targeted_roll_witnesses=measured_stowness(sweep_tools),
        open_soft_comparison=[signed_gap_for_soft_open(a) for a in (25.,26.,27.,28.,29.,30.)],
        open_soft_comparison_limit='Only soft CAD surface inside rigid unswept 56 mm cube at roll45. Larger angle is geometric sensitivity only; 25° is the source motion limit. Do not override servo/hinge limits or treat a single no-hit as a safe return.')
    t=out.with_suffix('.tmp');t.write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n');t.replace(out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep-tools',type=Path,default=HERE.parent.parent/'two')
    p.add_argument('--out',type=Path,default=HERE/'B51-flush-root-evidence.json')
    a=p.parse_args();produce(a.out,a.sweep_tools)
