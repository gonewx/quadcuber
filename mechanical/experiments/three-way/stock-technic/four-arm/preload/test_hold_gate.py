import unittest
import hold_gate as g
def row():
    # Arbitrary unit-check numbers; not a LEGO or physical acceptance record.
    q=dict(mass_kg=.1,weight_fraction_L=.5,lever_L_mm=28,lever_R_mm=28,torque_demand_Nmm=5.,allow_rotation_deg=2,
      normal_L_min_N=4,normal_R_min_N=4,normal_L_max_N=5,normal_R_max_N=5,normal_min_required_N=1.,normal_max_allowed_N=6,
      mu_L_dry=.6,mu_R_dry=.6,kt_L_N_per_mm=2.,kt_R_N_per_mm=2.,shaft_and_frame_one_direction_play_deg=.2,
      shaft_and_frame_rotation_under_this_torque_deg=.3,hard_stop_margin_after_load_mm=1.)
    return {k:dict(value=v,source='MEASURED',measurement_id='UNIT_TEST_ONLY') for k,v in q.items()}
class PreloadGate(unittest.TestCase):
    def test_empty_has_all_signed_holds(self):
        r=g.gate({'rows':[]});self.assertEqual(r['state'],'HOLD');self.assertEqual(len(r['conditions']),10)
    def test_math_only_oh(self):
        self.assertEqual(g.examine(row())['state'],'PASS_THIS_MEASURED_COUPON_ONLY')
    def test_min_versus_max_is_independent(self):
        r=row();r['normal_L_max_N']['value']=7.;self.assertEqual(g.examine(r)['why'],'STOP_EXCESS_PRELOAD')
        r=row();r['normal_R_min_N']['value']=0.;self.assertEqual(g.examine(r)['why'],'STOP_CENTER_OR_SINGLE_PAD_LOSS')
    def test_high_shear_and_play(self):
        r=row();r['torque_demand_Nmm']['value']=500.;self.assertEqual(g.examine(r)['why'],'STOP_TORQUE_SLIP')
        r=row();r['shaft_and_frame_one_direction_play_deg']['value']=6.;self.assertEqual(g.examine(r)['why'],'STOP_COMPLIANCE_ANGLE')
    def test_assumed_never_releases(self):
        r=row();r['mu_R_dry']['source']='ASSUMED';self.assertEqual(g.examine(r)['why'],'STOP_FORCE_WINDOW_UNMEASURED')
if __name__=='__main__':unittest.main()
