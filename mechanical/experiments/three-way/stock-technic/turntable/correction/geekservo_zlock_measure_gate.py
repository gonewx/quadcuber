#!/usr/bin/env python3
"""Record-only gate; an accepted dimensional packet can only enter unpowered inspection."""
import math
def num(v):return type(v) in (float,int) and math.isfinite(v)
def ready(x):
    if not isinstance(x,dict) or x.get('source')!='measured_on_same_unpowered_unit':
        return False, 'drawing or catalog nominal is not a measured unit'
    if not isinstance(x.get('exact_motor_marking'),str) or not x['exact_motor_marking'].strip():
        return False, 'unit markings or manufacturing trace absent'
    M=('rear_stop','front_stop','rear_measured_lug','front_measured_lug','seat_Z_combined_uncertainty',
       'measured_joiner_engagement','required_joiner_engagement_from_independent_bench','measured_forward_headroom',
       'joiner_axial_combined_uncertainty')
    if not all(num(x.get(k)) for k in M):
        return False, 'one or more axial dimensions, bench limits or uncertainties unknown'
    t=x['seat_Z_combined_uncertainty'];u=x['joiner_axial_combined_uncertainty']
    if min(t,u)<0 or min(x[k] for k in M[-4:-1]) <=0:
        return False, 'invalid physical limit or uncertainty'
    if not x['rear_stop']<x['rear_measured_lug']<x['front_measured_lug']<x['front_stop']:
        return False, 'lug overhang invalid or physically jammed'
    a=x['rear_measured_lug']-x['rear_stop'];b=x['front_stop']-x['front_measured_lug']
    if min(a,b)<=t:
        return False, 'no measured clearance after uncertainty'
    measured=x['measured_joiner_engagement']-(a+t+u)
    head=x['measured_forward_headroom']-(b+t+u)
    if measured<x['required_joiner_engagement_from_independent_bench']:
        return False, 'rear lock does not preserve measured minimum join engagement'
    if head<=0:
        return False,'forward hard stop permits bottoming the shaft before ear support'
    for key in ('measured_rear_two_distinct_solid_bearing_patches',
                'measured_front_two_distinct_solid_bearing_patches',
                'unpowered_signed_pull_hard_lock_record',
                'cable_exit_clear_during_install_and_removal',
                'cable_bend_clear_entire_operating_arc',
                'confirmed_rear_gate_user_removable'):
        if x.get(key) is not True: return False,key+' not demonstrated'
    return True,'record may be reviewed for guarded unpowered fit; automatic and powered release always false'
if __name__=='__main__':
    import unittest
    class Negatives(unittest.TestCase):
        def setUp(self):
            self.s={'source':'measured_on_same_unpowered_unit','exact_motor_marking':'synthetic-test-only',
            'rear_stop':-112.0,'front_stop':-100.0,'rear_measured_lug':-111.1,'front_measured_lug':-101.6,
            'seat_Z_combined_uncertainty':.10,'measured_joiner_engagement':5.6,
            'required_joiner_engagement_from_independent_bench':4.0,'measured_forward_headroom':2.,
            'joiner_axial_combined_uncertainty':.10,'measured_rear_two_distinct_solid_bearing_patches':True,
            'measured_front_two_distinct_solid_bearing_patches':True,'unpowered_signed_pull_hard_lock_record':True,
            'cable_exit_clear_during_install_and_removal':True,'cable_bend_clear_entire_operating_arc':True,
            'confirmed_rear_gate_user_removable':True}
        def test_synthetic_valid_review_only(self):
            self.assertTrue(ready(self.s)[0]);self.assertIn('always false',ready(self.s)[1])
        def test_factory_only(self):
            self.s['source']='drawing';self.assertFalse(ready(self.s)[0])
        def test_empty(self):
            self.assertFalse(ready({})[0])
        def test_ear_may_bind(self):
            self.s['rear_measured_lug']=-111.95;self.assertFalse(ready(self.s)[0])
        def test_shaft_may_undock(self):
            self.s['measured_joiner_engagement']=3.8;self.assertFalse(ready(self.s)[0])
        def test_shaft_may_bottom(self):
            self.s['measured_forward_headroom']=1.5;self.assertFalse(ready(self.s)[0])
        def test_unknown_cable(self):
            self.s['cable_bend_clear_entire_operating_arc']=False;self.assertFalse(ready(self.s)[0])
        def test_near_one_ear_only(self):
            self.s['measured_rear_two_distinct_solid_bearing_patches']=False;self.assertFalse(ready(self.s)[0])
    unittest.main()
