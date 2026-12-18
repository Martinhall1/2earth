import unittest
from sim.contact import solve, _gap
from tools.timeline import R, elapsed

class ContactTests(unittest.TestCase):
    def test_contact(self):
        t = solve()
        self.assertAlmostEqual(t, 20003909.82, delta=1)
        self.assertAlmostEqual(elapsed(2*R)-t, 46.83, delta=1)
        self.assertGreater(_gap(t-1,806,1),0)
        self.assertLess(_gap(t+1,806,1),0)
        self.assertTrue(0 <= _gap(t,806,1) < 1)
        self.assertLess(abs(t-solve(step_s=0.5)),5)

    def test_responses_and_invalid(self):
        times=[solve(tau_s=x) for x in (403,806,1612)]
        self.assertLess(times[0],times[1]); self.assertLess(times[1],times[2])
        with self.assertRaises(ValueError): solve(tau_s=0)
