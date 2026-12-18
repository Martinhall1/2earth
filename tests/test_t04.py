import math
import unittest
from sim.orbit import sample
from tools.timeline import M, R

class SpinTests(unittest.TestCase):
    def test_spin_and_mass(self):
        for t in (0, 21600, 86400):
            a, b = sample(t)['bodies']
            self.assertAlmostEqual(a['spin_rad'], 2 * math.pi * t / 86400)
            self.assertAlmostEqual(b['spin_rad'] - a['spin_rad'], math.pi / 2)
            self.assertEqual((a['mass_kg'], b['mass_kg']), (M, M))
        self.assertAlmostEqual(2 * (2 * math.pi / 86400) * R, 927, delta=1)

    def test_order_independent_and_invalid(self):
        late = sample(86400)
        sample(0)
        self.assertEqual(late, sample(86400))
        with self.assertRaises(ValueError):
            sample(-1)
