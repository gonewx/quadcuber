import copy
import json
import math
from pathlib import Path
import unittest

import stack_model as m

HERE = Path(__file__).resolve().parent


class SignedBudgetTests(unittest.TestCase):
    def test_trig_extremum_is_not_limited_to_action_endpoints(self):
        lo, hi = m.trig_extrema(1, math.sqrt(3), (20, 40))
        self.assertAlmostEqual(hi[0], 2)
        self.assertAlmostEqual(hi[1], 30)
        self.assertAlmostEqual(lo[0], 2 * math.cos(math.radians(10)))

    def test_nominal_hand_calculation_and_directional_imbalance(self):
        data = json.loads((HERE / 'stack_demo.json').read_text())
        report = m.evaluate(data)
        cases = {r['id']:r for r in report['cases']}
        def gap(case, side):
            return cases[case]['materials']['hard'][side]['min_mm']
        self.assertAlmostEqual(gap('nominal', 'positive'), 56/6 - 8, places=4)
        self.assertAlmostEqual(gap('old_bias_0p5_roll_1', 'positive'), 0.24122, places=3)
        self.assertAlmostEqual(gap('old_bias_0p5_roll_2', 'positive'), -0.34837, places=3)
        self.assertGreater(gap('old_bias_0p5_roll_2','negative'), 0)
        self.assertGreater(gap('narrow_goal_same_error', 'positive'), 0.8)
        self.assertFalse(report['physical_acceptance'])

    def test_template_never_passes_even_if_one_axis_is_unfilled(self):
        data=json.loads((HERE/'stack_input_template.json').read_text())
        report=m.evaluate(data)
        self.assertEqual(report['status'],'HOLD_MISSING_INPUTS')
        self.assertTrue(report['cases'][0]['missing'])
        self.assertIn('envelopes.hard.hard_fork_near_side.z_mm', report['cases'][0]['missing'])
        self.assertIn('actual_R_support_with_F_turn.rubber_extra_radial_mm', report['cases'][0]['missing'])
        self.assertEqual(report['cases'][0]['materials'],{})
        self.assertFalse(report['physical_acceptance'])

    def test_overlap_of_combined_and_breakout_is_rejected(self):
        data=json.loads((HERE/'stack_demo.json').read_text())
        data['cases']=copy.deepcopy(data['cases'][:1])
        data['cases'][0]['head_shift_mm']['z']={
          'measured_total':{'range':[0,0],'evidence':'MEASURED','ref':'bench','covers':['seat','frame']},
          'frame':{'range':[0,0],'evidence':'MEASURED','ref':'bench','covers':['frame']}}
        with self.assertRaisesRegex(ValueError,'重复'):
            m.evaluate(data)

    def test_radially_disjoint_box_does_not_spend_axial_budget(self):
        data=json.loads((HERE/'stack_demo.json').read_text())
        data['cases']=data['cases'][:1]
        x=data['envelopes']['baseline']['hard'][0]['x_mm']
        x['range']=[42,45]
        res=m.evaluate(data)['cases'][0]['materials']['hard']['positive']
        self.assertEqual(res['status'],'RADIAL_EXCLUDED')
        self.assertIsNone(res['min_mm'])

    def test_signed_worst_sum_does_not_use_RSS(self):
        terms={n:{'range':[-.1,.4],'evidence':'ASSUMED','ref':'controlled experiment','covers':[n]}
               for n in ['seat','frame','jaw']}
        data=json.loads((HERE/'stack_demo.json').read_text())
        data['cases']=data['cases'][:1]
        data['cases'][0]['head_shift_mm']['z']=terms
        r=m.evaluate(data)['cases'][0]
        self.assertEqual(r['totals']['head_shift_mm']['z'],[-.3,1.2])
        self.assertAlmostEqual(r['materials']['hard']['positive']['min_mm'],56/6 - 8 - 1.2,places=4)
        self.assertAlmostEqual(r['materials']['hard']['negative']['min_mm'],56/6 - 8 - .3,places=4)


if __name__=='__main__':
    unittest.main()
