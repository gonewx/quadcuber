#!/usr/bin/env python3
import json,pathlib
J=json.loads(pathlib.Path(__file__).with_name('outboard-moving-native.json').read_text())
assert J['stock_count']==50 and len(J['new_move_stock_only_16'])==16 and J['no_changes_to_fixed_34']
P=J['original_closed_nominal_mates_and_hard_contacts'];assert len(P)==16 and all(t['named_known_mate'] for t in P.values())
assert J['signed_D_45_closed_whole_mechanism_input']=={'-45':{},'45':{}} and J['global_minimum_y_closed_mm']==-4.
R=J['vertical_exit'];assert R['mounted34retained_all_parts_full_cube']==2
assert all(not z for z in R['whole_at_actual_full_withdrawal_signed_native_poses'].values())
q=[o['first_y_mm'] for o in R['first_mm_by_pair'].values() if not o['named_known_mate']]
assert q.count(40.25)==4 and q.count(41.0)==4 and min(q)==40.25
for key,J0 in J['signed_upper_layers_hypotheses'].items():
    A=[z for k,z in J0.items() if k.startswith('lip')]
    assert len(A)==2 and all(abs(x['angle_deg'])==.95 for x in A)
    for x in A:
        y=x['xyz_mm'][1]
        assert (4<y<4.1) if key[0]=='M' else (11.9<y<12)
assert all(z.get('0') and z.get('16.0') and '34.0' not in z for z in J['fixed_yaw_and_offset_no_pre_adjustment_false_positives'].values())
S=J['axial_truth_no_positive_shoulder_check_full_50'];assert len(S)==4
assert all(set(x)=={'1','-1'} and all(t['named_known_mate'] for vals in x.values() for t in vals.values()) for x in S.values())
print('OK: fixed34 unchanged, 16 OEM carrier, M and U separately signed, nominal full withdrawal and first collisions, ±Y unshouldered escape for all four')
