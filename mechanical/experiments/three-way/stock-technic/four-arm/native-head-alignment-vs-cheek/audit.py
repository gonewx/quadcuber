#!/usr/bin/env python3
"""A/B same native CAD input: correct rigid pose vs move one authentic radial cheek."""
import argparse
import itertools
import json
from pathlib import Path
import numpy as np
import geometry as G
import reference as R

def actual_roots_and_lost_bearing(P,A,k,axle,hand):
    q=P[k]
    B=A[k][1]-8*q.rot[:,2]
    wheel=P[axle].pos*.4
    p=q.pos*.4
    long=q.rot[:,2]
    planned_roots=np.array([P[axle-1].pos*.4,P[axle-4].pos*.4])
    planned_roots[:,2]=p[2]
    before=np.array([p+long*s*.4 for s in (-10.,-30.)])
    after=np.array([p-long*8.+long*s*.4 for s in (10.,-10.)])
    assert np.allclose(before,planned_roots) and np.allclose(after,planned_roots)
    project=(B-wheel)@(-long)
    shellmin=float(project.min())
    stock_axis=(A[axle][1]-wheel)@(-long)
    actual_shaft_to_moved_shell_projected_min=shellmin-float(stock_axis.max())
    assert shellmin>4.39 and actual_shaft_to_moved_shell_projected_min>1.9
    return dict(real_cheek_32449_ID=k,nominal_seed_wheel_axis_part=axle,
      two_same_original_rear_W_centres_by_native_holes_mm=before.tolist(),
      after_mm=after.tolist(), original_hole_kinds=['round','cross'],
      moved_hole_kinds=['round','round'],
      original_wheel_axis_centre_mm=wheel.tolist(),
      after_front_real_hard_contains_no_radial_bearing_at_original_wheel_position=True,
      nearest_cheek_wall_projection_to_true_wheel_axis_MM=shellmin,
      conservative_section_bound_between_moved_shell_and_actual_shaft_MM=actual_shaft_to_moved_shell_projected_min)

def tooth_case(M,arm):
    hand=1 if arm=='R' else -1
    q={i:p for i,p in enumerate(M.state_parts({arm:(0.,0.)}),1) if p.arm==arm}
    P={i:p for i,p in q.items()if p.head}
    O=q[115 if hand>0 else 282].pos*.4
    A={i:(p.name,M.world(p),np.zeros(3))for i,p in P.items()}
    assert len(A)==73
    final={}
    for side in (-1,1):
        def rigid(T):
            return (T-O)@R.rz(-hand*.21).T@G.rU(side*2.).T+O+[0.,.12,side*1.25]
        X={i:(n,rigid(T),aux)for i,(n,T,aux) in A.items()}
        Z={i:(n,rigid(A[i][1]-8.*P[i].rot[:,2]),aux)for i,(n,T,aux) in X.items() if n=='32449.dat'}
        hard=lambda D:{i:z for i,z in D.items()if z[0]!='50945_nominal.dat'}
        ph=hand*10.*(-side)
        raw=G.occ(G.projCandidates(hard(X),0.,0.,0.,0.,side),side,ph)
        if not raw:
            ph=-ph;raw=G.occ(G.projCandidates(hard(X),0.,0.,0.,0.,side),side,ph)
        assert raw and raw['part']=='32449.dat'
        summary={}
        for i in sorted(Z):
            H=X|{i:Z[i]}
            B=R.fixed_bounds(hard(H))
            same=all(np.array_equal(A[j][1],M.world(P[j])) or j==i for j in A if A[j][0]=='50945_nominal.dat')
            assert same and all(np.array_equal(H[j][1],X[j][1])for j in X if j!=i)
            summary[str(i)]=dict(box_fixed_case_both_signed_adjacent_layers= B, all_angle_sufficient_hard_separation=all(z['sufficient_lower_bound_mm']>0 for z in B.values()))
        wins=[int(i) for i,z in summary.items()if z['all_angle_sufficient_hard_separation']]
        assert len(wins)==1 and wins[0]==raw['id']
        k=wins[0]
        roots=actual_roots_and_lost_bearing(P,A,k,143 if hand>0 else 310,hand)
        f=summary[str(k)]['box_fixed_case_both_signed_adjacent_layers']
        assert f[f'{side}:hard']['oem']=='32062.dat'
        def tires(B):
            return {str(i):R.faced(T,hand,int(np.sign(T[...,1].mean())))for i,(n,T,_) in B.items() if n=='50945_nominal.dat'}
        old_g=tires(X)
        assert old_g==tires(X|{k:Z[k]})
        ref=tires(A)
        final[str(side)]=dict(same_original_closed_motion_jaw_coordinate=True,
            given_world_dV_dW_rollU_pitchW=[.12,side*1.25,side*2.,-hand*.21],
            fixed_fixture_original_baseline_near_neighbor_hard_hit=raw,
            moved_each_original_stock_cheek_8mm_screen_cases=summary,
            one_chosen_which_W_casting_swapped_and_false_installation=roots,
            identical_true_rubber_gap_both_original_and_only_hard_cheek_change=old_g,
            hypothetically_corrected_4_parameter_rigid_pose_not_a_calibration_command=dict(
                 own_layer_material_crown_faces=ref,
                 stationary_full_neighbor_signed_90_or_180_hard_geometry_bounds=R.fixed_bounds(hard(A))))
    n=143 if hand>0 else 310
    ids=[z['one_chosen_which_W_casting_swapped_and_false_installation']['real_cheek_32449_ID']for z in final.values()]
    assert len(set(ids))==2
    return dict(sides=final, if_combine_both_signed_hard_clearance_changes_loses_both_radial_supports_of_same_wheel_axis_ID=n,
          affected_lower_wheel_32449_IDs=ids,old_wheel_requires_two_independently_witnessed_radial_supports_for_this_tiny_fixture_not_claimed_achieved=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',required=True,type=Path)
    z=p.parse_args()
    M=G.load(z.base)
    result=dict(status='HOLD geometrical collision subtraction is not a loaded shaft or assembly',
       native_original=G.BASE,candidate_part_32449_raw_original_only=True,
       target_ideal_56_stress_examples_are_not_measured_tolerances_no_device=True,
       no_external_assets_no_variant_sources_from_disallowed_project=True,
       geometry_selected_cases={name:tooth_case(M,name)for name in ['R','L']})
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
