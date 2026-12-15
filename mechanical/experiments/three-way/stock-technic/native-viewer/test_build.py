from pathlib import Path
import unittest
import build
P=Path(__file__).resolve().parent
A='0 FILE a.ldr\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 b.dat\n0 NOFILE\n0 FILE b.dat\n3 16 0 0 0 1 0 0 0 1 0\n0 NOFILE\n0 FILE c.ldr\n1 1 0 0 0 1 0 0 0 1 0 0 0 1 b.dat\n0 NOFILE\n'
class SourceTests(unittest.TestCase):
 def test_native_root_switch_preserves_definition(self):
  m=build.model(A,'c.ldr','test')
  self.assertEqual(m['roots'],1)
  self.assertTrue(m['mpd'].startswith('0 FILE c.ldr\n'))
  self.assertTrue('3 16 0 0 0 1 0 0 0 1 0' in m['mpd'])
 def test_open_dependency_blocks_offline(self):
  with self.assertRaisesRegex(ValueError,'outside.dat'):
   build.model(A.replace('b.dat\n0 NOFILE\n','outside.dat\n0 NOFILE\n',1),'a.ldr','test')
 def test_safe_script_data_literal(self):
  self.assertNotIn('<',build.json_literal({'name':'</script><script>'}))
 def test_nested_submodels_count_only_native_instances(self):
  v=A.replace('b.dat\n0 NOFILE','c.ldr\n0 NOFILE',1)
  t=build.model(v,'a.ldr','test')
  self.assertEqual(t['roots'],1)
  self.assertEqual(t['leaves'],1)
if __name__=='__main__':unittest.main()
