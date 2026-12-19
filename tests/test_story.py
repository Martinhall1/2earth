import json
import math
from pathlib import Path
import unittest

from edit.story import compile_story


class StoryTest(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path("config/story.json").read_text())

    def test_clock(self):
        frames = compile_story(self.cfg)
        self.assertEqual(len(frames), 2640)
        self.assertEqual([r["frame"] for r in frames if r["t_s"] == 0], [1439])
        self.assertEqual(frames[960]["t_s"], -10)
        self.assertTrue(frames[120]["jump"])
        self.assertTrue(all("state" not in f for f in frames[1440:]))
        for a, b in zip(frames, frames[1:1440]):
            self.assertLess(a["t_s"], b["t_s"])
            angle = b["display_spin_a_rad"] - a["display_spin_a_rad"]
            self.assertTrue(0 <= angle <= math.radians(1) + 1e-10)
        self.assertEqual(b["display_spin_a_rad"], b["state"]["bodies"][0]["spin_rad"])

    def test_long_cut(self):
        self.cfg["shots"][0][2] += 790
        self.assertEqual(len(compile_story(self.cfg)), 900 * 24)

    def test_reject_backwards(self):
        self.cfg["shots"][1][3] = -3000000
        with self.assertRaises(ValueError):
            compile_story(self.cfg)
