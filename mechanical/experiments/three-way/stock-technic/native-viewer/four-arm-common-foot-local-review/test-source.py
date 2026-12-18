from copy import deepcopy
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys, unittest
sp=spec_from_file_location('current_foot',Path(__file__).with_name('build-preview.py'))
m=module_from_spec(sp);sp.loader.exec_module(m)

class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=m.sections(Path(sys.argv[1]).read_text())
    def test_exact_atoms_and_three_source_roles(self):
        groups,states,cube=m.audit_mpd(self.case)
        self.assertEqual({k:len(v) for k,v in groups.items()},{'wings':1152,'foot':18})
        self.assertEqual([x['footYmm'] for x in states],[0,0,16])
        self.assertEqual([x['idealCube'] for x in states],[False,True,False])
        self.assertEqual(len(cube),6)
        self.assertEqual([len(v) for v in m.packable(groups).values()],[1088,14])
    def test_disallows_spatial_change_to_wings(self):
        section=deepcopy(self.case)
        s=section['lowered-open-empty.ldr'][0].split();s[3]='40';section['lowered-open-empty.ldr'][0]=' '.join(s)
        with self.assertRaisesRegex(ValueError,'same wing placement'):
            m.audit_mpd(section)
    def test_disallows_cube_in_low_state(self):
        o=deepcopy(self.case)
        o['lowered-open-empty.ldr'].append('1 16 0 0 0 1 0 0 0 1 0 0 0 1 ideal-56-no-rounding.ldr')
        with self.assertRaisesRegex(ValueError,'source station'):
            m.audit_mpd(o)

if __name__=='__main__':unittest.main(argv=sys.argv[:1])
