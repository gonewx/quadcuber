import importlib.util
from pathlib import Path
import unittest
import numpy as np

p=Path(__file__).resolve().with_name('turntable-rocker.py')
spec=importlib.util.spec_from_file_location('rocker',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Test(unittest.TestCase):
 def test_exact_clamp_stops(self):
  for q in (0.,12.):
   self.assertAlmostEqual(m.jaw(m.angle(q)),q)
 def test_symmetric_32mm_strokes(self):
  for q in np.linspace(0,12,25):
   data=m.kin(q)
   for p,j,s in data:
    self.assertAlmostEqual(np.linalg.norm((j-p)[[0,2]]),32.)
    self.assertAlmostEqual(abs(j[0])-27.,q)
   self.assertAlmostEqual(data[0][0][0],-data[1][0][0])
 def test_stock_and_reference(self):
  x=m.model(6.)
  self.assertEqual(sum(a['part']=='41677.dat' for a in x),2)
  self.assertEqual(sum(a['part']=='32316.dat' for a in x),2)
  self.assertEqual(sum(a['part'] in ('32270.dat','87761.dat') for a in x),0)
  self.assertFalse(m.dropped('guide-frame-cross--68','mount'))
  self.assertFalse(m.dropped('fixed-3191-L--24','mount'))
if __name__=='__main__':unittest.main()
