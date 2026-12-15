#!/usr/bin/env python3
"""Freeze strip-centre and axial faces as separate evidence, no assembly claims."""
import json,math
from pathlib import Path
P=Path(__file__).resolve().parent
p=json.loads((P/'center-drive-original-bearing-and-choke.json').read_text())
rings=p['ring_and_shell_standing_clearances'];axes=p['all_actual_center_solid_protected_slabs'];h=p['native_thrust_material_column_probe_not_load_acceptance']
assert rings['rotating-ring']['certified_empty_radial_prism_to_mm']==12.0
assert rings['fixed-ring']['certified_empty_radial_prism_to_mm']==12.0
for slot in ('-116,-108','-83,-76','-34,-27'):
 assert math.isclose(axes[slot][0]['radial_solid_distance_mm'],2.3539048433771)
assert axes['-60,-52'][0]['radial_solid_distance_mm']==4
assert axes['-48,-42'][0]['radial_solid_distance_mm']==4
assert len(p['existing_rotor_ring_ports_occupied_by_original_pins_mm'])==4
assert len(h)==3
for v in h.values():
 z=v['separate_sampled_candidate_shoulder_pairs']
 assert v['closed_ray_witnesses']['pairs_with_both']==144
 assert math.isclose(z['down']['axial_gap_mm'],.4)
 assert z['up']['axial_gap_mm']==0
assert not p['physicalAcceptance'] and not p['automaticPoweredRelease']
for k,o in (('protected-slabs',dict(individual_ring_empty_bores=rings,original_parts_and_axial_ranges=p['original_named_center_members'],original_hard_local_slabs=axes,populated_ring_ports=p['existing_rotor_ring_ports_occupied_by_original_pins_mm'])),
            ('native-opposed-thrust-faces',dict(one_side_of_each_ring_still_original=True,three_parked_positions_only=h,no_full_angle_or_load_proof=True))):
 (P/f'center-drive-{k}-separate-evidence.json').write_text(json.dumps(dict(physicalAcceptance=False,automaticPoweredRelease=False,**o),indent=2)+'\n')
print('Original bed/empty bore distinction and opposed faces in three static poses confirmed; no actionable assembly result.')
