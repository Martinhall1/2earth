import subprocess
import unittest
from unittest.mock import patch
from tools import preflight


class PreflightTests(unittest.TestCase):
    def test_actual_toolchain(self):
        results = preflight.run()
        self.assertTrue(all(x['ok'] for x in results), results)

    def test_missing_marker(self):
        with patch('tools.preflight.subprocess.run') as run:
            run.return_value.stdout = 'no marker'
            result = preflight.run()
        self.assertFalse(next(x for x in result if x['name'] == 'blender bpy')['ok'])

    def test_encoder_unavailable(self):
        original = preflight.subprocess.run
        def fake(args, **kwargs):
            if 'libx264' in args:
                raise subprocess.CalledProcessError(1, args)
            return original(args, **kwargs)
        with patch('tools.preflight.subprocess.run', side_effect=fake):
            self.assertEqual(preflight.main(), 1)

    def test_timeout(self):
        with patch('tools.preflight.subprocess.run', side_effect=subprocess.TimeoutExpired('tool', 60)):
            self.assertFalse(all(x['ok'] for x in preflight.run()))

    def test_space_in_paths(self):
        seen = []
        original = preflight.subprocess.run
        def record(args, **kwargs):
            seen.extend(args)
            return original(args, **kwargs)
        with patch('tools.preflight.subprocess.run', side_effect=record):
            result = preflight.run()
        self.assertTrue(all(x['ok'] for x in result), result)
        self.assertTrue(any('test video.mp4' in s for s in seen))
