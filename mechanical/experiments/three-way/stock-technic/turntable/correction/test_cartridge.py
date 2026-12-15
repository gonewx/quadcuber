"""Regressions for true native stock-pad candidates; local geometry must not grant real operation."""
import json
import math
import unittest
from pathlib import Path
import numpy as np
import verify_cartridge as c

HERE=Path(__file__).resolve().parent

class StockCartridge(unittest.TestCase):
    def test_vertical_stock_inventory_and_nominal_existing_lower_layer_separation(self):
        nd,names,_=c.layout('vertical')
        count=sum(nd[k]['partId']=='59895' for k in names)
        self.assertEqual(count,4)
        self.assertEqual(len(names),38)
        for k in names:
            n=nd[k]
            if n['partId']!='59895':continue
            self.assertEqual(abs(n['position'][2]),12)
            # Freeze native orientation and verify the contact band, not a stand-in box.
            self.assertAlmostEqual(abs(np.asarray(c.b.d.mat(n['quaternion']))[1][2]),1.0)
            P=c.b.mv(n,nd).reshape(-1,3)
            low=P.min(0)[1]
            self.assertGreater(low-(-28/3),15.0)
            self.assertGreater(min(abs(P[:,0])),27.)
            self.assertLess(min(abs(P[:,0])),28.)

    def test_original_90_deg_cup_rejects_horizontal_candidates_but_not_vertical(self):
        ev=json.loads((HERE/'clamp-cartridge-proof.json').read_text())
        for k in ('snap','locked'):
            r=ev[k]['sweeps_against_frozen_cup_and_corrected_motor']['carry entire cube']
            self.assertGreater(len(r['native_crossings']),0)
        r=ev['vertical']['sweeps_against_frozen_cup_and_corrected_motor']['carry entire cube']
        self.assertEqual(r['native_crossings'],{})
        self.assertAlmostEqual(r['min_sample_AABB_mm'],.8)

    def test_continuous_case_and_cup_clearance_is_a_distinct_gate(self):
        ev=json.loads((HERE/'vertical-continuous-proof.json').read_text())
        self.assertEqual(len(ev['checks']),8)
        self.assertGreater(ev['checks']['held flip cup=90']['continuous_gap_lower_mm'],.62)
        self.assertTrue(all(v['continuous_gap_lower_mm']>0 for v in ev['checks'].values()))
        self.assertFalse(ev['physicalAcceptance'])

    def test_source_pairs_are_native_and_not_waved_through(self):
        ev=json.loads((HERE/'clamp-cartridge-proof.json').read_text())
        for k in ['locked','snap','vertical']:
            self.assertFalse(ev[k]['hard_stop_integrated'])
            self.assertFalse(ev[k]['rack_return_integrated'])
            self.assertFalse(ev[k]['physicalAcceptance'])
            self.assertEqual(ev[k]['native_local_unexpected_crossings'],{})
        nd,parts,_=c.layout('snap')
        self.assertEqual(sum(nd[k]['partId']=='3673' for k in parts),4)
        self.assertEqual(sum(nd[k]['partId']=='42610' for k in parts),4)

if __name__=='__main__':unittest.main()
