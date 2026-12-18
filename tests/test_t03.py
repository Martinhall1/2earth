import csv
import math
import unittest

from sim.orbit import sample
from tools.timeline import D0, R, elapsed


class OrbitTests(unittest.TestCase):
    def test_endpoints_and_barycentre(self):
        for time, position in ((0, 3185500000), (elapsed(2 * R), 6371000)):
            result = sample(time)
            self.assertEqual([b['id'] for b in result['bodies']], ['A', 'B'])
            self.assertEqual(result['bodies'][0]['xyz_m'], [-position, 0, 0])
            self.assertEqual(result['bodies'][1]['xyz_m'], [position, 0, 0])

    def test_nine_reference_points(self):
        with open('docs/timeline.csv', newline='', encoding='utf-8') as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), 9)
        last_speed = -1
        for row in rows:
            radius = int(row['d_R'])
            time = 0 if radius == 1000 else elapsed(2 * R) - float(row['remaining_s'])
            result = sample(time)
            with self.subTest(radius=radius):
                self.assertLess(abs(result['d_m'] - radius * R), 20)
                self.assertLess(abs(result['v_rel_m_s'] - float(row['v_rel_m_s'])), 0.1)
                self.assertGreater(result['v_rel_m_s'], last_speed)
                a, b = result['bodies']
                self.assertEqual([x + y for x, y in zip(a['xyz_m'], b['xyz_m'])], [0, 0, 0])
            last_speed = result['v_rel_m_s']

    def test_invalid_times(self):
        for time in (-1, float('nan'), float('inf'), -float('inf'), math.nextafter(elapsed(2 * R), math.inf)):
            with self.subTest(time=time), self.assertRaisesRegex(ValueError, 'elapsed_s'):
                sample(time)

    def test_interior_roundtrip(self):
        for distance in (D0 * 0.9, 42 * R, 2.1 * R):
            self.assertAlmostEqual(sample(elapsed(distance))['d_m'], distance, delta=0.01)
