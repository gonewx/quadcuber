import base64,gzip,hashlib,json,os,re,unittest
from pathlib import Path
from pack_trace_review import SOURCE, pack, verify_source
SRC=Path(os.environ.get('QC_TRACE_EVIDENCE','../qc-600-offline-trace/evidence'))
HERE=Path(__file__).resolve().parent
class Pack(unittest.TestCase):
 def test_source_archives_exact(self):
  for case,m in SOURCE.items():
   orig=verify_source(SRC,m)
   self.assertEqual(hashlib.sha256(orig).hexdigest(),m['sha256'])
   data=json.loads(gzip.decompress(orig))
   self.assertEqual(data['physical']['stickersCommitted'],0)
   self.assertTrue(data['frameReplay']['verified'])
 def test_archive_payload_has_no_projection_or_interpolation(self):
  h=pack(HERE/'trace-review.template.html',SRC)
  for key,m in SOURCE.items():
   val=re.search(r'<script type="application/octet-stream" id="case-'+key+r'">([A-Za-z0-9+/=]+)</script>',h)
   self.assertIsNotNone(val,key)
   self.assertEqual(base64.b64decode(val[1]),(SRC/m['file']).read_bytes())
 def test_standalone_no_executable_external_asset(self):
  h=pack(HERE/'trace-review.template.html',SRC)
  self.assertNotIn('@@STOCK',h)
  self.assertNotRegex(h,r"(?is)<(?:script|link|iframe)(?=[\s>])[^>]+(?:src|href)\s*=")
  self.assertIn("connect-src 'none'",h)
  self.assertIn("HOLD",h)
 def test_wrong_evidence_not_loadable(self):
  with self.assertRaises(ValueError):
   fake={**SOURCE['a'],'sha256':'0'*64}
   verify_source(SRC,fake)
if __name__=='__main__':unittest.main()
