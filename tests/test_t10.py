import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BLENDER=shutil.which('blender')

class RenderTests(unittest.TestCase):
    def run_render(self, frames, root=ROOT):
        return subprocess.run([BLENDER,'-b','-t','4','--python-exit-code','1','-P',str(root/'render/main.py'),'--','--frames',frames,'--profile','preview','--camera','baseline'],cwd=root,capture_output=True,text=True,timeout=120)

    def test_out_of_order_and_projection(self):
        proc=self.run_render('1151,0')
        self.assertEqual(proc.returncode,0,proc.stderr+proc.stdout)
        for i in (1151,0):
            path=ROOT/f'build/preview/png/{i:06}.png'
            data=path.read_bytes()
            self.assertEqual(struct.unpack('>II',data[16:24]),(960,540))
            info=json.loads(path.with_suffix('.json').read_text())
            self.assertEqual(info['frame'],i)
            self.assertEqual(info['png_sha256'],hashlib.sha256(data).hexdigest())
        expr="import sys; sys.path.insert(0,'.'); import json; from pathlib import Path; from render.scene import build; from config.load import load; from bpy_extras.object_utils import world_to_camera_view; import bpy; rows=Path('build/frames.jsonl').read_text().splitlines(); idx=json.loads(Path('build/index.json').read_text()); " + "exec(\"for i in (1151,0):\\n row=json.loads(rows[i]); s=build(row,idx['meta'][i],load(),'preview','baseline'); bpy.context.view_layer.update(); a=world_to_camera_view(s,s.camera,bpy.data.objects['A'].location); b=world_to_camera_view(s,s.camera,bpy.data.objects['B'].location); assert 0<a.x<b.x<1 and 0<a.y<1 and 0<b.y<1\")"
        result=subprocess.run([BLENDER,'-b','-t','4','--python-exit-code','1','--python-expr',expr],cwd=ROOT,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_invalid_frames(self):
        for frames in ('1152','-1','0,0'):
            with self.subTest(frames=frames): self.assertNotEqual(self.run_render(frames).returncode,0)

    def test_bad_index_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('render','config'):
                shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__'))
            (root/'build').mkdir()
            shutil.copy(ROOT/'build/frames.jsonl',root/'build/frames.jsonl')
            idx=json.loads((ROOT/'build/index.json').read_text()); idx['frames_sha256']='0'*64
            (root/'build/index.json').write_text(json.dumps(idx))
            result=self.run_render('0',root)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('frames_sha256 mismatch',result.stdout+result.stderr)
