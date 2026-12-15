"""Verification for published S1 exterior and 3749 local no-power coupons."""
import json
from pathlib import Path
import unittest
import numpy as np
import bare_s1_full as S

H=Path(__file__).parent

class Evidence(unittest.TestCase):
    def test_full_signed_loops_are_complete_and_none_external_is_excluded(self):
        d=json.loads((H/'bare-stock-s1-full.json').read_text())
        self.assertTrue(d['fail_closed'])
        self.assertEqual(['R','L','F','B'],list(d['results']))
        totals=[]
        for arm,c in d['results'].items():
            names=c['parts']['groups']
            self.assertEqual(285,names['neighbor'])
            self.assertGreater(names['foot'],200)
            self.assertGreater(names['48.8 OEM tray and lever'],40)
            self.assertEqual([90.,-90.,180.,-180.],[q['command_deg'] for q in c['commands']])
            for q in c['commands']:
                target=56 if abs(q['command_deg'])==90 else 92
                self.assertEqual(target,q['total_frames'])
                for k in q['frames']:self.assertEqual([],k['strict'])
                self.assertEqual(0,q['intervals_unresolved'])
                self.assertEqual(target-1,q['intervals_where_all_external_pairs_proved_separated'])
                self.assertGreater(q['smallest_external_sep_bound']['signed_AABB_Linf_bound_mm'],0.0)
                totals.append(target)
        self.assertEqual(1184,sum(totals))
    def test_axis_swept_extrema_dominate_each_dense_reference_across_180(self):
        rng=np.random.default_rng(27185)
        xyz=rng.normal(size=(27,3,3))*10
        for start,end in [(-200,200),(-180,0),(-95,21),(89,179),(12,42)]:
            p=np.array([96.,0.,0.])
            for yaw in (np.eye(3),np.diag([-1.,1.,-1.]),np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])):
                W=xyz@yaw.T+p
                lo,hi=S.interval(W,start,end,(p,yaw))
                for x in np.linspace(start,end,633):
                    t=np.radians(x);c=np.cos(t);s=np.sin(t)
                    M=np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
                    d=xyz@M.T
                    self.assertTrue(np.all(d>=lo-1e-8))
                    self.assertTrue(np.all(d<=hi+1e-8))
    def test_3749_counterbore_red_and_green_are_separate(self):
        rep=json.loads((H/'r3-pin-local.json').read_text())
        self.assertTrue(rep['no_release'])
        p=next(q for q in rep['results'] if q['part']=='3749.dat')
        self.assertIsNotNone(p['reference'][0]['stator_overlap'])
        self.assertIsNone(p['reference'][2]['stator_overlap'])
        e=p['rigid_counterbore_form_barriers']
        self.assertAlmostEqual(.2,e['rear_prior_to_web_inner_recess_overlap_mm'],places=3)
        self.assertAlmostEqual(.8,e['front_collar_prior_to_web_inner_recess_overlap_mm'],places=3)
        r=next(z for z in p['probe'] if z['translation_UVW_mm']==[0,0,0])
        self.assertIsNone(r['moving_web_interface'])
        self.assertIsNotNone(r['thin_cross_interface'])
        f=(H/'r3-pin-3749-representative.mpd').read_text()
        self.assertEqual(2,sum(l.startswith('1 ') and l.endswith(' 3749.dat') for l in f.split('0 FILE 32316.dat')[0].splitlines()))
        self.assertIn('0 FILE 3749.dat',f)

if __name__=='__main__':unittest.main()

