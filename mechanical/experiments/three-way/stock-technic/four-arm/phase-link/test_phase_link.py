import math,unittest
import phase_link as p
class StockGeometry(unittest.TestCase):
 def test_reversal(self):
  a,b=p.chain(0),p.chain(1)
  self.assertAlmostEqual(a['a'],32,places=8)
  self.assertAlmostEqual(a['B'],-5.5,places=8)
  self.assertAlmostEqual(b['B'],5.5,places=8)
  self.assertGreater(b['a'],a['a'])
  self.assertLess(b['t'],a['t'])
 def test_round_eye_lengths(self):
  for f in [0,.25,.5,.75,1]:
   a=p.chain(f)
   self.assertAlmostEqual(math.dist(a['S'],a['A']),40,places=8)
   self.assertAlmostEqual(math.dist(a['T'],a['D']),32,places=8)
 def test_greater_sector_is_not_true_stop_travel(self):
  a,b=p.budget(24),p.budget(32)
  self.assertGreater(b['raw_50_130_mm'],a['raw_50_130_mm'])
  self.assertGreater(a['rear_error_mm'],0)
  self.assertLess(b['rear_error_mm'],0)
 def test_double_straight_slot_is_not_position_key(self):
  self.assertLess(p.TWO_SLOTS_MM,24)
if __name__=='__main__':unittest.main()
