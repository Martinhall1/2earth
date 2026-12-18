import json
import tempfile
import unittest
from pathlib import Path
from config.load import load
from edit.export import export
from edit.cues import cues


class CueTests(unittest.TestCase):
    def test_export(self):
        for fps in (24, 30):
            with self.subTest(fps=fps), tempfile.TemporaryDirectory() as folder:
                cfg = load()
                cfg['fps'] = fps
                root = Path(folder)
                export(cfg, root=root)
                meta = json.loads((root/'index.json').read_text())['meta']
                rows = list(map(json.loads, (root/'frames.jsonl').read_text().splitlines()))
                cards = [r['t_s'] for r,m in zip(rows,meta)
                         if (m['cue'] or {}).get('kind') == 'chapter'
                         and m['cue']['source'] == r['frame']]
                self.assertEqual(cards[1:], [-2592000,-604800,-86400,-21600,-3600,-600])
                self.assertEqual(meta[32*fps-1]['cue']['text'], '01:00')
                self.assertEqual(meta[36*fps-1]['cue']['text'], '00:10')
                self.assertLess(meta[-1]['rate'], 1)
                self.assertIsNone(meta[-1]['cue'])
                for i in range(32*fps-1,len(rows)-1):
                    cue = meta[i]['cue']
                    self.assertEqual(cue['slow'], rows[i]['t_s'] >= -10)
                    self.assertNotEqual(cue['text'], '00:00')
                self.assertEqual(meta[-2]['cue']['text'], '00:01')

    def test_post_contact(self):
        labels = list(cues([dict(frame=i,t_s=t) for i,t in enumerate([0,1,600,3600,14400])],24))
        self.assertEqual(labels[:2],[None,None])
        self.assertEqual(labels[2]['text'],'碰撞后 10 分钟')
        self.assertTrue(all('km' not in c for c in labels[2:]))
