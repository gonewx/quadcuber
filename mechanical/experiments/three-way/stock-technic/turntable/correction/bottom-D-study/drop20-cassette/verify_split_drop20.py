#!/usr/bin/env python3
"""Split one OEM geometry rejection without relabeling it an assembled cage."""
import json
from pathlib import Path
P=Path(__file__).resolve().parent
v=json.loads((P/'cassette-drop20-native-necessary-window.json').read_text())
w=v['static_parked_nonstrain_cross'];n=v['actual_trial_OEM_closed_cage_sections_only'];a=v['cup_radial_suspension_not_implemented']
assert v['delta_Y_mm']==-20 and not v['closure_mount_built_or_strength_proven']
assert [len(w[k]) for k in ('rotating-ring','fixed-ring','pinion-20')]==[13,7,2]
assert w['rotating-ring']['ring-bearer--8--56']['point']==[12.8,-59.6,-11.9205]
assert all(n['results'][k] for k in ('actual_64179_closed_frame_seed','lower_43857_hard_face_seed','upper_43857_hard_face_seed'))
assert n['results']['lower_43857_hard_face_seed']['fix-underpan-right-0']['point']==[38.8627,-112.0,-2.0711]
assert w['pinion-20']['EV3-table-native-rotor']['point']==[43.4612,-68.0,8.5366]
assert a['native_cup_other_parts']==23 and a['vertical_plane_gap_mm']==12.0
assert not v['physicalAcceptance'] and not v['automaticPoweredRelease']
def out(tag,d):
 (P/f'drop20-{tag}-separate-evidence.json').write_text(json.dumps(dict(
  scope='Extracted read-only genuine geometry from unchanged b02261d original trial. No assembly or release.',**d),
     ensure_ascii=False,indent=2)+'\n')
out('cup',dict(moved_upper_ring=v['moving_stock_ring'],original_cup_still_suspended_only_numerically=a,
    bearing_response={k:d for k,d in w['rotating-ring'].items() if k.startswith(('ring-bearer','ring-pin'))},
    conclusion='Both existing bearing beam walls and all four structural pins overlap the moved top. The unmoved cup and lowered bearing are physically disconnected in this trial. Stock extension not drawn and remains a redesign requirement.'))
out('rotor',dict(gear_and_true_output=w['pinion-20'],ring_and_true_output=w['rotating-ring']['EV3-table-native-rotor'],
    actual_shell_nominated_frame=n['results']['actual_64179_closed_frame_seed'],
    conclusion='Real molded EV3 rotor modeled separately from intact static shell. Moving pinion and existing single shaft fail. Shell overlaps genuine 64179 trial frame; new turntable motor module must be supported independently.'))
out('bed',dict(moved_lower_ring=v['fixed_stock_ring'],all_legacy_support_crosses=w['fixed-ring'],actual_cap_against_old_bed=n['results']['lower_43857_hard_face_seed'],
    own_end_web_probe_excluding_legacy_direct_shaft=n['independent_actual_3706_only_at_Y_minus80_end_probe'],
    conclusion='Original bottom cradle force path remains. Even if isolated cap webs have positive end-body intersections, the enclosing frame cannot fit the retained 32278 bed as placed. A new integrated support branch is required.'))
print('Fixed first obstruction and cup, rotor, bed evidence from a single source validated.')
