from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import unittest
import numpy as np
s=spec_from_file_location("first_diag",Path(__file__).with_name("export-native-refs.py"))
m=module_from_spec(s);s.loader.exec_module(m)

class GeometryContract(unittest.TestCase):
    def test_identity_and_units_flip_yz_not_x(self):
        c=m.ref("palm-A","32278.dat",[4,-32,8],[0,0,0,1],4)
        np.testing.assert_allclose(c["positionLDU"],[10,80,-20])
        np.testing.assert_allclose(c["basis"],np.eye(3))
    def test_turntable_identity_cannot_be_mixed_with_palm_motion(self):
        with self.assertRaisesRegex(ValueError,"refuse non-stock"):
            m.ref("bad","holder-preview.ldr",[0,0,0],[0,0,0,1],4)
        with self.assertRaisesRegex(ValueError,"bad quaternion"):
            m.ref("bad","2780.dat",[0,0,0],[0,0,0,0],4)
        with self.assertRaisesRegex(ValueError,"unbound source"):
            m.render_refs("239-borrowed",[])
    def test_blocks_failed_role_or_duplicate_reference(self):
        r=m.ref("same","2780.dat",[0,0,0],[0,0,0,1],4)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            m.render_refs("palm-q48-fixed-u-wrist-base-REJECT",[r,r])

if __name__=="__main__":unittest.main()
