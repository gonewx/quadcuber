"""Stock head vs actual current low lever and unchanged tray/locator/old frame.

Each motion uses one head with the other arms absent from this pair audit.
The motion list contains open-roll, close, drop/raise and parked-quarter grip.
Strict mesh-crossing is recorded after broadphase; conservative bounds are not
a full assembly route, confirmation of grasp, or physical release.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import argparse,json,math,sys
import numpy as np
import two_stock as A

C=A.C
B=A.tree.B
T=40.8

def bounds(t):
    return t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)


@lru_cache(maxsize=40)
def fixture(travel):
    out=[]
    for i,p in enumerate(C.core_parts(travel),1):
        role=B.ROLE[p.note]
        if role!='lever':
            out.append((p.note,p.name,C.world(p),role))
    for kind,f in (('frame', B.frame_parts()),('pivot',B.pivot_parts()),('short-lever',B.lever(travel))):
        for i,p in enumerate(f,1):
            out.append((f'{kind}-{i}:{p.note}',p.name,C.world(p),kind))
    return out


def head_cached(variant,arm,op,ag):
    if variant in ('stock','old'):
        return A.arms(arm,op*A.open_mm,ag,variant)
    data=A.candidate_parts(variant,arm,op,ag,False)
    return [A.Part(p['id'],p['part_id'],p['material'],p['triangles_mm']) for p in data]


def travel_guard(active_r,step_angle,step_drop,jaw_step,fixture_role):
    if jaw_step:
        return None
    move=2.*active_r*math.sin(math.radians(step_angle)/4.)
    if fixture_role=='moving':
        move+=step_drop/2
    elif fixture_role=='short-lever':
        max_r=76.
        max_dtheta=(step_drop/2)/math.sqrt(64**2-32**2)
        move+=2*max_r*math.sin(max_dtheta/2)
    return move


def check(name,variant,arm,lo,hi,segments):
    # Each coordinate is opening fraction, native head roll, tray drop.
    tang=np.asarray(hi,dtype=float)-lo
    mat=B.M.ARM_ROT[arm]
    rows={}
    fixtures=fixture(lo[2])
    piv=np.array([64.,80.,0.])
    for clock in np.linspace(0,1,segments+1):
        op,ag,drop=np.asarray(lo)+tang*clock
        p=head_cached(variant,arm,float(op),float(ag))
        fixed=fixture(round(float(drop),9))
        if len(fixed)!=len(fixtures):
            raise ValueError('unexpected changes in fixture assembly')
        sl=np.array([bounds(T)[0] for id,k,T,role in fixed])
        sh=np.array([bounds(T)[1] for id,k,T,role in fixed])
        for x in p:
            rad=float(np.linalg.norm((x.tri@mat).reshape(-1,3)[:,1:],axis=1).max())
            xl,xh=bounds(x.tri)
            gap=np.maximum(sl-xh,xl-sh).max(1)
            for j,g in enumerate(gap):
                id,k,f,role=fixed[j]
                pair=(x.id,id)
                if pair not in rows:
                    rows[pair]={"sample_gap_lb_mm":math.inf,"witness":None,"roles":[x.kind,role],"parts":[x.part,k],
                                "guard_mm":travel_guard(rad,abs(tang[1])/segments,abs(tang[2])/segments,abs(tang[0])/segments,role)}
                row=rows[pair];g=float(g)
                if row['sample_gap_lb_mm']>g:
                    row['sample_gap_lb_mm']=g
                    row['sample_q']=float(clock)
                    row['sample_pose']={"open_frac":float(op),"native_deg":float(ag),"drop_mm":float(drop)}
                if g<0. and row['witness'] is None:
                    hit=A.tree.mesh_cross(x.tri,f)
                    if hit is not None:
                        w,a,b=hit
                        row['witness']={"point_mm":w.tolist(),"triangles":[a,b],"fraction":float(clock),
                            "pose":{"open_frac":float(op),"native_deg":float(ag),"drop_mm":float(drop)}}
    strongest={k:math.inf for k in ('hard','rubber')}
    near=[]
    hits=[]
    certified=0
    for pair,row in rows.items():
        g=row['sample_gap_lb_mm'];guard=row['guard_mm']
        if row['witness']:
            hits.append({"pair":pair,**row})
        if guard is not None and g>guard+1e-8:
            certified+=1
        else:
            near.append({"pair":pair,**row})
        strongest[row['roles'][0]]=min(strongest[row['roles'][0]],g)
    return {"phase":name,"variant":variant,"arm":arm,"start":lo,"end":hi,"samples":segments+1,
            "unique_pairs":len(rows),"certified_continuous_separation":certified,
            "unresolved_or_witnessed":len(near),"strict_crossing_witnesses":hits,
            "most_relevant_unresolved":sorted(near,key=lambda t:t['sample_gap_lb_mm']-(t['guard_mm'] or 0.))[:8],
            "global_sample_AABB_gap_lower_bounds_mm":strongest}


def phases():
    for arm in 'FB':
        yield ('upper_open_approach',arm,(1.,50.,0.),(1.,0.,0.),25)
        yield ('upper_grip',arm,(1.,0.,0.),(0.,0.,0.),18)
        yield ('drop_or_retrieve_tray_closed_FB',arm,(0.,0.,0.),(0.,0.,T),25)
    for arm in 'RL':
        yield ('lower_open_to_contact_roll',arm,(1.,50.,T),(1.,90.,T),20)
        yield ('lower_grip_after_turn',arm,(1.,90.,T),(0.,90.,T),18)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--variant",default="stock")
    p.add_argument("--phase")
    p.add_argument("--only-arm")
    p.add_argument("-o","--output",type=Path)
    a=p.parse_args()
    sys.path.insert(0,'/tmp/qc-stock-only/one')
    rows=[]
    for n,arm,lo,hi,seg in phases():
        if a.phase and a.phase!=n or a.only_arm and a.only_arm!=arm:continue
        x=check(n,a.variant,arm,lo,hi,seg)
        rows.append(x)
        print(n,arm,x['unique_pairs'],x['certified_continuous_separation'],
              len(x['strict_crossing_witnesses']),flush=True,file=sys.stderr)
    out={"scope":__doc__,"method":"Every head part versus each fixture part, sample AABB separation lower bounds, strict surface crossings checked where positive broad overlap. Motion guard includes each moving body. Jaw motion derivative not certified; no null guard is cleared. Frame internal and head-to-head pairs are out of this specific audit.",
         "cases":rows}
    text=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if a.output:a.output.write_text(text)
    else:print(text,end="")
