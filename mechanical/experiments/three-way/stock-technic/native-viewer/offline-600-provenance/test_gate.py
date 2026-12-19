import copy,gzip,base64,json,pathlib,re,unittest,os
from gate import admission, package
from baseline import apply, solved, verify
class Gate(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  location=os.environ.get('QC600_HTML')
  if location is None:
   raise unittest.SkipTest('Set QC600_HTML to run pinned fixture integration')
  c.b=pathlib.Path(location).read_bytes()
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


class Portable(unittest.TestCase):
 def test_invalid_html(self):
  with self.assertRaisesRegex(ValueError, 'HTML_SHA256'):
   package(b'not the pinned HTML')

 def test_semantics(self):
  before=apply(solved, "R'")
  prediction={'move':'R','before':before,'after':solved}
  trace={'input':{'facelets':before},
         'algorithm':{'moves':['R'],'lastPredictedFacelets':solved},
         'stages':[{'name':'bottom_layer_turn','seq':0,'predictionOnly':prediction}]}
  self.assertEqual(verify(trace),(solved,1))
  prediction['move']=trace['algorithm']['moves'][0]='U'
  with self.assertRaises(AssertionError):
   verify(trace)
