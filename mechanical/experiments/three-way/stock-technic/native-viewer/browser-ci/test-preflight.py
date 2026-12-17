#!/usr/bin/env python3
"""Test fail-closed input paths without fabricating a rendered result."""
import hashlib, importlib.util, sys, tempfile, unittest
from pathlib import Path
D=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('new_browser_smoke',D/'real-browser-smoke.py')
M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
class Negative(unittest.TestCase):
 def test_wrong_bytes_never_reach_browser(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'known-name.html';p.write_text('old public artifact is not this run')
   with self.assertRaisesRegex(M.Blocked,'ARTIFACT_SHA_MISMATCH'):
    M.pin('table',p)
 def test_missing_binary_not_passed(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaisesRegex(M.Blocked,'NO_CHROMIUM_EXECUTABLE'):
    M.version(str(Path(t)/'absent'))
 def test_existing_broken_launcher_remains_blocked(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'launcher';p.write_text('#!/bin/sh\necho internal-binary-missing >&2\nexit 127\n');p.chmod(0o700)
   with self.assertRaisesRegex(M.Blocked,'NO_CHROMIUM_EXECUTABLE.*127'):
    M.version(str(p))
 def test_cdp_coordinates_stay_on_canvas(self):
  x,y,r=M.midpoint({'x':0,'y':130,'width':390,'height':900},{'width':390,'height':844})
  self.assertEqual((x,y),(195,487))
  self.assertGreaterEqual(r,35)
  with self.assertRaisesRegex(M.Blocked,'CANVAS_CLIPPED'):
   M.midpoint({'x':0,'y':840,'width':390,'height':900},{'width':390,'height':844})
 def test_nominal_different_id_is_not_a_rotation(self):
  before={'sample':'yf34','root':'right-root.ldr','poseSha256':'a','camera':'0,0,2','ready':'true'}
  changed={'sample':'yf32','root':'other-root.ldr','poseSha256':'a','camera':'0,1,2','ready':'true'}
  with self.assertRaises(AssertionError):
   M.same_pose(before,changed)
if __name__=='__main__':unittest.main(verbosity=2)
