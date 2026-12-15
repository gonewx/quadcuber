"""Regression checks for the original head's continuous neighboring-layer geometry."""
import math
import unittest
import numpy as np
import sweep
import sweep_samples as samples
import sweep_assembly as assembly

class SweepChecks(unittest.TestCase):
    def test_triangle_face_extremum_not_just_vertices(self):
        # All vertices are outside the radius-1 disk. The disc lies wholly in
        # the triangle, and z=x reaches its maximum within a triangle face.
        tri=np.array([[[-5,-5,-5],[5,-5,5],[0,10,0]]],float)
        z,point,row=sweep.extremum(tri,1.0,1)
        self.assertAlmostEqual(z,1)
        self.assertTrue(np.allclose(point,[1,0,1]))
        self.assertEqual(row,0)

    def test_triangle_box_vs_tangent(self):
        half=np.ones(3)
        cross=np.array([[-2,0,0],[2,0,0],[0,2,0]],float)
        tangent=np.array([[1,-.5,-.5],[1,.5,-.5],[1,0,.5]],float)
        far=np.array([[2,-.5,-.5],[2,.5,-.5],[2,0,.5]],float)
        self.assertIsNotNone(samples.interior(cross,half))
        self.assertIsNone(samples.interior(tangent,half))
        self.assertAlmostEqual(samples.sat(np.stack((cross,tangent,far)),half)[2],1)

    def test_degenerate_projection_edge(self):
        tri=np.array([[[-3,0,5],[3,0,5],[1,0,-6]]],float)
        z,p,_=sweep.extremum(tri,1.0,1)
        self.assertAlmostEqual(z,5)
        self.assertLessEqual(np.hypot(p[0],p[1]),1+1e-10)

    def test_mesh_pair_crossing_has_strict_triangle_witness(self):
        flat=np.array([[[-2,-2,0],[2,-2,0],[0,2,0]]],float)
        cross=np.array([[[-.5,-.5,-1],[.5,-.5,1],[0,.5,-1]]],float)
        self.assertIsNotNone(assembly.mesh_cross(flat,cross))
        self.assertIsNone(assembly.mesh_cross(flat,cross+[0,0,2]))

    def test_nominal_and_compound_geometric_witness(self):
        base=sweep.run_case("nominal",{})
        hard=base["sides"]["positive"]["rigid"]
        self.assertAlmostEqual(hard["margin_mm"],4/3,places=5)
        self.assertEqual(hard["part"]["ldraw"],"32449.dat")
        self.assertGreater(base["sides"]["positive"]["rubber"]["margin_mm"],6)
        bad=sweep.run_case("compound",{"dz_mm":1,"roll_deg":1})
        hit=bad["sides"]["positive"]["rigid"]["witness"]
        self.assertIsNotNone(hit)
        self.assertGreater(hit["minimum_local_interior_depth_mm"],0)
        for command,lo,hi in [("+90",0,90),("-90",-90,0),("+180",0,180),("-180",-180,0)]:
            self.assertGreaterEqual(hit["angles_for_travel"][command],lo)
            self.assertLessEqual(hit["angles_for_travel"][command],hi)

if __name__=="__main__":
    unittest.main()
