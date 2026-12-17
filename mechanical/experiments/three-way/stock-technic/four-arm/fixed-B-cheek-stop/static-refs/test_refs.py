import json, os, subprocess, sys, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=os.environ.get('QC_B_SOURCE_TREE','.')
REPORT=os.environ.get('QC_B_UPPER_REPORT')

class RO(unittest.TestCase):
    def run_mode(self,*args,repo=BASE,alt=REPORT):
        s=HERE/'export-static-refs.py';self.assertTrue(s.is_file(),'independent static refs exporter missing')
        cmd=[sys.executable,'-B',str(s),'--source-tree',repo]
        if alt:cmd+=['--upper-report',alt]
        return subprocess.run(cmd+list(args),text=True,capture_output=True)

    def test_exact_distinct_OEM_only_states(self):
        for tag,n in [('b0-work-lock-static',981),('b50-high-tray-unlocked-static',967)]:
            r=self.run_mode('--view',tag);self.assertEqual(r.returncode,0,r.stderr)
            x=r.stdout.splitlines();self.assertEqual(sum(l.startswith('1 ') for l in x),n)
            self.assertTrue(all(l.startswith(('0 ','1 ')) and not l.startswith(('0 FILE','0 !DATA')) for l in x))
            self.assertTrue(all('geekservo.dat' not in l.lower() and '50945_nominal.dat' not in l.lower() for l in x))
            self.assertIn('NOT A MOVE',x[0]);self.assertEqual(sum(l.startswith('0 lock ') for l in x),14 if n==981 else 0)

    def test_audit_links_and_forbidden_next(self):
        r=self.run_mode('--audit');self.assertEqual(r.returncode,0,r.stderr)
        x=json.loads(r.stdout);self.assertFalse(x['canSequence']);self.assertFalse(x['hardwareOrBrowserVerified'])
        self.assertEqual([v['originalInstances'] for v in x['states']], [979,979]);self.assertEqual(x['firstWrongInstalledSweepAngleSample'],46)
        self.assertEqual(x['states'][0]['cageInstances'],14);self.assertEqual(x['states'][1]['cageInstances'],0)
        self.assertEqual(x['states'][0]['trayDropMm'],40.8);self.assertEqual(x['states'][1]['trayDropMm'],0)
        self.assertNotEqual(x['states'][0]['keyXYZMm'],x['states'][1]['keyXYZMm'])
        self.assertNotEqual(x['states'][0]['referencesOnlySHA256'],x['states'][1]['referencesOnlySHA256'])
        r=self.run_mode('--view','b50-to-b0');self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,'')

    def test_wrong_source_is_closed(self):
        r=self.run_mode('--audit',repo=str(HERE));self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'')
        r=self.run_mode('--view','b0-work-lock-static',alt=str(HERE/'test_refs.py'))
        self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'');self.assertIn('upper report exact SHA mismatch',r.stderr)

if __name__=='__main__':unittest.main()
