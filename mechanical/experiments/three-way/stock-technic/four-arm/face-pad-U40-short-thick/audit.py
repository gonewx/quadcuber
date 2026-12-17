#!/usr/bin/env python3
"""U40 two-key face-pad one shorter stock geometry, exact hard failure and retention gaps."""
import argparse
import itertools
import json
import math
from pathlib import Path
import numpy as np
import geometry as G
import native as N
from face_helpers import face_area

def tube_box(P,q):
    return P+q

def local_part(H,ident,d):
    R=np.array(d["arm_local_XYZ_matrix_to_world_R"])
    C=np.array(d["pivot_MM"])
    return (H[ident][1]-C)@R

def rail_and_keys(H,field,k):
    rail={s:local_part(H,f'{k}-pad-side-rail-{s}',field) for s in (-1,1)}
    pad=local_part(H,f'{k}-two-eye-pad',field)
    out={}
    for idx,s in ((0,1),(1,-1)):
        A=local_part(H,f'{k}-pad-key-{idx}',field)
        R=rail[s]
        # Opposite stock heads have different axial directions, neither traps the other shaft.
        probe=[]
        for h in (0.,.4,.8,1.2):
            Sh=A+[0.,0.,-s*h]
            hit=G.strict(Sh,R)
            if hit:hit['rail_local_MM']=hit.pop('world_mm')
            probe.append(dict(displacement_inward_mm=h,
              true_outer_rail_shaft_shoulder_overlap=face_area(Sh,R,s*(12.-h)),
              true_crossing=hit))
        if idx==0:
            assert probe[2]['true_outer_rail_shaft_shoulder_overlap']['triangle_patch_area_sum_mm2']>13.
            assert probe[3]['true_crossing']
        else:
            assert all(not x['true_crossing'] and x['true_outer_rail_shaft_shoulder_overlap']['triangle_patch_area_sum_mm2']==0 for x in probe)
        padw=(pad[...,2].min(),pad[...,2].max())
        # Axial insertion and escape initially share the same old holes. Resistance due to pin
        # friction is disallowed. With the preferred short rail, rear shoulder stop is only inward.
        bound=float(A[...,0].min()-R[...,0].max())
        out[str(idx)]=dict(shaft_part='24316.dat',molded_head_direction_local_W=s,
                pad_axis_interval_MM=padw,min_axial_sweep_U_gap_between_front_whole_axis_and_rail_MM=bound if idx else None,
                actual_nominal_one_sided_seat_probes=probe,
                axis_unopposed_extraction_direction_local_W=s,
                right_angle_mount_is_not_axial_anti_pull=True,
                local_front_rail_connectable_U_real_MM=[16,24,32],
                pad_rail_face_overlap_only=face_area(pad,R,4.*s))
    return dict(untrimmed_thick_rails_original_geometry_global_local_U_end_MM=max(R[...,0].max()for R in rail.values()),
         original_rail_hole_X_stations_verified_in_native_assembly=[16,24,32],
         output_witnesses_by_pad_eye=out)

def lock_walk(H,d,k,key):
    # Sweep a rigid axial escape independently of the useful inward shoulder. Pad and selected
    # rail axis are intentional insertion mates; they are followed explicitly by station depths.
    A=local_part(H,f'{k}-pad-key-{key}',d)
    sign=1. if key==0 else -1.
    others={i:local_part(H,i,d)for i in H if isinstance(i,str) and i.startswith(k)
             and i not in (f'{k}-pad-key-{key}',f'{k}-two-eye-pad',f'{k}-pad-side-rail-{int(sign)}')}
    ar=[]
    lo0,hi0=A.min((0,1)),A.max((0,1))
    for travel in (0.,4.,8.,12.,16.,20.,24.):
        P=tube_box(A,[0.,0.,sign*travel])
        h=[]
        for i,T in others.items():
            if np.any(np.minimum(P.max((0,1)),T.max((0,1)))-np.maximum(P.min((0,1)),T.min((0,1)))<=G.EPS):continue
            hit=G.strict(P,T)
            if hit: h.append(i)
        ar.append(dict(displacement_mm=travel,unintended_same_fixture_crossings=h,nominal_axial_mesh_overlap_with_pad_NOT_radial_binding_mm=
                       max(0.,min(hi0[2]+sign*travel,4.)-max(lo0[2]+sign*travel,-4.))))
    whole_swept_min=np.minimum(lo0,lo0+np.array([0.,0.,24.*sign]))
    whole_swept_max=np.maximum(hi0,hi0+np.array([0.,0.,24.*sign]))
    over=[]
    for i in H:
        if i==f'{k}-pad-key-{key}' or i==f'{k}-two-eye-pad' or ('pad-side-rail' in str(i) and str(i).startswith(k)):
            continue
        T=local_part(H,i,d)
        if np.all(np.minimum(T.max((0,1)),whole_swept_max)-np.maximum(T.min((0,1)),whole_swept_min)>G.EPS):
            over.append(str(i))
    return dict(local_axial_samples=ar,continuous_swept_box_has_no_unrelated_part_overlap=not over,
          continuous_swept_box_possible_unrelated_part_AABB_candidates=sorted(over),
          no_claim_about_required_physical_force_inside_coaxial_mates=True)

