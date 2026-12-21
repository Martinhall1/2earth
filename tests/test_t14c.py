import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from render.story_stills import (ROOT, RUN, NAMES, DELIVERY, select,
                                 amplified_vertices, mesh_projection_gap, validate_image)
from render.story_preview import story_rows, display_state, shape_gap, digest
from render.coast_stills import view


class T14CTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=story_rows()
        cls.chosen=select(cls.rows)

    def test_source_selection_and_input_immutable(self):
        before=copy.deepcopy(self.rows)
        chosen=select(self.rows)
        self.assertEqual(tuple(chosen),NAMES)
        self.assertEqual(chosen['02_sky']['t_s'],-30)
        self.assertLess(abs(chosen['03_coast']['t_s']+8),.02)
        self.assertEqual(chosen['06_touch']['t_s'],0)
        for row in chosen.values():
            state=display_state(row)
            self.assertAlmostEqual(state['bodies'][1]['spin_rad']-state['bodies'][0]['spin_rad'],math.pi/2)
            state['bodies'][0]['xyz_m'][0]+=100
        chosen['01_tide']['state']['d_m']=0
        self.assertEqual(self.rows,before)
        with self.assertRaises(ValueError): select([self.chosen['06_touch']])

    def test_vertex_deviation_fixed_centers_and_separation(self):
        row=self.chosen['01_tide']
        for m in (1,3,5):
            gap=mesh_projection_gap(row['state'],5.25,480,m)
            self.assertGreater(gap,3)
            self.assertAlmostEqual(gap,shape_gap(row['state'],m)*480/5.25,places=10)
        for body in row['state']['bodies']:
            from render.geometry import vertices_faces
            base,_=vertices_faces(dict(body,axes_m=[6371000]*3,skew=0))
            real,_=amplified_vertices(body,1)
            amplified,_=amplified_vertices(body,5)
            for s,v,a in zip(base[::257],real[::257],amplified[::257]):
                for x,y,z in zip(s,v,a): self.assertAlmostEqual(z-x,5*(y-x))
        with self.assertRaises(ValueError): amplified_vertices(body,2)

    def test_view_normal_direction_scale_and_camera(self):
        row=self.chosen['02_sky']; v=view(row)
        n=v['normal']; d=row['state']['d_m']/6371000
        relative=(d-n[0],-n[1],0)
        dot=sum(a*b for a,b in zip(n,relative))
        horizontal=math.sqrt(sum(x*x for x in relative)-dot*dot)
        self.assertAlmostEqual(v['companion'][2]/6371,dot)
        self.assertAlmostEqual(v['companion'][1]/6371,horizontal)
        self.assertAlmostEqual(v['companion_elevation_deg'],math.degrees(math.atan2(dot,horizontal)))
        self.assertAlmostEqual(v['spherical_diameter_deg'],math.degrees(2*math.asin(1/math.sqrt(sum(x*x for x in relative)))))
        self.assertEqual(v['fov_deg'],74)
        self.assertLess(v['fov_deg'],v['spherical_diameter_deg'])
        self.assertLess(view(row,True)['position'][2],v['position'][2])

    def test_fixed_projection_seam_and_physical_contact(self):
        rows=[min([r for r in self.rows if r.get('state')],key=lambda r:abs(r['t_s']-t)) for t in (-.11,-.1,0)]
        gaps=[mesh_projection_gap(r['state'],1.25,480) for r in rows]
        self.assertGreater(gaps[0],gaps[1]); self.assertGreater(gaps[1],gaps[2])
        self.assertLess(abs(gaps[-1]),1e-6)
        self.assertLess(abs(shape_gap(rows[-1]['state'])*6371000),.001)
        with self.assertRaises(ValueError): mesh_projection_gap(rows[0]['state'],0)

    def test_missing_and_pure_image_rejected(self):
        with TemporaryDirectory() as temp:
            path=Path(temp)/'pure.png'
            with self.assertRaises(ValueError): validate_image(path)
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s=64x36',
                            '-frames:v','1','-threads','1',str(path)],check=True)
            with self.assertRaises(ValueError): validate_image(path)

    def test_six_originals_and_provenance(self):
        for name,row in self.chosen.items():
            path=DELIVERY/(name+'.png')
            self.assertTrue(validate_image(path,(960,540)))
            report=(DELIVERY/'README.md').read_text()
            metadata=json.loads(report.split('<!-- T14C_METADATA\n',1)[1].split('\n-->',1)[0])
            info=metadata[name]
            self.assertEqual(info['state_sha256'],digest(row['state']))
            self.assertEqual(info['source_frame'],row['frame'])
            self.assertEqual(info['raw_png_sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual((info['engine'],info['device'],info['denoising']),('CYCLES','CPU',False))
            self.assertEqual(len(info['render_log_sha256']),64)
        for name in ('shape.jpg','seam.jpg','contact_sheet.jpg'):
            self.assertTrue(validate_image(DELIVERY/name))

    def test_real_blender_subprocess(self):
        # Keep this test separate from the six final provenance sidecars.
        code="""import sys
sys.path.insert(0,'.')
from render.story_stills import select,render_one,RUN
from render.story_preview import digest
row=select()['06_touch']; before=digest(row)
render_one('06_touch',row,RUN/'test-real.png',(480,270),2)
assert digest(row)==before
"""
        result=subprocess.run(['blender','-b','-t','4','--python-expr',code],cwd=ROOT,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout)
        info=json.loads((RUN/'test-real.json').read_text())
        self.assertEqual(info['engine'],'CYCLES')
        self.assertEqual(info['device'],'CPU')
        self.assertFalse(info['denoising'])
        self.assertGreater(info['render_seconds'],0)
        self.assertTrue(validate_image(RUN/'test-real.png',(480,270)))


if __name__=='__main__': unittest.main()
