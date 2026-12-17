import json, os, pathlib, subprocess, sys, unittest
HERE=pathlib.Path(__file__).resolve().parent

class NativeOnly(unittest.TestCase):
    def run_trial(self,replace=None):
        p=HERE/'trial.py'; self.assertTrue(p.is_file(),'missing local native signed five-point trial')
        return subprocess.run([sys.executable,'-B',str(p),'--repo',os.environ['QC33_GIT'],
            '--published-refs',replace or os.environ['QC33_REFS'],'--published-helpers',os.environ['QC33_HELPERS']],capture_output=True,text=True)
    def test_two_signed_five_pose_paths(self):
        q=self.run_trial();self.assertEqual(q.returncode,0,q.stderr);a=json.loads(q.stdout)
        self.assertEqual(a['scope'],'unpowered-empty-local-coupon')
        self.assertFalse(a['fullActionGateEligible']);self.assertFalse(a['browserOrHardwareObserved'])
        self.assertEqual([x['angle'] for x in a['signed'][0]['points']], [0,-22.5,-45,-67.5,-90]);self.assertEqual([x['angle'] for x in a['signed'][1]['points']], [0,22.5,45,67.5,90])
        self.assertEqual(a['signed'][0]['officialEndpointSHA256'],'18febcc8013d11be44a67da3ffed671856662f1a60a4e121bba26f8641a627b8')
        self.assertEqual(a['signed'][1]['officialEndpointSHA256'],'a73881eaccf9a093ea1a375e9eaaff9b5e382001fd08c964710cf3b3989a69e0')
        self.assertEqual({z['fixedRowsSHA256'] for b in a['signed'] for z in b['points']}, {a['fixedRowsSHA256']})
        self.assertTrue(all(z['strictNonMating']==[] for b in a['signed'] for z in b['points']))
        self.assertTrue(a['projectionOnly']['frontCollapsesTwoFixedEars']);self.assertTrue(a['projectionOnly']['frontRailCannotSeparateSigns'])
        self.assertFalse(a['projectionOnly']['realVisiblePixelsVerified'])
        self.assertGreater(a['projectionOnly']['obliqueSeedSeparationDeg'],30)
        self.assertTrue(all(len(set(v['rightRailProjectedX0Negative90Positive90mm']))==3 for v in a['projectionOnly']['obliqueSeedsNotCalibrated']))
    def test_wrong_source_rejected_before_any_output(self):
        p=self.run_trial(str(HERE));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,'')
        self.assertIn('source not verified',p.stderr)

if __name__=='__main__':unittest.main()
