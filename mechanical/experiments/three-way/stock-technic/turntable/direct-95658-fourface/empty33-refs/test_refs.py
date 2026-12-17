import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CH = os.environ.get('QC_GIT_CHECKOUT', '.')
EXPECTED = {-90:'18febcc8013d11be44a67da3ffed671856662f1a60a4e121bba26f8641a627b8',
             90:'a73881eaccf9a093ea1a375e9eaaff9b5e382001fd08c964710cf3b3989a69e0'}

class Refs(unittest.TestCase):
    def cli(self, args, source=HERE, repo=CH):
        script=source/'refs-only.py'
        self.assertTrue(script.is_file(), 'isolated Git-backed refs-only tool missing')
        return subprocess.run([sys.executable,'-B',str(script),'--repo',str(repo),*args],
                              capture_output=True)

    def test_both_ref_outputs(self):
        for angle, h in EXPECTED.items():
            p=self.cli(['--angle',str(angle)])
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(hashlib.sha256(p.stdout).hexdigest(),h)
            ls=p.stdout.decode().splitlines()
            self.assertEqual(sum(x.startswith('1 ') for x in ls),34)
            self.assertTrue(all(x.startswith(('0 ','1 ')) and not x.startswith(('0 FILE','0 !DATA')) for x in ls))
            self.assertIn('NOT A D-LAYER STATE',ls[0])

    def test_audit_holds_actions_and_45(self):
        p=self.cli(['--audit']); self.assertEqual(p.returncode,0,p.stderr)
        r=json.loads(p.stdout)
        self.assertEqual(r['sourceClosure']['attributedCCBY4'],148)
        self.assertEqual(r['sourceClosure']['missing'],0)
        self.assertEqual(r['physicalDLayerActionBound'],False)
        self.assertEqual(r['browserVerified'],False)
        self.assertEqual([v['role'] for v in r['static45Comparison']], ['static-only','static-only'])

    def test_missing_object_and_wrong_angle_are_closed(self):
        p=self.cli(['--angle','180']); self.assertNotEqual(p.returncode,0);self.assertEqual(p.stdout,b'')
        with tempfile.TemporaryDirectory(prefix='refs33-emptygit-') as d:
            subprocess.run(['git','init','--quiet',d],check=True)
            p=self.cli(['--angle','90'],repo=d)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'');self.assertIn(b'missing pinned local Git object',p.stderr)

    def test_placement_mutation_is_closed(self):
        with tempfile.TemporaryDirectory(prefix='refs33-testcopy-') as d:
            cache=Path(d)
            shutil.copy2(HERE/'refs-only.py',cache/'refs-only.py')
            lock=HERE/'zero33.json'
            j=json.loads(lock.read_bytes());j['rows'][20]['xyzLdu'][0]+=20
            (cache/lock.name).write_text(json.dumps(j))
            p=self.cli(['--angle','90'],source=cache)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'');self.assertIn(b'placement lock SHA mismatch',p.stderr)

if __name__=='__main__':unittest.main()
