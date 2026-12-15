import unittest
import three_fit as m


class StockOnlyTests(unittest.TestCase):
    def test_common_bus_support_ring_tradeoff_is_visible(self):
        quiet=m.radial_stock_wheel(reserve=0)
        margin=m.radial_stock_wheel()
        self.assertTrue(quiet['interval_exists'])
        self.assertFalse(margin['interval_exists'])
        self.assertAlmostEqual(margin['min_abs_x_for_support_circle_outside_mm'],26.5598,places=3)

    def test_dry_stock_contact_is_not_measured_release(self):
        d=m.stock_drawing_screen()
        self.assertEqual(d['B_45590']['illustrative_tail_remains_including_bevel_mm'],3)
        self.assertGreater(d['B_45590']['cross_layer_if_axles_Z_mm'],d['B_45590']['cross_layer_if_line_Y_axles_X_mm'])
        self.assertFalse(d['physical_acceptance'])

    def test_missing_and_loss_block(self):
        self.assertEqual(m.evaluate_measurements({'cases':[{'id':'a'}]})['cases'][0]['status'],'HOLD_MISSING_EVIDENCE')
        self.assertEqual(m.evaluate_measurements({'cases':[{'id':'a','confirmed_contact_lost':True}]})['cases'][0]['status'],'HOLD_CONTACT_LOST')


if __name__=='__main__':unittest.main()
