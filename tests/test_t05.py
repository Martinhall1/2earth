import math
import unittest
from sim.shape import at
from tools.timeline import R, elapsed

class ShapeTests(unittest.TestCase):
    def test_boundary_and_deformation(self):
        t = elapsed(10*R)
        a = at(t)['bodies'][0]
        self.assertAlmostEqual(a['axes_m'][0]-R, 3873.568, delta=1)
        self.assertEqual(a['skew'], 0)
        self.assertAlmostEqual(at(t+0.001)['bodies'][0]['axes_m'][0], a['axes_m'][0], delta=0.01)
        b = at(elapsed(3*R))['bodies'][0]
        self.assertGreater(b['skew'], 0)
        self.assertGreater(b['axes_m'][0]*(1+b['skew']), b['axes_m'][0]*(1-b['skew']))

    def test_integrated_volume(self):
        for d in (10, 5, 3, 2):
            a,b,c = at(elapsed(d*R))['bodies'][0]['axes_m']
            s = at(elapsed(d*R))['bodies'][0]['skew']
            n=10000; h=2/n
            volume=sum(math.pi*b*c*(1-u*u)*a*(1+s*(15*u*u-3)/2)*h for u in (-1+(i+0.5)*h for i in range(n)))
            self.assertLess(abs(volume/(4*math.pi*R**3/3)-1), 1e-5)

    def test_cache_and_invalid(self):
        t=elapsed(3*R); a=at(t,tau_s=403); b=at(t,tau_s=1612)
        self.assertNotEqual(a,b)
        self.assertEqual(a,at(t,tau_s=403))
        for kw in ({'tau_s':0},{'tau_s':float('nan')},{'step_s':0},{'step_s':6}):
            with self.subTest(kw=kw), self.assertRaises(ValueError): at(t,**kw)
