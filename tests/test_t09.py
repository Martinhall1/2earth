import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from config.load import load
from edit.export import export

class ExportTests(unittest.TestCase):
    def test_export_repeat_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); export(load(),root=root)
            raw=(root/'frames.jsonl').read_bytes(); index=(root/'index.json').read_bytes()
            rows=[json.loads(line) for line in raw.splitlines()]
            self.assertEqual(len(rows),1152)
            self.assertGreater(rows[-1]['remaining_ref_s'],0)
            self.assertEqual(rows[-1]['t_s'],0)
            self.assertEqual([rows[i]['shot'] for i in (143,144,287,288,575,576)],['S1','S2','S2','S3','S3','S4'])
            self.assertEqual(json.loads(index)['frames_sha256'],hashlib.sha256(raw).hexdigest())
            subprocess.run([sys.executable,'-B','tools/audit_frames.py','A','--root',str(root)],check=True,capture_output=True)
            export(load(),root=root)
            self.assertEqual(raw,(root/'frames.jsonl').read_bytes()); self.assertEqual(index,(root/'index.json').read_bytes())
    def test_bad_row_preserves_files(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); export(load(),root=root)
            before=[(root/name).read_bytes() for name in ('frames.jsonl','index.json')]
            with patch('edit.export.validate',side_effect=ValueError('bad row')):
                with self.assertRaisesRegex(ValueError,'bad row'): export(load(),root=root)
            self.assertEqual(before,[(root/name).read_bytes() for name in ('frames.jsonl','index.json')])
