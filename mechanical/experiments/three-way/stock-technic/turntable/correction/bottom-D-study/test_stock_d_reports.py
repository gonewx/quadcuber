"""Independent target-native regressions of the strict witnesses, not a physical test."""
import hashlib,json,os,sys,unittest
from pathlib import Path
import numpy as np
from d_geometry import turn_y,closed_x_depth,strict_box_point
D=Path(__file__).resolve().parent
file=lambda name:json.loads((D/name).read_text())
class StockD(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  sys.path.insert(0,os.environ['QC_600_CORRECTION'])
  from native_check import crossing
  from build_572_four_point_preload_trial import lay,b
  cls.C=staticmethod(crossing);cls.B=b;cls.S=lay()[0]
 def phase(self,deg,off):
  s,b=self.S,self.B
  return self.C(b.mv(s['pinion-20'],s,{'drive':off-3*deg}),b.mv(s['rotating-ring'],s,{'table':deg}))
 def test_zero_as_drawn_strict_native_witness(self):
  p=self.phase(0,0)
  self.assertIsNotNone(p);np.testing.assert_allclose(p,[29.9829,-46.,-2.8257],atol=.0001)
  self.assertEqual(p,file('600-D-signed-native-gear-phase.json')['native_assembly_zero_phase_intrusion_xyz_mm'])
 def test_home_clear_does_not_imply_signed_path(self):
  self.assertIsNone(self.phase(0,8.25));self.assertIsNotNone(self.phase(3,8.25));self.assertIsNotNone(self.phase(-1.5,8.25))
  P=file('600-D-signed-native-gear-phase.json')
  self.assertEqual([p['strict_count'] for p in P['full_signed_sampling']],[1441,420,0,0])
 def test_original_20T_axle_cross_key_four_quarter_indices(self):
  for d in (0,90,180,270):
   for phi in (0,1.5,3,6,90):self.assertIsNotNone(self.phase(phi,d))
 def test_4_original_tires_have_geometric_interference_only(self):
  n=0
  for key,x in self.S.items():
   if 'tyre' not in key:continue
   n+=1; side=1 if x['parent']=='jaw-right' else -1
   Q=self.B.mv(x,self.S);q=closed_x_depth(Q,side)
   self.assertAlmostEqual(q['nominal_required_compression_along_X_mm'],.2)
   self.assertIsNotNone(strict_box_point(Q,[-28]*3,[28]*3))
   self.assertIsNone(strict_box_point(Q,[-28,-28,-28],[28,-28/3,28]))
  self.assertEqual(n,4)
 def test_original_and_joint_3706_distinct_examples_and_native_mpd(self):
  doc=file('600-D-stock-3706-with-frame-and-co-rotation.json')
  b,s=self.B,self.S
  shaft=b.mv(s['motor-drive-axle'],s); O=np.array(doc['shaft_center_xyz_mm'])
  for f in doc['signed_display_MPDs']:
   a=f['table_deg']; X=(shaft-O)@turn_y(f['joint_shaft_and_20T_deg']).T+O
   self.assertIsNotNone(self.C(b.mv(s[f['bearing_or_lip']],s,{'table':a}),shaft))
   v=self.C(X,b.mv(s[f['bearing_or_lip']],s,{'table':a}))
   self.assertEqual(v,f['strict_witness_xyz_mm'])
   self.assertEqual(hashlib.sha256((D/f['file']).read_bytes()).hexdigest(),f['SHA256'])
  v=file('600-D-stock-native-frames-offline.json')['frames'];self.assertEqual(len(v),2)
  self.assertTrue(all(x['originalNativeRootParts']==600 and x['externalRequests']==0 for x in v))
 def test_lower_shaft_bound_not_loaded_release(self):
  p=file('600-D-existing-3706-axial-principle.json');self.assertFalse(p['physicalAcceptance'])
  r={x['down_axis_mm']:x for x in p['nominal_same_stock_axial_cases']}
  self.assertFalse(r[3.8]['global_strict_cup_clear_from_envelope'])
  self.assertAlmostEqual(r[4.0]['smallest_conservative_separation_mm'],.2)
  self.assertAlmostEqual(r[4.8]['smallest_conservative_separation_mm'],1.)
if __name__=='__main__':unittest.main()
