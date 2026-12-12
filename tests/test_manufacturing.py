import unittest
import support
from common import check, defaults, dot_centers, relief


class ManufacturingTests(unittest.TestCase):
    def test_baseline_preserves_braille(self):
        p=defaults()
        self.assertEqual(dot_centers(p),dot_centers(dict(p,efficient=False)))

    def test_minimum_roof(self):
        p=defaults()
        self.assertGreaterEqual(p['wall'],p['minimum_feature'])
        with self.assertRaises(ValueError):
            check(dict(p,thickness=2))

    def test_reinforcement_clearance(self):
        with self.assertRaises(ValueError):
            check(dict(defaults(),reinforcement=10))

    def test_spiral_clearance(self):
        with self.assertRaises(ValueError):
            check(dict(defaults(),family=6,width=30,grip=4))

    def test_guard_is_below_all_relief_levels(self):
        p=defaults()
        for index in range(3):
            self.assertLess(p['guard_height'],relief(dict(p,relief_index=index)))


if __name__=="__main__":
    unittest.main()
