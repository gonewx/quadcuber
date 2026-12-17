import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent

class Projection(unittest.TestCase):
    def cmd(self,d,source=HERE,*extras):
        return subprocess.run([sys.executable,'-B',str(source/'make-projection.py'),'--svg',str(d/'out.svg'),'--audit',str(d/'audit.json'),*extras],
            capture_output=True,text=True)

    def test_source_only_reproduces_the_review_figure(self):
        with tempfile.TemporaryDirectory(prefix='qc-palm-draw-') as t:
            p=Path(t);r=self.cmd(p);self.assertEqual(r.returncode,0,r.stderr)
            v=(p/'out.svg').read_bytes()
            self.assertEqual(hashlib.sha256(v).hexdigest(),'91b84dda345e6f62d1ca58eb7ebc7c791f44b2a68ff4858fbcad26f4aa351fbe')
            self.assertTrue(all(not n.tag.endswith(('image','script','foreignObject')) and 'href' not in str(n.attrib) for n in ET.fromstring(v).iter()))
            a=json.loads((p/'audit.json').read_text())
            self.assertEqual(a['pins'],[[-28.,88.,0.],[-28.,104.,0.],[28.,88.,0.],[28.,104.,0.]])
            self.assertEqual(a['pillarXZmm'],[[-4.,-4.],[-4.,4.],[4.,-4.],[4.,4.]])
            self.assertFalse(a['meshUsed']); self.assertFalse(a['hardwareOrCameraVerified']); self.assertFalse(a['sequenceClaim'])

    def test_reject_tampered_numeric_source(self):
        with tempfile.TemporaryDirectory(prefix='qc-palm-bad-') as t:
            w=Path(t);shutil.copy2(HERE/'make-projection.py',w/'make-projection.py')
            b=json.loads((HERE/'palm35-39-origins.json').read_bytes());b['common35'][0][1]+=1
            (w/'palm35-39-origins.json').write_text(json.dumps(b))
            r=self.cmd(w,w)
            self.assertNotEqual(r.returncode,0);self.assertIn('not the original numerical reference lock',r.stderr)
            self.assertFalse((w/'out.svg').exists())

    def test_optional_original_verification_cannot_accept_a_wrong_reference(self):
        with tempfile.TemporaryDirectory(prefix='qc-palm-wrong-') as t:
            w=Path(t); (w/'palm-35-no-carrier-pins-static.ldr').write_text('0 not the exact raw root\n')
            r=self.cmd(w,HERE,'--verify-refs',str(w));self.assertNotEqual(r.returncode,0)
            self.assertIn('not the exact refs-only root',r.stderr);self.assertFalse((w/'out.svg').exists())

if __name__=='__main__':unittest.main()
