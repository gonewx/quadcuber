#!/usr/bin/env python3
"""Native original R/L signed isolation: same mesh, 2 paired disturbances, fixed q0."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import geometry as G

D=0.12
W=1.25
ROLL=2.0
PITCH=.21
IDEAL=28.

def rz(degrees):
    c,s=math.cos(math.radians(degrees)),math.sin(math.radians(degrees))
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def faced(T,hand,vside):
    # Distinct from W adjacent layer: this is the exact finite own U-slab surface footprint.
    sample=T@np.diag([hand,vside,1.])
    L=np.array([G.SEAM,-1e6,-IDEAL]); H=np.array([IDEAL,1e6,IDEAL])
    ids=np.flatnonzero((sample[...,0].max(1)>=L[0])&(sample[...,0].min(1)<=H[0])&
                       (sample[...,2].max(1)>=L[2])&(sample[...,2].min(1)<=H[2]))
    best=None
    for i in ids:
        P=list(sample[i])
        for k in (0,2):
            P=G.clip(G.clip(P,k,L[k],1),k,H[k],-1)
            if not P:break
        if P:
            pt=min(P,key=lambda x:x[1])
            q=pt[1]-IDEAL
            if best is None or q<best['signed_true_face_separation_mm']:
                best=dict(signed_true_face_separation_mm=float(q),original_true_triangle_ix=int(i),
                          face_footprint_mesh_uvw_mm=(pt*np.array([hand,vside,1.])).tolist())
    return best

def fixed_bounds(X):
    # Cases already transformed to their exact given error. Reusing disk computation with zero
    # width here avoids expanding point scenarios into an unmeasured joint error box.
    old=G.TOL
    try:
        G.TOL=(0.,0.,0.,0.)
        v=G.full_box(X,0.)
    finally:
        G.TOL=old
    return v

def own_hard(A,hand):
    lo=np.array([G.SEAM if hand>0 else -IDEAL,-IDEAL,-IDEAL])
    hi=np.array([IDEAL if hand>0 else -G.SEAM,IDEAL,IDEAL])
    hit=[]
    for i,(n,T,_) in A.items():
        if n=='50945_nominal.dat':continue
        x=G.recthit(T,lo,hi)
        if x:hit.append(dict(id=i,n=n,depth_to_closest_ideal_face_mm=x[0],triangle=x[1],world_UVW_mm=x[2]))
    return hit

def wing(M,name):
    hand=1 if name=='R' else -1
    allP={i:p for i,p in enumerate(M.state_parts({name:(0.,0.)}),1) if p.arm==name}
    pivot=115 if name=='R' else 282
    assert allP[pivot].name=='18938.dat'
    p=allP[pivot].pos*.4
    assert np.allclose(p,[104.*hand,0.,0.])
    A={i:(z.name,M.world(z))for i,z in allP.items()if z.head}
    assert len(A)==73
    cases={}
    rows=[
      ('centered',0,0,0,0),
      ('W_only',0,-W,0,0),('roll_only',0,0,-ROLL,0),
      ('W_and_roll',0,-W,-ROLL,0),
      ('V_only',D,0,0,0),('pitch_only',0,0,0,-hand*PITCH),
      ('V_and_pitch',D,0,0,-hand*PITCH),
      ('both_groups',D,-W,-ROLL,-hand*PITCH),
      ('mirror_W_sign',0,W,ROLL,0),
      ('mirror_V_sign',-D,0,0,hand*PITCH),
    ]
    for label,dv,dw,roll,pitch in rows:
        XX={i:(n,(T-p)@rz(pitch).T@G.rU(roll).T+p+[0.,dv,dw],np.zeros(3))for i,(n,T) in A.items()}
        h={i:t for i,t in XX.items()if t[0]!='50945_nominal.dat'}
        outer=fixed_bounds(h)
        gel={}
        for i,(n,T,_)in XX.items():
            if n!='50945_nominal.dat':continue
            s=1 if T[...,1].mean()>0. else -1
            z=faced(T,hand,s)
            if not z:raise AssertionError((name,label,i))
            # Entire original tire positive gap is an exact separation certificate for this plane,
            # not an inference from one landmark or viewport.
            z['full_tire_supporting_plane_gap_mm']=float((s*T[...,1]).min()-IDEAL)
            gel['V+' if s>0 else 'V-']={'native_original_part_id':i,**z}
        hits={}
        for side in (-1,1):
            C=G.projCandidates(h,0.,0.,0.,0.,side)
            for a in (0.,-10.,10.):
                r=G.occ(C,side,a)
                if r:hits[f'W{side:+d}@{a:+g}deg']=r
        cases[label]=dict(world_dV_dW_rollU_pitchW=[dv,dw,roll,pitch],actual_leading_tire_faces=gel,
                          original_hard_own_zero_angle_witnesses=own_hard(XX,hand),
                          independently_turning_adjacent_layer_exact_hard_triangle_samples=hits,
                          fixed_case_full_union_signed_quarter_and_half_bounds_hard=outer)
    def g(label,side='V+'):
        return cases[label]['actual_leading_tire_faces'][side]['signed_true_face_separation_mm']
    for k in ('centered','W_only','roll_only','pitch_only','V_only','V_and_pitch','mirror_V_sign'):
        assert all(r['sufficient_lower_bound_mm']>0 for r in cases[k]['fixed_case_full_union_signed_quarter_and_half_bounds_hard'].values()),(name,k)
    for k in ('centered','W_only','roll_only','pitch_only','V_only','W_and_roll','mirror_W_sign'):
        assert max(g(k,'V+'),g(k,'V-'))<0.,(name,k)
    for k in ('W_and_roll','mirror_W_sign','both_groups'):
        assert any(z['part']=='32449.dat' for z in cases[k]['independently_turning_adjacent_layer_exact_hard_triangle_samples'].values()),(name,k)
    assert g('V_and_pitch')>.1 and g('mirror_V_sign','V-')>.1
    assert g('both_groups')>0.
    n={(i,t):h for i,(t,h) in A.items() if t in ('32449.dat','42610.dat')}
    yaw=(float(p[0])-hand*23.62088098238744)
    abs_y=max(float(np.max(abs(h[...,1]))) for (i,t),h in n.items() if t=='32449.dat')
    axial_target=(G.SEAM-W-abs_y*math.sin(math.radians(ROLL)))/math.cos(math.radians(ROLL))
    return dict(pivot={'world_uvw_mm':p.tolist(),'original_id':pivot},
       drive_axis_station_to_old_nominal_crown_world_U_mm=abs(yaw),
       original_hard_cheeks_closed_actual_W_halfwidth_mm=max(float(np.max(abs(h[...,2])))for (i,t),h in n.items()if t=='32449.dat'),
       original_cheek_max_abs_V_mm=abs_y,
       example_axial_separation_sufficient_hard_halfwidth_mm_not_a_part_tolerance=axial_target,
       endpoint_control_cases=cases)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',required=True,type=Path);p=ap.parse_args()
    M=G.load(p.base)
    z={a:wing(M,a)for a in ('R','L')}
    report=dict(source=G.BASE, units='mm, deg; U=world R, V down, W cross-layer',
        state='HOLD: controlled digitally isolated cases; no root repair, motor or hardware accepted',
        original_native_CAD_preserved=True,
        selected_example_disturbances_not_a_field_error_or_physical_tolerance=True,
        old_root_design_no_datum_adjustment_inferred=True,
        candidate_design_gate='independent W/roll hard envelope with both tire normals surviving V/pitch after real tray handoff; no substitution between signs',
        no_contact_force_or_actual_slippage_assumed=True,
        native_inputs_sha_index=hashlib.sha256((Path(__file__).parent/'SOURCE-SHA256SUMS').read_bytes()).hexdigest(),
        wings=z)
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main()
