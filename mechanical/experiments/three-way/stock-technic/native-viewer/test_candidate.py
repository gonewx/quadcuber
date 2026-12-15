"""Keep the OUT8 audit surface independent from native mechanical parts."""
import unittest
from native_geometry import NativeGeometry
from test_build import A
from build import model

class CandidateTest(unittest.TestCase):
    def test_root_quads_can_be_shown_without_fabricating_a_hardware_part(self):
        original = A.replace('0 NOFILE\n0 FILE b.dat', '4 40 -2 0 0 0 0 0 0 2 0 -2 2 0\n0 NOFILE\n0 FILE b.dat', 1)
        def frame(root, overlay):
            return NativeGeometry().frame(model(original,root,'fixture')['blocks'],root,audit_overlay=overlay)
        shown = frame('a.ldr',True)
        self.assertEqual(shown['instances'],1)
        self.assertEqual(shown['audit'][0][1],'40')
        self.assertEqual(shown['auditTriangles'],2)
        self.assertNotIn('audit',frame('a.ldr',False))
        self.assertNotIn('audit',frame('c.ldr',True))

if __name__=='__main__': unittest.main()
