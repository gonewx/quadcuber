#!/usr/bin/env python3
"""Original front cradle removed 48mm: independent native full-turn sweep."""
import json,math
import numpy as np
from build_600_front_release_cradle import build,b,d,OUT
from build_551_return_cup_keeper import hull
from screen_600_detachable_bench_catch import poses
from native_check import bounds,crossing

def sweep_box_proof(S,M,states,native):
    # The only moving branches during this parked-open yaw sequence have
    # pure world +Y revolute joints rooted directly under the fixed frame;
    # the remainder was compared at its constant pose, never interpolated.
    joints={q['id']:q for q in b.b.joints()}
    moving={k for k in states[0]['p'] if len({row['p'][k] for row in states})>1}
    assert moving=={'table','drive'}
    assert all(joints[k]['type']=='revolute' and joints[k]['axis']==[0,1,0] for k in moving)
    roots={joints[k]['nodeId'] for k in moving}
    assert all(S[k]['parent']=='frame' and S[k]['quaternion']==d.I for k in roots)
    def root(k):
        while k:
            if k in roots:return k
            k=S[k]['parent']
        return None
    P=states[0]['p'];b.ac.N=S
    cache={};dims=[]
    for k,X in native.items():
        mat,c=b.ac.transform(S[k],cache,P);XY=X@mat.T+c
        L,H=XY.min(0),XY.max(0)
        a=root(k)
        if a:
            xc,_,zc=S[a]['position']
            rad=float(np.hypot(XY[:,0]-xc,XY[:,2]-zc).max())
            L[0],H[0],L[2],H[2]=xc-rad,xc+rad,zc-rad,zc+rad
        dims.append((k,L,H))
    mine=[]
    for name,T in sorted(M.items()):
        l,h=bounds(T)
        m,who=min((float(np.maximum(l-H,L-h).max()),k) for k,L,H in dims)
        mine.append((m,name,who))
    v,k,j=min(mine)
    return {'continuous_native_yaw_all_stock_aabb_minimum_separating_axis_mm':v,
            'global_min_fixture_machine_witness_ids':[k,j], 'fixture_items':len(M),'machine_items':len(dims),
            'rotating_branches':sorted(roots), 'proof':'Rigid native triangles remain in continuous Y-rotation cylinder (radius at most maximum XZ vertex norm by convexity). Compare its conservative coordinate box to each independent fixture mesh coordinate box. All other initial boxes are stationary for this specific action; subtract numeric allowance before using positive separation.',
            'numerical_allowance_mm':1e-7,'continuous_positive_stowed_stock_geometry':v>1e-7}

def screen(S,G):
    M={k:b.mv(S[k],S)+[0,0,48.] for k in G}
    nm=sorted(M);lo,hi=map(np.asarray,zip(*(bounds(M[k]) for k in nm)))
    machine=sorted(k for k,n in S.items() if n.get('meshId') and k not in G)
    native={k:hull(S[k]) for k in machine}
    matches={};known=set();possible=set();gmin=float('inf')
    states=poses()['installed_full_yaw_explicit_negative']
    for i,row in enumerate(states):
        b.ac.N=S;cache={};bb=[]
        for k in machine:
            R,c=b.ac.transform(S[k],cache,row['p']);P=native[k]@R.T+c;bb.append((P.min(0),P.max(0)))
        Ll,Hu=map(np.asarray,zip(*bb))
        gaps=np.maximum(lo[:,None,:]-Hu,Ll-hi[:,None,:]).max(2)
        gmin=min(gmin,float(gaps.min()))
        for j,k in zip(*np.where(gaps<-1.e-7)):
            q=nm[j],machine[k]
            if q in known or q in matches:continue
            if S[q[1]]['parent']=='frame':known.add(q)
            possible.add(q)
            T=b.mv(S[q[1]],S,row['p'],k='99550c01.dat' if q[1] in ('motor-table','motor-rocker') else None)
            if w:=crossing(M[q[0]],T):matches[q]=dict(pose_index=i,xyz_mm=w)
    minz=float(lo[:,2].min())
    return {'physicalAcceptance':False,'automaticPoweredRelease':False,'candidate_positive_Z_clearance_shift_mm':48,
            'roll_is_parked_and_clamp_open_during_stowed_yaw':True,'native_yaw_poses_0_to_360_by_2deg':181,
            'native_nonmating_first_hits':{' + '.join(q):w for q,w in sorted(matches.items())},'pairs_entering_AABB':len(possible),
            'signed_AABB_box_separation_mm':gmin,'min_cradle_Z_from_cube_center_mm':minz,
            'continuous_axis_Z_margin_for_centered_nominal_56_yaw_cube_only_mm':minz-28*math.sqrt(2),
            'independent_analytic_stock_sweep':sweep_box_proof(S,M,states,native),
            'note':'Positive cube margin assumes centered cube with yaw only. Continuous stock bound applies only once the detached fixture is at its exact +48 mm stowed location and right released clamp and parked roll geometry. No such continuous bound is claimed for hand insertion, roll during use or loaded safety.'}

if __name__=='__main__':
    S,G,_,_,_=build();OUT.mkdir(exist_ok=True)
    o=screen(S,G[1]);print(o)
    (OUT/'600-front-oem-cradle-positive-Z48-stowed-yaw.json').write_text(json.dumps(o,indent=2)+'\n')
