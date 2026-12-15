import copy
import json
import math
from pathlib import Path
import unittest

import three_budget as m
ROOT = Path(__file__).parent


class GripBudget(unittest.TestCase):
    def test_gravity_and_both_torques_are_not_independent_passes(self):
        data=json.loads((ROOT/'three_budget_demo.json').read_text())
        res=m.evaluate(data)
        cases={r['id']:r for r in res['cases']}
        cw=cases['layer_driver_CW']['contacts'][0]
        self.assertAlmostEqual(cw['weight_demand_N'], 0.75)
        self.assertAlmostEqual(cw['turn_tangent_demand_N'], 0.75*0.15/0.028)
        self.assertAlmostEqual(cw['normal_needed_N'], (0.75+0.75*0.15/0.028)/0.55,places=5)
        self.assertNotEqual(res['status'],'PHYSICAL_PASS')

    def test_unknown_inputs_fail_closed_and_missing_contact_cannot_continue(self):
        data=json.loads((ROOT/'three_budget_input.json').read_text())
        res=m.evaluate(data)
        self.assertEqual(res['status'],'HOLD_MISSING_INPUT')
        self.assertTrue(res['cases'][0]['missing'])
        demo=json.loads((ROOT/'three_budget_demo.json').read_text())
        bad=copy.deepcopy(demo['cases'][0])
        bad['contacts'][0]['in_contact']['state']='no'
        demo['cases']=[bad]
        self.assertEqual(m.evaluate(demo)['status'],'HOLD_CONTACT_LOST')

    def test_shares_must_cover_entire_load_in_each_direction(self):
        data=json.loads((ROOT/'three_budget_demo.json').read_text())
        data['cases']=data['cases'][:1]
        for p in data['cases'][0]['contacts']:
            p['torque_share']['range']=[0.2,0.3]
        with self.assertRaisesRegex(ValueError,'torque_share'):
            m.evaluate(data)

    def test_one_contact_over_limit_never_passes_with_other_contact_margin(self):
        data=json.loads((ROOT/'three_budget_demo.json').read_text())
        data['cases']=data['cases'][:1]
        data['cases'][0]['contacts'][0]['normal_N']['range']=[0.5,1.5]
        data['cases'][0]['contacts'][1]['normal_N']['range']=[10,11]
        self.assertEqual(m.evaluate(data)['status'],'HOLD_BUDGET_OVERLOAD')

    def test_hardware_width_and_tread_width_are_independent(self):
        data=json.loads((ROOT/'three_budget_demo.json').read_text())
        data['cases']=data['cases'][:1]
        data['cases'][0]['critical_tread_width_mm']['range']=[4.8,5.1]
        self.assertIn('tread_width',m.evaluate(data)['cases'][0]['issues'])

    def test_direct_reading_not_double_counted_with_inferred_flex(self):
        data=json.loads((ROOT/'three_budget_demo.json').read_text())
        data['cases']=data['cases'][:1]
        data['cases'][0]['flex']['direct_tip_displacement_mm']={
            'range':[0.05,.1],'evidence':'MEASURED','ref':'same mounted tip load direction already includes dynamic deflection'}
        with self.assertRaisesRegex(ValueError,'不可同时'):
            m.evaluate(data)


if __name__=='__main__':unittest.main()
