import unittest
from tools.budget import decision


def windows(a, b=0):
    return {k: dict(usedPercent=v, resetsAt=100, windowDurationMins=minutes)
            for k, v, minutes in [('primary', a, 300), ('secondary', b, 10080)]}


class BudgetTests(unittest.TestCase):
    def test_remaining(self):
        self.assertEqual(decision(windows(50), windows(59), 0), 18)
        self.assertEqual(decision(windows(0, 75), windows(0, 80), 0), 20)
        self.assertEqual(decision(windows(100), windows(100), 0), 100)

    def test_unknown(self):
        for current, now in [({}, 0), (windows(20), 100), (windows(9), 0)]:
            with self.assertRaises(ValueError):
                decision(windows(10), current, now)
