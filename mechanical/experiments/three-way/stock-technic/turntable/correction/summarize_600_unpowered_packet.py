#!/usr/bin/env python3
"""Freeze reported stock parts, CAD approvals and all unmeasured physical quantities."""
from collections import Counter
from pathlib import Path
import csv,hashlib,json
import screen_oem_preload_on_moving_carriers as old
from screen_572_driven_end_bayonets import build as drive
from build_572_four_point_preload_trial import lay,OUT,LDRAW_SHA,ASSET

def quantity(n):return Counter(j['partId'] for j in n.values() if j.get('meshId'))
def main():
    h=OUT.parent
    a,*_=old.model()
    b,*_=drive()
    c,*_=lay()
    n=quantity(a);p=quantity(b);q=quantity(c)
    fc=json.loads((OUT/'572-four-point-mixed-motion-proof.json').read_text())
    red=json.loads((h/'catch-n2'/'572-fixed-frame-catch-proof.json').read_text())
    assert set((sum(n.values()),sum(p.values()),sum(q.values())))=={572,576,600}
    assert hashlib.sha256(ASSET.read_bytes()).hexdigest()==LDRAW_SHA
    assert fc['native_instances']==600 and fc['mixed_592_native_poses']['sampled_poses']==592
    assert not fc['mixed_592_native_poses']['strict_nonmating_crossings']
    C={phase:len(v['strict_native_others']) for phase,v in red['actual_rigid_trajectory_tests'].items()}
    assert C=={'stowed_full_yaw':20,'deployed_held_flip':50,'deployed_release':16,'deployed_open_return':54},C
    with (OUT/'600-confirmed-stock-model-deltas.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stock_part_id','572_two_free_ends','576_twodrive_interfaces','600_all_four_neutral','600_minus_572'])
        w.writerows([k,n[k],p[k],q[k],q[k]-n[k]] for k in sorted(set(n)|set(p)|set(q)) if (n[k],p[k],q[k]).count(n[k])!=3)
    with (OUT/'600-full-native-instance-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part_id','qty']);w.writerows(sorted(q.items()))
    with (OUT/'600-measured-signed-bench.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['reading_phase','external_stock_entity','physical_channel_id','actual_direction','actual_preload_N','actual_inward_mm','position_U_mm','force_U_N','actual_restored_travel_mm','hard_stop_and_unpowered_retained','status'])
        for side,s0 in (('lower',-1),('upper',1)):
            for end in ('free','driven'):
                for phase in ('zero_force','individually_outward','both_rack_ends','adverse_inward','unload_and_verify_return','external_signed_reaction_clockwise','external_signed_reaction_counterclockwise','collar_loss_fault_unpowered'):
                    w.writerow([phase,side+'_'+end,'','+Y' if s0>0 else '−Y','','','','','','','not_measured'])
    capture={'stock_600_cad_only':True,'physicalAcceptance':False,'automaticPoweredRelease':False,
             'stock_asset_41677_provenance':{'sha256':LDRAW_SHA,'licence':'CC BY 4.0, Orion Pobursky',
                'official_raw':'https://library.ldraw.org/library/official/parts/41677.dat','official_part_record':'https://library.ldraw.org/parts/7991'},
             'frozen_subassembly_count':{'baseline_two_free_eyes':572,'drive_interface_only_for_fit':576,'four_true_neutral_mounts':600},
             'incidental_four_end_cad_geometry':{'mixed_rigid_sampled_pose_count':592,
               'native_new_unmated_intersections':0, 'independent_CAD_adjust_examples':len(fc['true_collar_axial_adverse_out_of_loop_geometry'])},
             'rejected_independent_fixed_catcher':{'native_collision_counts':C,
               'plain_vertical_probe_hits_not_caught':red['cases_of_static_projected_single_contact_only'],
               'plain_vertical_probe_trials':len(red['single_vertical_fall_probe_even_if_guard_rejected'])},
             'measurements_are_all_missing':['matching OEM unit and both actual ear shoulders','Z-axis retention in both directions and minimum axial engagement',
               'four separate actual positive restoring forces','all four adjuster/collar retention and actual stiffness','real independent airborne protected containment','three actuators measured operation']}
    (OUT/'600-unpowered-freeze-summary.json').write_text(json.dumps(capture,indent=2)+'\n')
    print(capture,flush=True)
if __name__=='__main__':main()
