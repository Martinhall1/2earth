"""Preflight original PNG caches, then compose absolute-frame overlays and encode."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
from config.load import load
from render.camera import pose
from render.overlay import layer,presentation

ROOT=Path(__file__).resolve().parents[1]
RENDER_FILES=('config/film.json','config/load.py','render/main.py','render/scene.py','render/look.py','render/camera.py','render/geometry.py','render/surface.py','assets/continents.json','assets/earth/daymap.jpg','assets/earth/specular.jpg','assets/earth/normal.jpg','assets/earth/clouds.jpg','config/camera.json')


def recipe(root=ROOT):
    h=hashlib.sha256()
    for name in sorted(RENDER_FILES): h.update(name.encode()+b'\0'+(root/name).read_bytes()+b'\0')
    tree=ast.parse((root/'render/scene.py').read_text())
    samples=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SAMPLES' for t in n.targets))
    h.update(json.dumps({'backend':'CYCLES_CPU','samples':samples,'denoise':False,'particles':False,'camera':'B','profile':'preview'},sort_keys=True,separators=(',',':')).encode())
    return h


def context(root=ROOT):
    raw=(root/'build/frames.jsonl').read_bytes();index=json.loads((root/'build/index.json').read_text());cfg=load(str(root/'config/film.json'))
    if hashlib.sha256(raw).hexdigest()!=index['frames_sha256']:raise ValueError('frame data digest mismatch')
    lines=raw.splitlines(keepends=True)
    if len(lines)!=len(index['meta']) or index['fps']!=cfg['fps']:raise ValueError('index mismatch')
    return cfg,lines,index,recipe(root)


def validate(i,ctx,root=ROOT):
    cfg,lines,index,base=ctx
    if not 0<=i<len(lines):raise ValueError('frame outside exported stage')
    row=json.loads(lines[i]);meta=index['meta'][i]
    if row['frame']!=i or meta['frame']!=i:raise ValueError('absolute frame mismatch')
    path=root/f'build/preview/png/{i:06d}.png';side=json.loads(path.with_suffix('.json').read_text());data=path.read_bytes()
    view=pose(row,meta,cfg,'B');h=base.copy();h.update(json.dumps({'scale_mode':view['scale_mode'],'display_scale':view['display_scale']},sort_keys=True,separators=(',',':')).encode())
    expected={'frame':i,'profile':'preview','width':cfg['preview'][0],'height':cfg['preview'][1],'row_sha256':hashlib.sha256(lines[i]).hexdigest(),'png_sha256':hashlib.sha256(data).hexdigest(),'recipe_sha256':h.hexdigest(),'scale_mode':view['scale_mode'],'display_scale':view['display_scale']}
    if any(side.get(k)!=v for k,v in expected.items()):raise ValueError(f'stale or invalid sidecar: {i}')
    if data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',data[16:24])!=tuple(cfg['preview']):raise ValueError(f'PNG dimensions: {i}')
    return side


def interval(start,end,fps,total):
    if not all(math.isfinite(x) for x in (start,end)) or start<0 or end<=start:raise ValueError('empty or invalid interval')
    a,b=round(start*fps),round(end*fps)
    if b<=a or b>total:raise ValueError('empty or unexported interval')
    return a,b


def encode(start,end,output=None,root=ROOT):
    ctx=context(root);cfg,lines,index,_=ctx;a,b=interval(start,end,cfg['fps'],len(lines))
    sides=[validate(i,ctx,root) for i in range(a,b)] # Reject all bad inputs before encoding.
    folder=root/f'build/overlay/{a}-{b}';folder.mkdir(parents=True,exist_ok=True)
    for i,side in zip(range(a,b),sides):
        shown=presentation(index['meta'][i],index['meta'][i+1] if i+1<len(lines) else None)
        src=layer(shown,side,cfg['fps'],cfg['preview'],root/'build/overlay/layers')
        shutil.copyfile(src,folder/f'{i:06d}.png')
    output=Path(output) if output else root/('build/approach-short.mp4' if (start,end)==(44,48) else 'build/approach.mp4')
    output.parent.mkdir(parents=True,exist_ok=True);temporary=output.with_suffix('.partial.mp4')
    try:
        subprocess.run(['ffmpeg','-v','error','-framerate',str(cfg['fps']),'-start_number',str(a),'-i',str(root/'build/preview/png/%06d.png'),'-framerate',str(cfg['fps']),'-start_number',str(a),'-i',str(folder/'%06d.png'),'-filter_complex_threads','1','-filter_complex','[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p[v]','-map','[v]','-frames:v',str(b-a),'-r',str(cfg['fps']),'-c:v','libx264','-threads','4','-crf','18','-preset','medium','-movflags','+faststart','-y',str(temporary)],check=True)
        temporary.replace(output)
    finally:
        if temporary.exists():temporary.unlink()
    print(f'{a}..{b-1}: {b-a} frames -> {output}')
    return output


def stage_bounds(ctx, stage):
    if stage != 'A':raise ValueError('unsupported preview stage')
    cfg,lines,index,_=ctx
    end=0
    for name in ('S1','S2','S3','S4'):
        span=index['shots'].get(name)
        if not isinstance(span,list) or len(span)!=2 or not all(type(v) is int for v in span) or span[0]!=end or span[1]<=end:
            raise ValueError('missing or noncontiguous A shot ranges')
        end=span[1]
    if end>len(lines):raise ValueError('stage exceeds exported frame data')
    if index.get('stage')=='A' and end!=len(lines):raise ValueError('unassigned frames in pure A export')
    return 0,end/cfg['fps']


def main(argv=None):
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--stage',choices=('A',));group.add_argument('--start',type=float)
    p.add_argument('--end',type=float);p.add_argument('--output',type=Path)
    a=p.parse_args(argv)
    if a.stage:
        if a.end is not None:p.error('--end is incompatible with --stage')
        start,end=stage_bounds(context(),a.stage)
    else:
        if a.end is None:p.error('--end is required with --start')
        start,end=a.start,a.end
    encode(start,end,a.output)

if __name__=='__main__':main()
