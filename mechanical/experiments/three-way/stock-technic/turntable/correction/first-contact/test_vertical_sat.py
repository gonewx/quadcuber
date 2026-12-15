import unittest
import numpy as np
from vertical_sat import first_translation

def tris(*v):return np.array([v],dtype=np.float64)
class TestTranslation(unittest.TestCase):
 def test_floor(self):
  self.assertAlmostEqual(first_translation(tris((-3,-4,-3),(3,-4,-3),(0,-4,3)),[0,-1,0],1,10),3.)
 def test_corner_projection_not_contact(self):
  self.assertIsNone(first_translation(tris((0.9,-4,2),(2,-4,.9),(3,-4,3)),[0,-1,0],1,10))
 def test_corner_direction_and_closest(self):
  a=tris((-3,-8,-3),(3,-8,-3),(0,-8,3));b=tris((0,4,-3),(2,4,-3),(1,4,3));q=np.concatenate((a,b),0)
  self.assertAlmostEqual(first_translation(q,[0,1,0],1,10),3.)
  self.assertAlmostEqual(first_translation(q,[0,-1,0],1,10),7.)
  self.assertIsNone(first_translation(q,[0,-1,0],1,6.999))
 def test_tilted_and_tail_reaches_plane(self):
  c=2**-.5;R=np.array([[1,0,0],[0,c,-c],[0,c,c]])
  T=tris((-3,-4,-3),(3,-4,-3),(0,-4,3))@R
  self.assertAlmostEqual(first_translation(T,np.array([0,-1,0])@R,1,10),4-np.sqrt(2))
if __name__=='__main__':unittest.main()
