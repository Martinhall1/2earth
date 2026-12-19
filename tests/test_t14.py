import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from delivery.preview import context,stage_bounds,main

class StagePreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ctx=context()

    def test_stage_bounds_ignore_existing_later_stage(self):
        cfg,lines,index,recipe=self.ctx
        later=copy.deepcopy(index);later['stage']='B';later['shots']['S5']=[1152,1200]
        self.assertEqual(stage_bounds((cfg,lines+[b'{}\n']*48,later,recipe),'A'),(0,48))
        self.assertEqual(stage_bounds(self.ctx,'A'),(0,48))

    def test_missing_gapped_and_out_of_range_index(self):
        for kind in ('missing','gap','overrun','bool'):
            cfg,lines,index,recipe=self.ctx;bad=copy.deepcopy(index)
            if kind=='missing':del bad['shots']['S3']
            elif kind=='gap':bad['shots']['S2'][0]+=1
            elif kind=='bool':bad['shots']['S1'][0]=False
            else:bad['shots']['S4'][1]=len(lines)+1
            with self.subTest(kind=kind),self.assertRaises(ValueError):stage_bounds((cfg,lines,bad,recipe),'A')
        with self.assertRaises(ValueError):stage_bounds(self.ctx,'B')
        cfg,lines,index,recipe=self.ctx
        with self.assertRaisesRegex(ValueError,'unassigned'):
            stage_bounds((cfg,lines+[b'{}\n'],index,recipe),'A')

    def test_changed_fps_and_shot_duration_derive_from_index(self):
        from config.load import load
        from edit.export import export
        cfg=load();cfg['fps']=30;cfg['shot_seconds'][:4]=[3,7,8,20]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);export(cfg,root=root)
            index=json.loads((root/'index.json').read_text());lines=(root/'frames.jsonl').read_bytes().splitlines(keepends=True)
            self.assertEqual(len(lines),1140)
            self.assertEqual(stage_bounds((cfg,lines,index,None),'A'),(0,38))

    def test_cli_stage_and_explicit_time_are_exclusive(self):
        with patch('delivery.preview.context',return_value=self.ctx),patch('delivery.preview.encode') as encode:
            main(['--stage','A']);encode.assert_called_once_with(0,48,None)
            encode.reset_mock();main(['--start','44','--end','48']);encode.assert_called_once_with(44,48,None)
        for args in ([],['--stage','A','--start','0','--end','48'],['--stage','A','--end','48'],['--start','0'],['--end','48'],['--stage','C']):
            with self.subTest(args=args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):main(args)
