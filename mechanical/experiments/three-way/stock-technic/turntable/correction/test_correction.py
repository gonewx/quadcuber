"""Acceptance gates for local correction, not physical assembly certification."""
import os,sys
from pathlib import Path
import unittest
ROOT=Path(os.environ.get('QC_FROZEN','/tmp/qc-stock-base')).resolve()
sys.path.insert(0,str(ROOT/'mechanical/experiments/three-way/turntable'))
import audit_contact_pairs as ac
import numpy as np

class LocalCorrection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).with_name('correction.json')
        cls.changed=path.exists()
        if cls.changed:
            import json
            data=json.loads(path.read_text())
            cls.nodes={n['id']:n for n in data['parts']}
            cls.notes=data
        else:
            cls.nodes=ac.N
            cls.notes={}

    def vertex(self,part,mesh=None):
        n=self.nodes[part]
        return ac.mesh(n,ac.tris(mesh or n['meshId'])@ac.c.a.CV,{},{})

    def test_original_gear_mesh_center_and_no_main_axis_shift(self):
        p=self.nodes['motor-table']['position']
        q=self.nodes['motor-table']['quaternion']
        self.assertEqual((p[0],p[2]),(40,0))
        self.assertAlmostEqual(1.,abs(np.array(ac.d.mat(q))[1,0]))
        self.assertEqual(self.nodes['fixed-ring']['position'],[0,-48,0])
        self.assertEqual(self.nodes['pinion-20']['position'],[0,0,0])

    def test_turntable_drives_are_two_EV3_and_existing_servo(self):
        self.assertEqual(2,sum(n.get('partId')=='95658' for n in self.nodes.values()))
        self.assertEqual(1,sum(n.get('partId')=='geekservo' for n in self.nodes.values()))

    def test_ring_bearers_have_positive_case_clearance(self):
        A=self.vertex('motor-table','99550c01.dat').reshape(-1,3)
        for key in ('ring-bearer--8--56','ring-bearer-8--56'):
            B=self.vertex(key).reshape(-1,3)
            self.assertGreater(B.min(0)[1]-A.max(0)[1],0,key)

    def test_two_non_collinear_motor_lug_load_paths_are_recorded(self):
        paths=self.notes.get('motor_load_paths',[])
        self.assertEqual(len(paths),2)
        self.assertNotEqual(paths[0]['lug_center_mm'],paths[1]['lug_center_mm'])
        for path in paths:
            self.assertEqual(len(path['stock_rows']),3)
            for n in path['stock_rows']:
                self.assertIn(n,self.nodes)

    def test_no_nonmating_strict_case_or_new_structural_crossing(self):
        result=self.notes['case_audit']
        self.assertEqual(result['motor_witness_fixed'],{})
        self.assertEqual(result['new_structural_hard_crossings'],{})
        self.assertSetEqual(set(result['expected_mount_pin_surfaces']),{'fix-motor-pin-16','fix-motor-pin-32'})
        self.assertEqual(len(result['restored_or_bypassed']),6)

    def test_dual_bolt_paths_use_true_8mm_stacking_and_four_positions(self):
        for z in (16,32):
            rows=[('fix-motor-pin',16,-76),('fix-arm',0,-72),('fix-arm-spine-pin',-16,-68)]
            for prefix,x,y in rows:
                self.assertEqual(self.nodes[f'{prefix}-{z}']['position'],[x,y,z])
        self.assertEqual(self.nodes['fix-motor-spine']['position'],[-16,-64,24])
        for z in (0,48):
            self.assertEqual(self.nodes[f'fix-spine-return-pin-{z}']['position'],[-16,-72,z])

    def test_continuous_case_clearance_is_not_a_boolean_waiver(self):
        import json
        path=Path(__file__).with_name('motor-motion-proof.json')
        q=json.loads(path.read_text())
        self.assertGreater(q['worst_moving_proof_gap_mm'][0],5.)
        self.assertEqual(q['worst_yaw_proof_gap_mm'][0],8.)
        self.assertFalse(q['physicalAcceptance'])

if __name__ == '__main__':
    unittest.main()
