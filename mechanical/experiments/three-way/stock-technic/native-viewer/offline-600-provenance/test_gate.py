import copy,gzip,base64,json,pathlib,re,unittest
from gate import admission, package
P=pathlib.Path('/workspace/shared/quadcuber-600-local-review/600-offline-trace-review.html')
class Gate(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.b=P.read_bytes()
  c.a=json.loads(gzip.decompress(base64.b64decode(re.search(r'<script[^>]*id="case-a"[^>]*>(.*?)</script>',c.b.decode(),re.S)[1])))
 def test_positive(self):
  r=package(self.b)
  self.assertEqual([v['turns'] for v in r['cases']],[22,22])
  self.assertFalse(r['userScramblesConfirmed'] or r['browserVerified'] or r['physicalSolveVerified'])
 def test_html_mutation(self):
  with self.assertRaisesRegex(ValueError,'HTML_SHA256'):package(self.b+b' ')
 def test_trace_hard_gates(self):
  for path,val,reason in [(('mode',),'RELEASE','MODE'),(('physical','release'),True,'PHYSICAL_LOCK'),(('physical','stickersCommitted'),1,'PHYSICAL_LOCK'),(('frameReplay','physicalStickerUpdates'),1,'FRAME_REPLAY_LOCK'),(('sources','proofCommit'),'fake','SOURCE_PIN'),(('geometry','totalFrames'),0,'COUNTS')]:
   with self.subTest(path=path), self.assertRaisesRegex(ValueError,reason):
    d={**self.a}
    if len(path)==2:d[path[0]]={**d[path[0]],path[1]:val}
    else:d[path[0]]=val
    admission('a',d)
