import json, os, pathlib, subprocess, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get('QC_MOTION_TEST_ROOT', HERE.parent))
ARTIFACTS = {
    'r8': 'qc-r8-R3706-native-install-local/R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html',
    'palm': 'qc-palm-cassette-14-local/PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html',
    'table': 'qc-outboard50-shaft-fault-local/output/QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html',
    'matrix': 'qc-physical-acceptance-matrix/PHYSICAL_ACCEPTANCE_MATRIX.md',
    'fixed-b': ('qc-four-arm-fixed-B-staging/mechanical/experiments/three-way/'
                'stock-technic/four-arm/fixed-B-three-drive/report.json'),
}

class Coverage(unittest.TestCase):
    def run_audit(self, **replace):
        script = HERE / 'exact-motion-coverage.py'
        self.assertTrue(script.is_file(), 'Missing exact-motion coverage CLI')
        args = [sys.executable, '-B', str(script)]
        for key, path in ARTIFACTS.items():
            args += ['--' + key, str(ROOT / replace.get(key, path))]
        return subprocess.run(args, capture_output=True, text=True)

    def test_frozen_payload_only_local_geometry(self):
        r = self.run_audit()
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        r8, palm, table = [d['cases'][k] for k in ('r8','palm','table')]
        self.assertEqual([x['key'] for x in r8['keys']['local']],
                         ['feed72','feed40','feed395','feed355','feed115','feed0'])
        self.assertEqual([x['key'] for x in palm['keys']['local']],
                         [f'approach-{i:02d}' for i in range(14)])
        self.assertEqual([x['key'] for x in palm['keys']['independent']], ['independent-closed'])
        self.assertEqual([x['key'] for x in palm['keys']['red']], ['no-pin-escape'])
        self.assertEqual([x['key'] for x in table['keys']['local']], ['yf0','yf32','yf34'])
        self.assertEqual([x['key'] for x in table['keys']['red']],
                         ['yf40p25','ax0','ax12p5','ax64p5','ax96p5','ax112'])
        self.assertEqual(d['fixedBSeparateDigital']['legalTurnChecks'], 72)
        self.assertEqual(d['fixedBSeparateDigital']['eligibleViewerBindings'], 0)
        self.assertEqual(d['fixedBSeparateDigital']['cases']['legal-a']['wholeX'], 13)
        self.assertEqual(d['fixedBSeparateDigital']['cases']['legal-b']['wholeX'], 11)
        self.assertFalse(d['browserExecuted'])
        rows = [row for case in (r8,palm,table) for row in case['acceptanceRows']]
        self.assertEqual([len(x['acceptanceRows']) for x in (r8,palm,table)], [8,12,12])
        for row in rows:
            self.assertIn(row['angleDegrees'], (-180,-90,90,180))
            self.assertIsNone(row['boundBeforeKey']); self.assertIsNone(row['boundAfterKey'])
            self.assertTrue(row['beforeRequires']); self.assertTrue(row['afterRequires'])
        self.assertEqual(d['totals'], {'signedRows': 32, 'minimumOneHalfDirectionRows': 24,
                                       'boundBefore': 0, 'boundAfter': 0,
                                       'missingBookendBindings': 64})

    def test_cross_case_candidate_is_rejected(self):
        r = self.run_audit(r8=ARTIFACTS['palm'])
        self.assertEqual(r.returncode, 2)
        self.assertIn('r8: exact SHA-256 mismatch', r.stderr)
        self.assertEqual(r.stdout, '')

    def test_wrong_rules_and_digital_report_never_grant_credit(self):
        for key in ('matrix', 'fixed-b'):
            with self.subTest(key=key):
                r = self.run_audit(**{key:ARTIFACTS['r8']})
                self.assertEqual(r.returncode, 2)
                self.assertIn(key + ': exact SHA-256 mismatch', r.stderr)
                self.assertEqual(r.stdout, '')

if __name__ == '__main__':
    unittest.main()
