"""Export validated, reproducible approach frames and their index."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from config.load import load
from edit.clock import samples
from edit.cues import cues
from edit.schema import validate
from sim.contact import solve
from sim.shape import at
from tools.timeline import R, elapsed


def export(cfg, stage='A', root=Path('build')):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    clock=samples(cfg,stage); contact=solve()
    shots={}; metadata=[]
    frames_path=root/'frames.jsonl'; index_path=root/'index.json'
    temp_frames=None; temp_index=None
    try:
        with tempfile.NamedTemporaryFile('wb',dir=root,delete=False) as out:
            temp_frames=Path(out.name); digest=hashlib.sha256()
            previous=float('-inf')
            for entry in clock:
                t=entry['t_s']; frame=entry['frame']; shot=entry['shot']
                if not previous < t: raise ValueError(f'frame {frame}: time not increasing')
                previous=t
                state=at(0 if frame==0 else contact+t)
                x=max(0,min(1,(t+18)/18)); vapor=0.15*x*x*(3-2*x)
                row={'version':2,'frame':frame,'shot':shot,'phase':'approach','basis':'approx','t_s':t,
                     'd_m':state['d_m'],'v_rel_m_s':state['v_rel_m_s'],
                     'remaining_ref_s':elapsed(2*R)-(0 if frame==0 else contact+t),
                     'bodies':state['bodies'],'effects':{'glow':0,'vapor':vapor,'ejecta':0}}
                validate(row)
                raw=(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
                out.write(raw); digest.update(raw)
                if shot not in shots: shots[shot]=[frame,frame+1]
                else: shots[shot][1]=frame+1
                metadata.append({k:entry[k] for k in ('frame','rate','blur')})
        with temp_frames.open(encoding='utf-8') as stream:
            for meta, cue in zip(metadata, cues(map(json.loads, stream), cfg['fps'])):
                meta['cue'] = cue
        index={'version':2,'stage':stage,'fps':cfg['fps'],'frames_sha256':digest.hexdigest(),'shots':shots,'meta':metadata}
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=root,delete=False) as out:
            temp_index=Path(out.name)
            json.dump(index,out,sort_keys=True,separators=(',',':'),allow_nan=False); out.write('\n')
        os.replace(temp_frames,frames_path); temp_frames=None
        os.replace(temp_index,index_path); temp_index=None
    finally:
        for path in (temp_frames,temp_index):
            if path is not None: path.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--stage',required=True,choices=['A']); p.add_argument('--config',default='config/film.json')
    args=p.parse_args(); export(load(args.config),args.stage)

if __name__=='__main__': main()
