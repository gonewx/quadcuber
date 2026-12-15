"""Independent persisted readback of signed G24 R2 mechanical evidence."""
from collections import Counter
import csv,json
from pathlib import Path
import unittest
H=Path(__file__).resolve().parent
def read(n):return json.loads((H/n).read_text())

class G24Evidence(unittest.TestCase):
    def test_complete_signed_cycles_have_actual_two_pin_and_zero_states(self):
        j=read('s1-g24-r2-motion-ALL.json')
        self.assertTrue(j['no_release'])
        self.assertEqual('RLFB',''.join(j['phases']))
        nt=0
        for a,ph in j['phases'].items():
            self.assertEqual([90.,-90.,180.,-180.],[m['angle_deg'] for m in ph['angle_trials']])
            for t in ph['angle_trials']:
                self.assertIsNone(t['first_stop'])
                self.assertTrue(t['nominal_zero_and_redock_reached'])
                f=t['frames'];nt+=len(f)
                self.assertTrue(all(not p['strict_unmatched'] for p in f))
                self.assertEqual((16.,0.,[0.,0.]),tuple(f[-1][k] for k in ('slide_mm','phi_deg','handling_mm')))
                back=[a for a in f if a['stage']=='bare_empty_return_to_zero']
                self.assertTrue(all(r['slide_mm']==0. and r['handling_mm']==[None,None] for r in back))
                self.assertEqual((t['angle_deg'],0.),(back[0]['phi_deg'],back[-1]['phi_deg']))
                self.assertTrue(any(z['stage']=='remove_N_manual' and z['handling_mm']==[20.,0.] for z in f))
                self.assertTrue(any(z['stage']=='insert_P_manual' and z['handling_mm']==[None,0.] for z in f))
        self.assertEqual(1888,nt)
    def test_native_osculating_hard_faces_on_both_sides(self):
        d=read('s1-g24-r2-contact.json')
        self.assertFalse(d['release'])
        for a,site in d['arms'].items():
            for p in site:
                self.assertEqual([12.,12.],p['stationary_and_moving_seat_U_rear'])
                self.assertEqual([36.,36.],p['stationary_and_moving_seat_U_front'])
                self.assertAlmostEqual(9.919659,p['zero_stop_rear']['mesh_intersection_areas_sum_mm2'],places=5)
                self.assertAlmostEqual(8.327367,p['final_stop_front']['mesh_intersection_areas_sum_mm2'],places=5)
                self.assertAlmostEqual(.8,p['rear_crown_V_clearance_mm'])
                self.assertGreater(p['axis_longitudinal_inner_collar']['faces']['largest_individual_patch_mm2'],0.)
                self.assertGreater(p['axis_longitudinal_forward_collar']['faces']['largest_individual_patch_mm2'],0.)
    def test_two_failed_paths_stay_frozen_and_final_key_samples_are_clear(self):
        by=read('s1-g24-screen.json')['variants']['third']['R']
        self.assertTrue(any('riser-pin-48-' in ' '.join(w['parts']) for w in by[0]['internal_unmatched']))
        r1=read('s1-g24-r1-inner.json')['variants']['inner-crown8']['R']
        self.assertTrue(any('lap-top' in ' '.join(w['parts']) for w in r1[0]['external_floor_legs']))
        r2=read('s1-g24-r2-splice.json')['variants']['inner-splice']['R']
        self.assertEqual(12,len(r2))
        for q in r2:
            self.assertEqual(([],[],[]),(q['external_floor_legs'],q['external_neighbor'],q['internal_unmatched']))
    def test_digital_bom_part_placement_and_removed_native_redundancies(self):
        mpd=(H/'s1-g24-r2-bare-two-poses.mpd').read_text()
        names=[x for x in mpd.splitlines() if x.startswith('0 FILE ')]
        self.assertEqual('0 FILE s1-g24-r2-docked-all-stations.ldr',names[0])
        self.assertEqual('0 FILE s1-g24-r2-R-unlocked-retracted-zero.ldr',names[1])
        self.assertIn('0 FILE 3749.dat',names)
        self.assertIn('0 FILE 32054.dat',names)
        self.assertNotIn('-fixed-back-bridge-tie-lower-',mpd)
        self.assertNotIn('-8mm-stop-insert-second-anchor-',mpd)
        docs=mpd.split('\n0 FILE ')
        main=Counter()
        for i,x in enumerate(docs[:2]):
            main[i]=sum(y.startswith('1 ') for y in x.splitlines())
        self.assertEqual([1069,1067],[main[0],main[1]])
        totals=Counter()
        data=list(csv.DictReader((H/'s1-g24-r2-bom.csv').read_text().splitlines()))
        for r in data:totals[r['pose']]+=int(r['qty'])
        self.assertEqual([1067,1069],sorted(totals.values()))

if __name__=='__main__':unittest.main()

