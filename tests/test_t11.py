import hashlib
import json
from pathlib import Path
import shutil
import struct
import zlib
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BLENDER=shutil.which('blender')

def pixel_digest(path):
    data=path.read_bytes(); index=8; chunks=[]
    while index<len(data):
        size=struct.unpack('>I',data[index:index+4])[0]
        if data[index+4:index+8]==b'IDAT': chunks.append(data[index+8:index+8+size])
        index+=size+12
    return hashlib.sha256(zlib.decompress(b''.join(chunks))).hexdigest()


class SurfaceTests(unittest.TestCase):
    def test_mesh_uv_material_and_contact(self):
        script='''import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import bpy
from render.surface import mesh, uv_direction, land_at, material, expand_dateline
from render.geometry import vertices_faces
from render.scene import build
from bpy_extras.object_utils import world_to_camera_view
from config.load import load
polygons=json.loads(Path('assets/continents.json').read_text())['polygons']
assert not land_at(179,0,polygons) and not land_at(-179,0,polygons)
crossing=expand_dateline([[170,-10],[-170,-10],[-170,10],[170,10]])
assert land_at(179,0,crossing) and land_at(-179,0,crossing) and not land_at(0,0,crossing)
assert land_at(20,0,polygons) and land_at(-100,40,polygons)
for x,y,expected in [(1,0,.5),(0,1,.75),(-1,0,0),(0,-1,.25)]:
 assert abs(uv_direction(x,y,0,0)[0]-expected)<1e-9
 assert abs(uv_direction(x,y,0,2*math.pi)[0]-expected)<1e-9 or abs(uv_direction(x,y,0,2*math.pi)[0]-expected-1)<1e-9
assert abs(uv_direction(0,1,0,math.pi/2)[0]-.5)<1e-9
for xy in ((1,0),(0,1),(-1,0),(0,-1)):
 u0=uv_direction(*xy,0,0)[0];u1=uv_direction(*xy,0,math.pi/2)[0]
 assert abs(((u1-u0)%1)-.75)<1e-9
rows=[json.loads(line) for line in Path('build/frames.jsonl').read_text().splitlines()]
index=json.loads(Path('build/index.json').read_text())
for original in rows[-1]['bodies']:
 for spin in (0, math.pi/2):
  body=dict(original,spin_rad=spin); marker=mesh(body); direction=1 if body['id']=='A' else -1
  for i,j,x,y in ((96 if direction==1 else 0,0,1,0),(0 if direction==1 else 96,0,-1,0),(48,0,0,1),(48,48,0,-1)):
   vertex=i*96+j; expected=uv_direction(x,y,0,spin)[0]
   actual=[marker.uv_layers.active.data[l.index].uv.x%1 for l in marker.loops if l.vertex_index==vertex]
   assert actual and all(min(abs(value-expected),1-abs(value-expected))<1e-5 for value in actual), (body['id'],spin,x,y,actual,expected)
for body in rows[-1]['bodies']:
 m=mesh(body); verts,faces=vertices_faces(body)
 assert len(m.vertices)==len(verts) and len(m.polygons)==len(faces)
 for i in (0,95,4608,len(verts)-1):
  assert max(abs(m.vertices[i].co[j]-verts[i][j]) for j in range(3))<1e-6
 for face in m.polygons:
  u=[m.uv_layers.active.data[k].uv.x for k in face.loop_indices]
  assert max(u)-min(u)<=.50001
mat=material(); img=mat.node_tree.nodes['Daymap'].image; from tools.check_earth import sample; ocean=sample(img,-140,0); land=sample(img,15,24); assert img.size[:]==(8192,4096) and ocean[2]>ocean[0] and land[0]>land[2]; assert mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].is_linked
scene=build(rows[-1],index['meta'][-1],load(),'preview');bpy.context.view_layer.update()
a=bpy.data.objects['A'];b=bpy.data.objects['B']
ax=max(world_to_camera_view(scene,scene.camera,a.matrix_world @ v.co).x for v in a.data.vertices)
bx=min(world_to_camera_view(scene,scene.camera,b.matrix_world @ v.co).x for v in b.data.vertices)
assert -0.01<(bx-ax)*960<1
scene=build(rows[48],index['meta'][48],load(),'preview');bpy.context.view_layer.update()
a=bpy.data.objects['A']; assert max(v.co.x for v in a.data.vertices)>2
print('surface checks passed')
'''
        result=subprocess.run([BLENDER,'-b','-t','2','--python-exit-code','1','--python-expr',script],cwd=ROOT,capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('surface checks passed',result.stdout)

    def test_asset_changes_recipe(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('config','render','assets'):
                shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__'))
            (root/'build').mkdir()
            for name in ('frames.jsonl','index.json'): shutil.copy(ROOT/'build'/name,root/'build'/name)
            cmd=[BLENDER,'-b','-t','4','--python-exit-code','1','-P',str(root/'render/main.py'),'--','--frames','47,215','--profile','preview']
            for turn in range(2):
                result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=120)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                side=json.loads((root/'build/preview/png/000047.json').read_text())
                if turn==0:
                    first=side['recipe_sha256']
                    original={i:pixel_digest(root/f'build/preview/png/{i:06d}.png') for i in (47,215)}
                    cmd[cmd.index('47,215')]='215,47'
                    asset=root/'assets/continents.json'; obj=json.loads(asset.read_text());obj['description']+=' test';asset.write_text(json.dumps(obj))
                else:
                    self.assertNotEqual(first,side['recipe_sha256'])
                    self.assertEqual(original,{i:pixel_digest(root/f'build/preview/png/{i:06d}.png') for i in (47,215)})