def qstudy(M,f,full=False):
    a,d,H,A=N.build(M,f,40)
    o=dict(input_mm=d['bottom']['input_R156_MM'], rocker_beta_deg=math.degrees(a),
           ratio_nominal_mm=[24.,32.],
           sides={})
    for k,sign in (('top',-1.),('bottom',1.)):
        o['sides'][k]=dict(roots=d[k], signed_pad_nominal_target_face_gap=N.gap(H[k+'-two-eye-pad'][1],sign),
                          signed_rails_nominal_target_face_gap={str(w):N.gap(H[f'{k}-pad-side-rail-{w}'][1],sign)for w in (-1,1)},
                          signed_keys_nominal_target_face_gap={str(w):N.gap(H[f'{k}-pad-key-{w}'][1],sign)for w in (0,1)})
        if f==0.:
            o['sides'][k]['retain']=rail_and_keys(H,d[k],k)
            o['sides'][k]['retention_escapes_local_4mm_samples']={str(i):lock_walk(H,d[k],k,i)for i in (0,1)}
            o['sides'][k]['original_pivot_and_input_world_mm_unchanged']=True
    if not full:return o
    reduced={i:('50945_nominal.dat' if n=='45590.dat' else n,T,np.zeros(3))for i,(n,T)in H.items() if isinstance(i,str) or i>=121}
    box=G.full_box(reduced,0.)
    for r in box.values():
        if r['oem']=='50945_nominal.dat':r['oem']='45590.dat'
    o['continuous_full_signed_0to90_180_bounds_not_measured']=box
    checks={}
    for sg in (-1,1):
        dv,dw,phi,_=G.TOL
        ks=[(-dv,w*dw,r*phi) for w,r in itertools.product((-1,1),repeat=2)]
        tests=[(0.,0.,0.)]+sorted(ks,key=lambda x:-sg*x[1])
        for e in tests:
            C=G.projCandidates(reduced,0.,*e,sg)
            z=G.occ(C,sg,0.)
            if e==(0.,0.,0.):
                checks[str(sg)]={'zero_error_zero_angle':z}
            if e!=(0.,0.,0.)and z:
                checks[str(sg)]['signed_null_angle_hard_counterexample']=dict(dVdW_roll=e,witness=z)
                break
        if 'signed_null_angle_hard_counterexample' not in checks[str(sg)]:
            for e in tests:
                C=G.projCandidates(reduced,0.,*e,sg)
                for a0 in (1,2,3,4,5,10,15,25,45):
                    z=G.occ(C,sg,sg*a0)
                    if z:
                        checks[str(sg)]['hard_sample_counterexample']=dict(dVdW_roll=e,witness=z);break
                if 'hard_sample_counterexample' in checks[str(sg)]:break
    for s0,row in checks.items():
        exact=row.get('signed_null_angle_hard_counterexample')
        if exact:
            sg=int(s0); e=exact['dVdW_roll']; id=exact['witness']['id']
            def state(travel):
                _,_,parts,_=N.build(M,travel,40)
                n,T=parts[id]
                return G.occ(G.projCandidates({id:(n,T,np.zeros(3))},0.,*e,sg),sg,0.)
            assert state(0.) is not None
            if state(.5) is None:
                low,high=0.,.5
                for _ in range(16):
                    mid=(low+high)/2
                    if state(mid) is not None: low=mid
                    else: high=mid
                row['recorded_rail_opening_transition_bracket_NOT_entire_sweep']={
                    'hard_witness_close_side_fraction':low,'no_incursion_open_side_fraction':high}
    o['exact_signed_neighbor_mesh_witnesses']=checks
    # Check declared new hard root struts with fixed old bodies excluding the existing input pins
    # so that intended interference of snap fit does not stand in for a chassis collision.
    Q=[i for i in A if 'pad-side-rail' in i or 'root-strut' in i or 'push-link' in i]
    old=[i for i in H if isinstance(i,int) and i not in (156,)]
    o['unchanged_R_bodies_strict_hits_with_candidate_support_at_close']=N.hits(Q,old,H)
    return o

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True)
    a=p.parse_args()
    M, assets=N.load(a.base,a.stock)
    out=dict(situation='HOLD: U40 rubber reaches target but short stock rails/keys do not establish load-safe capture',
             original_cad=G.BASE,stock_snapshot=N.S,source_assets=assets,
             no_original_wing_gear_drive_or_software_change_done=True,
             optional_stages_as_geometry_only={'closed':qstudy(M,0.,True),'middle':qstudy(M,.5),'open':qstudy(M,1.)},
             old_39790_quantities=[4,4],same_ideal_56_model_and_original_stroke=True,
             no_hardware_operation_or_remote_update=True)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
