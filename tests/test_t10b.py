import copy
import json
import math
import subprocess
import shutil
import unittest
from pathlib import Path
from config.load import load
from edit.clock import samples
from render.camera import pose,R
from render.geometry import vertices_faces

class MultiCameraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[json.loads(x) for x in Path('build/frames.jsonl').read_text().splitlines()]
        cls.meta=json.loads(Path('build/index.json').read_text())['meta']
        cls.cfg=load()

    def test_views_and_reverse_order(self):
        expected={0:'opening',48:'reveal',215:'reverse',322:'high',432:'shoulder',576:'wide',767:'approach',862:'push',863:'contact'}
        for i,name in expected.items(): self.assertEqual(pose(self.rows[i],self.meta[i],self.cfg)['id'],name)
        original=[pose(r,m,self.cfg) for r,m in zip(self.rows,self.meta)]
        self.assertEqual(original,list(reversed([pose(self.rows[i],self.meta[i],self.cfg) for i in reversed(range(len(self.rows)))])))
        for a,b in zip(original,original[1:]):
            if a['id']==b['id']:
                va=[a['position'][j]-a['target'][j] for j in range(3)]
                vb=[b['position'][j]-b['target'][j] for j in range(3)]
                self.assertLess(math.dist(va,vb)/a.get('width',5),0.1)
        for row,p in zip(self.rows,original):
            if p['id'] in ('reveal','high','wide'):
                for body in row['bodies']:
                    x=abs(body['xyz_m'][0]/R); radius=body['axes_m'][0]*(1+body['skew'])/R
                    self.assertLessEqual(x+radius,p['width']/2+1e-6)
            for body in row['bodies']:
                centre=[x/R for x in body['xyz_m']]
                self.assertGreater(math.dist(p['position'],centre),max(body['axes_m'])/R)
                self.assertLess(math.dist(p['position'],centre)+2,100000)
        with self.assertRaises(ValueError): pose(self.rows[0],self.meta[0],self.cfg,'invalid')
        settings=json.loads(Path('config/camera.json').read_text());settings['shoulder_fov_deg']=0
        with self.assertRaises(ValueError): pose(self.rows[0],self.meta[0],self.cfg,settings=settings)
        settings=json.loads(Path('config/camera.json').read_text()); settings['opening_width'][0]=-1
        with self.assertRaises(ValueError): pose(self.rows[0],self.meta[0],self.cfg,settings=settings)

    def test_mesh_tips_and_gap(self):
        push_gaps=[]
        for i in range(767,863):
            row=self.rows[i]; width=pose(row,self.meta[i],self.cfg)['width']
            push_gaps.append((row['d_m']-sum(b['axes_m'][0]*(1+b['skew']) for b in row['bodies']))/width)
        self.assertTrue(all(a>=b-1e-6 for a,b in zip(push_gaps,push_gaps[1:])))
        gaps=[]
        for i in range(863,1152):
            row=self.rows[i]; p=pose(row,self.meta[i],self.cfg)
            tips=[]
            for body in row['bodies']:
                v,_=vertices_faces(body,segments=8,rings=8)
                x=[point[0]+body['xyz_m'][0]/R for point in v]
                tips.append(max(x) if body['id']=='A' else min(x))
            gap=(tips[1]-tips[0])*960/p['width'];gaps.append(gap)
            formula=(row['d_m']-sum(b['axes_m'][0]*(1+b['skew']) for b in row['bodies']))*960/(p['width']*R)
            self.assertAlmostEqual(gap,formula,places=6)
            self.assertGreaterEqual(gap,-1e-5)
        self.assertTrue(40<gaps[0]<50)
        self.assertLess(gaps[-1],1)
        self.assertTrue(all(a>=b-1e-5 for a,b in zip(gaps,gaps[1:])))
        with self.assertRaises(ValueError): vertices_faces(self.rows[0]['bodies'][0],segments=2)

    def test_shoulder_mesh_projection(self):
        for i in range(432,576):
            row=self.rows[i]; p=pose(row,self.meta[i],self.cfg)
            pos=p['position']; f=[p['target'][k]-pos[k] for k in range(3)]
            length=math.sqrt(sum(x*x for x in f)); f=[x/length for x in f]
            horizontal=math.hypot(f[0],f[1]); right=[f[1]/horizontal,-f[0]/horizontal,0]
            up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]]
            bounds=[]
            for body in row['bodies']:
                vertices,_=vertices_faces(body,segments=32,rings=32); xs=[]; ys=[]
                for v in vertices:
                    point=[v[k]+body['xyz_m'][k]/R-pos[k] for k in range(3)]
                    depth=sum(point[k]*f[k] for k in range(3))
                    self.assertGreater(depth,0.01)
                    xs.append(sum(point[k]*right[k] for k in range(3))/depth/math.tan(math.radians(p['fov_deg']/2)))
                    ys.append(sum(point[k]*up[k] for k in range(3))/depth/math.tan(math.radians(p['fov_deg']/2))*16/9)
                bounds.append((min(xs),max(xs),min(ys),max(ys)))
            a,b=bounds
            self.assertLess(a[0],-1); self.assertGreater(a[1],-1)
            self.assertLess(a[1],b[0]); self.assertGreater(b[0],-1); self.assertLess(b[1],1)
            self.assertGreater(b[2],-1); self.assertLess(b[3],1)

    def test_illustrative_reveal(self):
        widths=[]; separations=[]
        for i in range(48,144):
            row=self.rows[i]; view=pose(row,self.meta[i],self.cfg)
            self.assertEqual(view['scale_mode'],'illustrative')
            self.assertGreater(view['display_scale'],1)
            separation=(row['d_m']/R)/view['width']
            diameter=2*view['display_scale']/view['width']
            self.assertGreaterEqual(diameter*360,21.6-0.01)
            self.assertLess(diameter,separation)
            self.assertLess(separation+diameter,1)
            separations.append(separation); widths.append(diameter)
        self.assertTrue(all(a>=b for a,b in zip(separations,separations[1:])))
        self.assertTrue(all(a<=b for a,b in zip(widths,widths[1:])))
        self.assertEqual(pose(self.rows[144],self.meta[144],self.cfg)['display_scale'],1)
        self.assertEqual(pose(self.rows[48],self.meta[48],self.cfg,'baseline')['display_scale'],1)

    def test_blender_actual_mesh_projection(self):
        script = "import sys,json\nfrom pathlib import Path\nsys.path.insert(0,str(Path.cwd()))\nimport bpy\nfrom bpy_extras.object_utils import world_to_camera_view\nfrom config.load import load\nfrom render.scene import build\nrows=[json.loads(x) for x in Path('build/frames.jsonl').read_text().splitlines()]\nmeta=json.loads(Path('build/index.json').read_text())['meta']\nfor i in (863,1151):\n scene=build(rows[i],meta[i],load(),'preview'); bpy.context.view_layer.update()\n a=bpy.data.objects['A']; b=bpy.data.objects['B']\n ax=max(world_to_camera_view(scene,scene.camera,a.matrix_world @ v.co).x for v in a.data.vertices)\n bx=min(world_to_camera_view(scene,scene.camera,b.matrix_world @ v.co).x for v in b.data.vertices)\n gap=(bx-ax)*960\n assert (40<gap<50) if i==863 else (-0.01<gap<1)\n"
        result=subprocess.run([shutil.which('blender'),'-b','-t','2','--python-exit-code','1','--python-expr',script],capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_30_fps(self):
        from sim.shape import at
        from sim.contact import solve
        cfg=copy.deepcopy(self.cfg);cfg['fps']=30; clock=samples(cfg,'A'); contact=solve()
        for entry in clock:
            row=at(max(0,contact+entry['t_s']));row.update(frame=entry['frame'],shot=entry['shot'],t_s=entry['t_s'])
            p=pose(row,entry,cfg)
            self.assertTrue(all(math.isfinite(x) for x in p['position']))
            if entry['frame'] in (60,179): self.assertEqual(p['scale_mode'],'illustrative')
            if entry['frame']==180: self.assertEqual(p['display_scale'],1)
