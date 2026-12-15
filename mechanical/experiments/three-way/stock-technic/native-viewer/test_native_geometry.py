import base64,unittest
import numpy as np
import build
from native_geometry import NativeGeometry
class NativeGeometryTests(unittest.TestCase):
 def test_material_override_and_handed_instance(self):
  mpd=('0 FILE a.ldr\n1 4 0 0 0 -1 0 0 0 1 0 0 0 1 piece.dat\n'
       '0 FILE piece.dat\n3 16 1 0 0 2 0 0 1 1 0\n3 1 1 0 0 2 0 0 1 0 1\n')
  bundle=NativeGeometry();m=build.model(mpd,'a.ldr','mirror-test')
  out=bundle.frame(m['blocks'],m['root'])
  self.assertEqual(out['instances'],1)
  self.assertEqual({r[1] for r in out['groups']},{'4','1'})
  for idx,c,rows in out['groups']:
   self.assertGreater(np.linalg.det(np.array(rows[0][:9]).reshape(3,3)),.9999)
   pos=np.frombuffer(base64.b64decode(bundle.geometry[idx][0]),dtype='<f4').reshape(-1,3)
   self.assertEqual(set(pos[:,0]),{-2.,-1.})
 def test_repeat_shares_one_geometry(self):
  mpd=('0 FILE a.ldr\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 piece.dat\n1 4 10 0 0 1 0 0 0 1 0 0 0 1 piece.dat\n'
       '0 FILE piece.dat\n4 16 0 0 0 1 0 0 1 1 0 0 1 0\n')
  bundle=NativeGeometry();m=build.model(mpd,'a.ldr','repeat-test')
  out=bundle.frame(m['blocks'],m['root'])
  self.assertEqual(out['instances'],2)
  self.assertEqual(len(out['groups']),1)
  self.assertEqual(len(bundle.geometry),1)
  self.assertEqual(bundle.geometry[0][-1],6)
if __name__=='__main__':unittest.main()
