"""Blender subprocess tests for T12 without changing T11B's baseline contract."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class LookTests(unittest.TestCase):
    def run_blender(self,code):
        prefix="import sys,json;from pathlib import Path;sys.path.insert(0,str(Path.cwd()));import bpy;from render.scene import build;from config.load import load;rows=[json.loads(s) for s in Path('build/frames.jsonl').read_text().splitlines()];meta=json.loads(Path('build/index.json').read_text())['meta'];cfg=load();"
        result=subprocess.run([shutil.which('blender'),'-b','-t','2','--python-exit-code','1','--python-expr',prefix+code],cwd=ROOT,capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_fixed_look_layers_and_contact(self):
        self.run_blender('''
from render.camera import pose
for frame in (47,107,863,1151):
 s=build(rows[frame],meta[frame],cfg,'preview',mode='B')
 assert s.render.engine=='CYCLES' and s.cycles.device=='CPU' and not s.cycles.use_denoising
 assert s.cycles.seed==42 and s.view_settings.exposure==0
 assert s.world.node_tree.nodes['Near Black'].inputs['Color'].default_value[0]<.001
 assert abs(s.world.node_tree.nodes['Ambient Fill'].inputs['Strength'].default_value-.24)<1e-6
 sun=next(o for o in s.objects if o.type=='LIGHT');assert tuple(sun.location)==(-4,-6,8)
 for body in rows[frame]['bodies']:
  base=bpy.data.objects[body['id']];cloud=bpy.data.objects[body['id']+'Clouds'];air=bpy.data.objects[body['id']+'Atmosphere']
  assert base.location==cloud.location==air.location
  assert base.data.uv_layers['Geography'].data[500].uv==cloud.data.uv_layers['Geography'].data[500].uv
  for a,b in zip(base.data.vertices,cloud.data.vertices):
   assert a.co.x==b.co.x and abs(a.co.y*1.0008-b.co.y)<1e-5
  tex=cloud.data.materials[0].node_tree.nodes['Cloud Coverage'];assert tex.image.colorspace_settings.name=='Non-Color'
  assert tuple(tex.image.size)==(8192,4096)
  assert not any(n.type=='EMISSION' for n in air.data.materials[0].node_tree.nodes)
 assert abs(bpy.data.materials['EarthSurface'].node_tree.nodes['Overspeed Average'].inputs[0].default_value-(.12 if meta[frame]['blur'] else 0))<1e-6
s=build(rows[47],meta[47],cfg,'preview',mode='B',clouds=False)
assert not any(o.name.endswith('Clouds') for o in s.objects)
s=build(rows[47],meta[47],cfg,'preview')
assert not s.world.use_nodes
assert not any(o.name.endswith(('Clouds','Atmosphere')) for o in s.objects)
mat=bpy.data.materials['EarthSurface']
assert next(l for l in mat.node_tree.links if l.to_socket==mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']).from_node.name=='Daymap'
s=build(rows[47],meta[47],cfg,'preview',mode='B')
assert s.world.use_nodes
assert next(l for l in mat.node_tree.links if l.to_socket==mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']).from_node.name=='Overspeed Average'
''')

    def test_invalid_exported_effects_rejected(self):
        self.run_blender('''
from render.look import apply
for field,value in (('vapor',-1),('vapor',1.1),('blur',1)):
 row=json.loads(json.dumps(rows[47]));m=dict(meta[47])
 if field=='blur':m[field]=value
 else:row['effects'][field]=value
 try:apply(row,m,'preview')
 except ValueError:pass
 else:raise AssertionError('invalid effect accepted')
try:apply(rows[47],meta[47],'bad')
except ValueError:pass
else:raise AssertionError('invalid profile accepted')
''')
