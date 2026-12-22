import copy
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from render.story_motion import (ROOT,RUN,DELIVERY,SIZE,BATCHES,select,parameters,require_safe,validate_inputs,sha)
from render.story_preview import story_rows,digest,shape_gap
from render.story_stills import mesh_projection_gap,validate_image
from render.coast_motion import wave_height


class T14DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=story_rows();cls.selected=select(cls.rows)

    def test_mapping_and_immutable_physical_states(self):
        before=copy.deepcopy(self.rows);selected=select(self.rows)
        self.assertEqual([r['frame'] for r in selected],list(range(1004,1028))+list(range(1380,1440)))
        self.assertEqual([i for i,r in enumerate(selected) if r['t_s']==0],[83])
        self.assertTrue(all(a['t_s']<b['t_s'] for a,b in zip(selected,selected[1:])))
        selected[0]['state']['bodies'][0]['spin_rad']=0
        self.assertEqual(self.rows,before)
        self.assertEqual(sorted(set(i for batch in BATCHES for i in batch)),list(range(84)))
        self.assertEqual(sum(map(len,BATCHES)),87)
        with self.assertRaises(ValueError):select(self.rows[:1000])
        broken=copy.deepcopy(self.rows);broken[1380]['t_s']=0
        with self.assertRaises(ValueError):select(broken)

    def test_threefold_safety_and_physical_contact(self):
        early=self.rows[592];require_safe(early,3)
        self.assertAlmostEqual(shape_gap(early['state'],3),.165901654773,places=10)
        with self.assertRaises(ValueError):require_safe(self.selected[-1],3)
        for r in self.selected:require_safe(r)
        gaps=[mesh_projection_gap(r['state'],1.25,384) for r in self.selected[24:]]
        self.assertTrue(all(a>=b for a,b in zip(gaps,gaps[1:])))
        self.assertAlmostEqual(gaps[11],.06356265204,places=8)
        self.assertAlmostEqual(gaps[12],.058114546725,places=8)
        self.assertLess(abs(gaps[-1]),1e-6)
        self.assertLess(abs(shape_gap(self.selected[-1]['state'])*6371000),.001)

    def test_camera_environment_continuity(self):
        p=[parameters(i) for i in range(84)]
        self.assertEqual([i for i,x in enumerate(p) if x['hard_cut']],[24])
        for i in range(25,84):
            a,b=p[i-1],p[i]
            self.assertAlmostEqual(b['environment_seconds']-a['environment_seconds'],1/24)
            self.assertEqual(b['horizontal_width_R'],1.25)
            self.assertEqual(b['camera_position'][0],0)
            self.assertEqual(b['camera_target'],[0,0,0])
            self.assertAlmostEqual(sum(x*x for x in b['camera_position']),144)
            self.assertLess(math.dist(a['camera_position'],b['camera_position']),.011)
        self.assertLess(math.dist(p[35]['camera_position'],p[36]['camera_position']),.011)
        self.assertNotEqual(wave_height(.7,.3,0),wave_height(.7,.3,.5))
        # Track the coherent ridge, independently of sampling noise.
        peaks=[]
        for seconds in (0,.5,.95):
            ys=[-.8+j*.002 for j in range(251)]
            peaks.append(max(ys,key=lambda y:wave_height(.7,y,seconds)))
        self.assertGreater(peaks[0],peaks[1]);self.assertGreater(peaks[1],peaks[2])
        for bad in (-1,84,1.2):
            with self.assertRaises(ValueError):parameters(bad)

    def test_missing_and_pure_rejected(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):validate_inputs(Path(temp))
            path=Path(temp)/'pure.png'
            with self.assertRaises(ValueError):validate_image(path)
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s=64x36','-frames:v','1','-threads','1',str(path)],check=True)
            with self.assertRaises(ValueError):validate_image(path)

    def test_final_provenance_and_decoding(self):
        # Committed evidence must remain verifiable in a checkout without build/.
        infos=[json.loads(line) for line in (DELIVERY/'frames.jsonl').read_text().splitlines()]
        self.assertEqual(len(infos),84)
        for index,(info,row) in enumerate(zip(infos,self.selected)):
            self.assertEqual((info['output_frame'],info['source_frame'],info['t_s'],info['source_shot'],info['local']),
                             (index,row['frame'],row['t_s'],row['shot'],row['local']))
            self.assertEqual(info['state_sha256'],digest(row['state']))
            self.assertEqual(info['input_row_sha256'],digest(row))
            physical=[b['spin_rad'] for b in row['state']['bodies']]
            self.assertEqual(info['physical_spins'],physical)
            self.assertEqual(info['display_spins'],physical)
            self.assertEqual(info['parameters'],parameters(index))
            self.assertEqual(info['shape_multiplier'],1)
            self.assertEqual((info['engine'],info['device'],info['threads'],info['samples'],info['seed'],info['denoising'],info['size']),
                             ('CYCLES','CPU',4,4,42,False,list(SIZE)))
            for name in ('raw_png_sha256','render_log_sha256'):
                self.assertRegex(info[name],r'^[0-9a-f]{64}$')
            self.assertAlmostEqual(info['physical_gap_R'],shape_gap(row['state']))
            if index>=24:
                self.assertAlmostEqual(info['mesh_projected_gap_px'],mesh_projection_gap(row['state'],1.25,384))
                self.assertEqual(info['environment']['phase'],parameters(index)['environment_seconds'])
                self.assertAlmostEqual(info['environment']['mist_uv_drift'],.024*parameters(index)['environment_seconds'])
                self.assertEqual(info['camera']['projection'],'ORTHO')
                self.assertEqual(info['camera']['horizontal_width_R'],1.25)
                for actual,expected in zip(info['camera']['position'],parameters(index)['camera_position']):
                    self.assertAlmostEqual(actual,expected,places=5)
            else:
                self.assertEqual(info['environment']['wave_seconds'],index/24)
                self.assertAlmostEqual(info['environment']['cloud_uv_drift'],.012*index/24)
        probe=json.loads(subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(DELIVERY/'pilot.mp4')],check=True,capture_output=True).stdout)
        self.assertEqual(len(probe['streams']),1);v=probe['streams'][0]
        self.assertEqual((v['width'],v['height'],v['r_frame_rate'],v['nb_read_frames']),(384,216,'24/1','84'))
        self.assertEqual(float(probe['format']['duration']),3.5)
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(DELIVERY/'pilot.mp4'),'-f','null','-'],check=True)
        self.assertTrue(validate_image(DELIVERY/'contact_sheet.jpg'))
        # If any cache evidence exists, require the complete strict audit. Missing
        # or corrupt cache is an error, rather than a reason to bypass auditing.
        if any((RUN/name).exists() for name in ('raw','logs','metadata','batches.json')):
            self.assertEqual(validate_inputs(RUN),infos)
            ledger=json.loads((RUN/'batches.json').read_text())
            self.assertEqual(len(ledger),4)
            self.assertLessEqual(sum(b['wall_seconds'] for b in ledger),600)
            self.assertEqual(sum(len(b['completed']) for b in ledger),87)

    def test_real_blender_subprocess(self):
        # A separate regression render never consumes or overwrites a pilot frame.
        with TemporaryDirectory() as temp:
            code=f"import sys;sys.path.insert(0,'.');from render.story_motion import *;rows=select();row=rows[36];before=digest(row);info=render_one(36,row,{temp!r});assert digest(row)==before;assert info['physical_spins']==[b['spin_rad'] for b in row['state']['bodies']];assert info['camera']['position'][0]==0;import bpy;assert all(abs(max(v.co.x for v in bpy.data.objects[b['id']].data.vertices)-max(v.co.x for v in bpy.data.objects[b['id']+'T14D_Mist'].data.vertices))<1e-9 for b in row['state']['bodies'])"
            result=subprocess.run(['blender','-b','-t','4','--python-exit-code','1','--python-expr',code],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            self.assertEqual(result.returncode,0,result.stdout)
            self.assertTrue(validate_image(Path(temp)/'raw/000036.png',SIZE))


if __name__=='__main__':unittest.main()
