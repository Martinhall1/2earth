import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BLENDER=shutil.which('blender')

class EarthTextureTests(unittest.TestCase):
    def test_material_nodes_and_shared_images(self):
        script='''import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import bpy
from render.scene import build
from config.load import load
from tools.check_earth import sample
rows=[json.loads(line) for line in Path('build/frames.jsonl').read_text().splitlines()]
idx=json.loads(Path('build/index.json').read_text())
s=build(rows[47],idx['meta'][47],load(),'preview')
a=bpy.data.objects['A']; b=bpy.data.objects['B']; mat=a.data.materials[0]
assert mat==b.data.materials[0] and mat.name=='EarthSurface'
n=mat.node_tree.nodes; links=mat.node_tree.links
for name,space in (('Daymap','sRGB'),('Specular','Non-Color'),('Normal','Non-Color')):
 tex=n[name]; assert tuple(tex.image.size)==(8192,4096) and tex.image.colorspace_settings.name==space
 assert tex.extension=='EXTEND' and tex.interpolation=='Linear'
 assert len([x for x in bpy.data.images if x.filepath==tex.image.filepath])==1
mask=n['Specular'].image
assert sample(mask,-140,0)[0]>.95 and sample(mask,15,24)[0]<.05
assert n['Water Mask'].interpolation_type=='SMOOTHSTEP'
assert abs(n['Water Mask'].inputs['From Min'].default_value-.2)<1e-6 and abs(n['Water Mask'].inputs['From Max'].default_value-.8)<1e-6
assert n['Geography UV'].uv_map=='Geography'
assert n['Terrain Normal'].space=='TANGENT' and n['Terrain Normal'].uv_map=='Geography'
assert abs(n['Normal Strength'].inputs[1].default_value-.2)<1e-6
assert n['Principled BSDF'].inputs['Normal'].is_linked and n['Principled BSDF'].inputs['Roughness'].is_linked
assert not n['Material Output'].inputs['Displacement'].is_linked
assert not any('cloud' in x.filepath.lower() for x in bpy.data.images)
from render.surface import mesh
from mathutils import Vector
for body in rows[47]['bodies']:
 geometry=mesh(body); geometry.calc_tangents(uvmap='Geography'); uv=geometry.uv_layers.active.data
 target=(.5+85/360,.5+30/180)
 loop=min(geometry.loops,key=lambda l: abs(uv[l.index].uv.x%1-target[0])+abs(uv[l.index].uv.y-target[1]))
 u,v=uv[loop.index].uv; lon=(u-.5)*2*math.pi; lat=(v-.5)*math.pi; phase=lon+body['spin_rad']
 east=Vector((-math.sin(phase),math.cos(phase),0)); north=Vector((-math.sin(lat)*math.cos(phase),-math.sin(lat)*math.sin(phase),math.cos(lat)))
 assert loop.tangent.dot(east)>.99 and (loop.bitangent_sign*loop.normal.cross(loop.tangent)).dot(north)>.99
before=[n[k].image.as_pointer() for k in ('Daymap','Specular','Normal')]
s=build(rows[215],idx['meta'][215],load(),'preview')
assert before==[bpy.data.materials['EarthSurface'].node_tree.nodes[k].image.as_pointer() for k in ('Daymap','Specular','Normal')]
print('texture nodes passed')
'''
        result=subprocess.run([BLENDER,'-b','-t','2','--python-exit-code','1','--python-expr',script],cwd=ROOT,capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('texture nodes passed',result.stdout)

    def test_missing_and_bad_dimensions(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);shutil.copytree(ROOT/'render',root/'render',ignore=shutil.ignore_patterns('__pycache__'))
            assets=root/'assets/earth';assets.mkdir(parents=True)
            shutil.copy(ROOT/'assets/earth/daymap.jpg',assets/'daymap.jpg')
            expr="import sys;sys.path.insert(0,'.');from render.surface import material;material()"
            cmd=[BLENDER,'-b','-t','2','--python-exit-code','1','--python-expr',expr]
            result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=120)
            self.assertNotEqual(result.returncode,0);self.assertIn('missing texture',result.stdout+result.stderr)
            shutil.copy(ROOT/'reviews/T11/surface.png',assets/'daymap.jpg')
            result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=120)
            self.assertNotEqual(result.returncode,0);self.assertIn('8192x4096',result.stdout+result.stderr)
            (assets/'daymap.jpg').write_bytes(b'not a decodable image')
            result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=120)
            self.assertNotEqual(result.returncode,0);self.assertIn('cannot decode',result.stdout+result.stderr)

    def test_texture_changes_recipe(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('config','render','assets'):
                shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__'))
            (root/'build').mkdir()
            for name in ('frames.jsonl','index.json'): shutil.copy(ROOT/'build'/name,root/'build'/name)
            cmd=[BLENDER,'-b','-t','4','--python-exit-code','1','-P',str(root/'render/main.py'),'--','--frames','47','--profile','preview']
            hashes=[]
            for turn in range(2):
                result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=180)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                hashes.append(json.loads((root/'build/preview/png/000047.json').read_text())['recipe_sha256'])
                if turn==0:
                    with (root/'assets/earth/normal.jpg').open('ab') as f: f.write(b'\n')
            self.assertNotEqual(*hashes)
