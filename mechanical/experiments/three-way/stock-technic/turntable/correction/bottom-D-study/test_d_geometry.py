import math,unittest
import numpy as np
from d_geometry import turn_y, strict_box_point
class Geometry(unittest.TestCase):
 def test_bottom_clockwise_orientation(self):
  v=np.array([28,-28,0.])
  np.testing.assert_allclose(v@turn_y(90).T,[0,-28,-28],atol=1e-10)
  np.testing.assert_allclose(v@turn_y(-90).T,[0,-28,28],atol=1e-10)
 def test_between_layers_exact_tangent_is_not_a_strict_hit(self):
  y=-28/3
  A=np.array([[[-11,y,-11],[12,y,-12],[0,y,18]]])
  self.assertIsNone(strict_box_point(A,[-28,-28,-28],[28,y,28]))
  self.assertIsNone(strict_box_point(A,[-28,y,-28],[28,28,28]))
 def test_rotated_lower_layer_and_interior_triangle(self):
  p=np.array([[[27.8,-20,1],[27.8,-11,-2],[27.8,-13,0]]])
  w=strict_box_point(p@turn_y(-45).T,[-28,-28,-28],[28,-28/3,28],-45)
  self.assertIsNotNone(w)
  self.assertIsNone(strict_box_point(p,[-28,-28/3,-28],[28,28,28]))
 def test_intersection_even_without_original_vertex_inside(self):
  p=np.array([[[-100,0,-100],[100,0,-100],[0,0,100]]])
  self.assertIsNotNone(strict_box_point(p,[-1,-1,-1],[1,1,1]))
if __name__=='__main__':unittest.main()
