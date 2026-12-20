import copy
import json
import math
from pathlib import Path
import subprocess
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from edit.story import compile_story
from render.story_preview import (select_frames, display_state, shape_row, shape_gap,
                                   countdown, write_plan, digest, ROOT)
from render.story_ground import ground_view, validate_ground_view


class T14BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = compile_story(json.loads(Path('config/story.json').read_text()))

    def test_windows_and_order(self):
        chosen = select_frames(self.rows)
        self.assertEqual(len(chosen), 144)
        for segment in range(6):
            rows = chosen[segment*24:(segment+1)*24]
            ids = [r['frame'] for r in rows]
            self.assertEqual(ids, sorted(set(ids)))
            self.assertEqual(ids[-1] - ids[0], 47)
            source = [r for r in self.rows if r['shot'] == rows[0]['shot']]
            self.assertEqual(ids[0], source[0 if segment == 0 else -48]['frame'])
            self.assertEqual(ids[-1], source[47 if segment == 0 else -1]['frame'])

    def test_missing_and_short_segment_fail(self):
        with self.assertRaises(ValueError): select_frames(self.rows, ['missing'])
        with self.assertRaises(ValueError): select_frames(self.rows[:47], ['release'])
        for count in (0, 1, 49, True):
            with self.assertRaises(ValueError): select_frames(self.rows, per_segment=count)

    def test_state_copy_spin_direction_phase_and_cloud_input(self):
        chosen = select_frames(self.rows)
        before = copy.deepcopy(chosen)
        spins = []
        for row in chosen:
            state = display_state(row)
            spins.append(state['bodies'][0]['spin_rad'])
            self.assertAlmostEqual(state['bodies'][1]['spin_rad'] - state['bodies'][0]['spin_rad'], math.pi / 2)
            state['bodies'][0]['xyz_m'][0] += 1
        self.assertEqual(chosen, before)
        self.assertEqual(spins, sorted(spins))
        for segment in range(6):
            local = spins[segment*24:(segment+1)*24]
            self.assertTrue(all(0 <= b-a <= math.radians(24)*3/24 + 1e-9 for a,b in zip(local, local[1:])))

    def test_shape_is_vertex_deviation_and_no_early_overlap(self):
        from render.geometry import vertices_faces
        row = shape_row(self.rows)
        self.assertGreater(shape_gap(row['state'], 3), .025)
        for m in (1, 2, 3):
            right, left = [], []
            for b in row['state']['bodies']:
                physical, _ = vertices_faces(b)
                sphere, _ = vertices_faces(dict(b, axes_m=[6371000]*3, skew=0))
                amplified = [[s + m*(v-s) for s,v in zip(a,p)] for a,p in zip(sphere,physical)]
                x = [v[0] + b['xyz_m'][0]/6371000 for v in amplified]
                right.append(max(x)); left.append(min(x))
            self.assertGreater(left[1] - right[0], 0)
        for r in select_frames(self.rows)[:-1]:
            self.assertGreater(shape_gap(r['state']), 0)
        self.assertLess(abs(shape_gap(select_frames(self.rows)[-1]['state'])), 1e-8)

    def test_countdown_ceil_and_contact_clear(self):
        self.assertEqual(countdown(-.10001), '00.11')
        self.assertEqual(countdown(-.1), '00.10')
        self.assertEqual(countdown(-.0001), '00.01')
        self.assertIsNone(countdown(0))
        chosen = [r for r in select_frames(self.rows) if -60 <= r['t_s'] < 0]
        values = [float(countdown(r['t_s'])) for r in chosen]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertEqual(select_frames(self.rows)[-1]['t_s'], 0)

    def test_ground_scale_relative_geometry_and_rotation(self):
        row = next(r for r in self.rows if r['shot'] == 'sky')
        view = ground_view(row)
        self.assertTrue(validate_ground_view(view))
        d = math.sqrt(sum(v*v for v in view['companion'])) / 6371
        self.assertAlmostEqual(math.sin(view['angular_radius_rad']), 1/d)
        shifted = dict(row, display_spin_a_rad=row['display_spin_a_rad']+.01)
        self.assertNotEqual(view['normal'], ground_view(shifted)['normal'])
        with self.assertRaises(ValueError): validate_ground_view({})

    def test_plan_maps_immutable_state(self):
        with TemporaryDirectory() as temp:
            plan = write_plan(Path(temp)/'plan')
            mapped = [json.loads(x) for x in plan.read_text().splitlines()]
            self.assertEqual(len(mapped),144)
            self.assertEqual(mapped[-1]['source_frame'],1439)
            for mapping,row in zip(mapped,select_frames(self.rows)):
                self.assertEqual(mapping['state_sha256'], digest(row['state']))
                self.assertEqual(mapping['window'][1]-mapping['window'][0],47)

    def test_failed_encoder_keeps_previous_delivery(self):
        from delivery import story_preview
        with TemporaryDirectory() as temp, patch.object(story_preview,'ROOT',Path(temp)):
            root = Path(temp)
            frames = root/'build/story/frames'; frames.mkdir(parents=True)
            for i in range(144): (frames/f'{i:06d}.png').write_bytes(b'x')
            source = root/'plan'; source.write_text('{}\n'*144)
            out = root/'preview.mp4'; out.write_bytes(b'previous')
            with patch.object(story_preview,'_run',side_effect=subprocess.CalledProcessError(1,'ffmpeg')):
                with self.assertRaises(subprocess.CalledProcessError): story_preview.encode(out,source)
            self.assertEqual(out.read_bytes(),b'previous')

    def test_real_blender_renderer_subprocess(self):
        result = subprocess.run(['blender','-b','-t','4','--python','render/story_preview.py','--','--render','0'],
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
        self.assertEqual(result.returncode,0,result.stdout)
        info = json.loads((ROOT/'build/story/rework/raw/000000.json').read_text())
        self.assertEqual((info['engine'],info['device'],info['denoising']),('CYCLES','CPU',False))
        self.assertGreater(info['render_seconds'],0)
        self.assertIn('T14B_RENDER_FINISHED',(ROOT/'build/story/rework/logs/000000.log').read_text())


if __name__ == '__main__': unittest.main()
