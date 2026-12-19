import hashlib
import math
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from delivery.preview import ROOT, context, validate, interval, encode
from render.overlay import labels,layer,presentation

class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        for name in ('config','render','assets'):shutil.copytree(ROOT/name,cls.root/name,ignore=shutil.ignore_patterns('__pycache__'))
        (cls.root/'build/preview/png').mkdir(parents=True)
        for name in ('frames.jsonl','index.json'):shutil.copy(ROOT/'build'/name,cls.root/'build'/name)
        cls.ctx=context(cls.root)
        cfg,lines,index,base=cls.ctx
        from render.camera import pose
        data=(ROOT/'reviews/T12/contact.png').read_bytes()
        for i in range(1056,1152):
            view=pose(json.loads(lines[i]),index['meta'][i],cfg,'B');h=base.copy();h.update(json.dumps({'scale_mode':view['scale_mode'],'display_scale':view['display_scale']},sort_keys=True,separators=(',',':')).encode())
            p=cls.root/f'build/preview/png/{i:06d}.png';p.write_bytes(data)
            p.with_suffix('.json').write_text(json.dumps(dict(frame=i,profile='preview',width=960,height=540,row_sha256=hashlib.sha256(lines[i]).hexdigest(),png_sha256=hashlib.sha256(data).hexdigest(),recipe_sha256=h.hexdigest(),scale_mode=view['scale_mode'],display_scale=view['display_scale'])))
        (cls.root/'build/preview/png/001152.png').write_bytes(data)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_precise_segment_with_following_frame(self):
        output=encode(44,48,root=self.root)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(output)]))['streams'][0]
        self.assertEqual(int(info['nb_read_frames']),96);self.assertEqual(info['r_frame_rate'],'24/1');self.assertEqual(float(info['duration']),4)
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(output),'-f','null','-'],check=True)
        self.assertEqual(len(list((self.root/'build/overlay/1056-1152').glob('*.png'))),96)

    def test_empty_and_missing_middle_and_stale_recipe(self):
        for a,b in ((44,44),(48,44),(-1,4),(0,float('nan')),(48,49)):
            with self.assertRaises(ValueError):interval(a,b,24,1152)
        path=self.root/'build/preview/png/001100.png';data=path.read_bytes();path.unlink()
        try:
            with self.assertRaises(FileNotFoundError):encode(44,48,root=self.root)
        finally:path.write_bytes(data)
        side=path.with_suffix('.json');data=side.read_bytes();obj=json.loads(data);obj['recipe_sha256']='0'*64;side.write_text(json.dumps(obj))
        try:
            with self.assertRaisesRegex(ValueError,'sidecar'):validate(1100,self.ctx,self.root)
        finally:side.write_bytes(data)

    def test_absolute_cues_and_scale_boundaries(self):
        cfg,lines,index,_=self.ctx
        for i in (47,48,57,143,144,767,863,1150,1151):
            from render.camera import pose
            mode=pose(json.loads(lines[i]),index['meta'][i],cfg,'B')['scale_mode']
            shown=presentation(index['meta'][i],index['meta'][i+1] if i+1<len(lines) else None)
            text=labels(shown,{'scale_mode':mode},24,(960,540))
            values=[v[0] for v in text]
            self.assertEqual(any('星球已放大' in v for v in values),48<=i<=143)
            if i==1151:self.assertEqual(text,[])
            if i==863:self.assertIn('距碰撞 00:10',values);self.assertIn('慢放',values)
            if i==767:self.assertIn('距碰撞 01:00',values);self.assertIn('快进',values)
        meta={'frame':57,'rate':100,'cue':{'kind':'chapter','text':'测试','source':57,'km':1,'km_s':2}}
        self.assertEqual(labels(meta,{'scale_mode':'physical'},24,(960,540))[0][-1],0)
        meta['frame']=61;self.assertEqual(labels(meta,{'scale_mode':'physical'},24,(960,540))[0][-1],1)

    def test_forward_interval_boundary_and_changed_configuration(self):
        from edit.export import export
        from config.load import load
        for fps,seconds in ((24,24),(30,24),(30,8),(24,20),(30,20)):
            with self.subTest(fps=fps,seconds=seconds), tempfile.TemporaryDirectory() as d:
                cfg=load();cfg['fps']=fps;cfg['shot_seconds'][3]=seconds;export(cfg,root=Path(d))
                meta=json.loads((Path(d)/'index.json').read_text())['meta']
                boundary=next(i for i,m in enumerate(meta) if (m.get('cue') or {}).get('slow'))
                for i in range(boundary-1,boundary+2):
                    shown=presentation(meta[i],meta[i+1]);text=[v[0] for v in labels(shown,{'scale_mode':'physical'},fps,(960,540))]
                    rate=meta[i+1]['rate']
                    if math.isclose(rate,1,rel_tol=0,abs_tol=1e-9):
                        self.assertFalse(any(v in ('快进','慢放') for v in text))
                    else:self.assertIn('慢放' if rate<1 else '快进',text)
                if seconds==20:
                    for i in range(boundary,len(meta)-1):
                        self.assertTrue(math.isclose(meta[i+1]['rate'],1,rel_tol=0,abs_tol=1e-9))
                        text=labels(presentation(meta[i],meta[i+1]),{'scale_mode':'physical'},fps,(960,540))
                        self.assertEqual(len(text),1,'real-time sequence flickers')
                self.assertEqual(labels(presentation(meta[-1]),{'scale_mode':'physical'},fps,(960,540)),[])
        for i,expected in ((862,'快进'),(863,'慢放'),(864,'慢放')):
            meta=self.ctx[2]['meta'];text=[v[0] for v in labels(presentation(meta[i],meta[i+1]),{'scale_mode':'physical'},24,(960,540))]
            self.assertIn(expected,text)
