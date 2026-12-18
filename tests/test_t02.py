import json
import tempfile
import unittest
from pathlib import Path
from config.load import load, counts, digest


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load()

    def read(self, cfg):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'film.json'
            path.write_text(json.dumps(cfg))
            return load(path)

    def test_defaults_and_fps(self):
        c = counts(self.cfg)
        self.assertEqual([sum(c[:4]), sum(c[:6]), sum(c)], [1152, 1824, 2160])
        self.cfg['fps'] = 30
        self.assertEqual(sum(counts(self.read(self.cfg))), 2700)

    def test_digest(self):
        self.assertEqual(digest(self.cfg), digest(dict(reversed(list(self.cfg.items())))))
        old = digest(self.cfg)
        self.cfg['seed'] += 1
        self.assertNotEqual(old, digest(self.cfg))

    def test_invalid(self):
        cases = [('fps', None), ('preview', [959, 540]), ('shot_seconds', [8, 12, 14, float('nan'), 14, 14, 14]), ('shot_seconds', [8, 12, 14, 0.1, 14, 14, 14]), ('shot_seconds', [0, 12, 14, 14, 14, 14, 14]), ('seed', True)]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                cfg = self.cfg.copy()
                if value is None:
                    del cfg[key]
                else:
                    cfg[key] = value
                with self.assertRaisesRegex(ValueError, key):
                    self.read(cfg)
