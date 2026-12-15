#!/usr/bin/env python3
import json, math
from pathlib import Path
from bottom_D_external_geometry import overlap
P=Path(__file__).resolve().parent
load=lambda n:json.loads((P/n).read_text())
a=load('600-D-low-axial-stop-native-precheck.json')
assert a['model_SHA']=='b02261da3c4a692feac8583e2d0aa5838958e2e1'
v=a['local_candidates']
r=v['32209/-1/-44.8'];assert r['bare_axle_path_strict_records']==0
assert r['gear_after_shaft_path_strict_records']==112 and r['gear_after_shaft_first_interference']['pairs'][0][0]=='vertical-1-top-arm-4'
assert math.isclose(r['axis_full_sided_stock_key_upper_in_gear_ideal_veto_if_less_mm'],7.2)
assert math.isclose(r['axis_full_sided_stock_key_lower_in_hub_envelope_only_mm'],19.)
assert math.isclose(overlap(v['59426/-1/-44.8']['native_collar_interval_Y_mm'],[-52,-44]),.2)
assert v['99008/-1/-44.2']['native_lower_rotor_key_mesh_cross'] is None
assert v['99008/-1/-44.8']['native_lower_rotor_key_mesh_cross']
p=load('600-D-32449-local-shoulder-chamber.json')
assert len(p['lower_and_upper_trial_wall_stations'])==16
for k,t in p['lower_and_upper_trial_wall_stations'].items():
 assert len(t['strict_remainder'])==(0 if k.startswith('bridge_X') else 2)
for z in p['actual_native_wall_axle_local_checks'].values():
 assert z['fixed_unanchored_sheet_phase_probe']==73
for t in (a,p):assert not t['physicalAcceptance'] and not t['poweredRelease']
assert not a['positiveTwoSidedRetention'] and not p['doublePositiveRetentionProven']
print('native geometry assertions passed; no physical acceptance or double stop')
