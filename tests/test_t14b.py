import unittest
from render.story_preview import select_frames
from edit.story import compile_story
import json

class T14BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=compile_story(json.load(open('config/story.json')))
    def test_selection_is_ordered_and_complete(self):
        rows=select_frames(self.rows); self.assertEqual(len(rows),144)
        self.assertEqual([r['shot'] for r in rows[::24]],['release','tides','sky','coast','gap','touch'])
    def test_contact_is_last_and_countdown_monotonic(self):
        touch=[r for r in self.rows if r['shot']=='touch']; self.assertEqual(touch[-1]['t_s'],0.0)
        vals=[r['t_s'] for r in touch]; self.assertEqual(vals,sorted(vals))
    def test_missing_segment_fails(self):
        with self.assertRaises(ValueError): select_frames(self.rows,['missing'])

if __name__=='__main__': unittest.main()
