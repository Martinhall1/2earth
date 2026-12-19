"""Render selected exported frames with auditable metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from config.load import load


def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--frames'); group.add_argument('--all',action='store_true')
    p.add_argument('--profile',choices=('preview','final'),required=True)
    p.add_argument('--camera',choices=('B','baseline'),default='B')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    root=ROOT/'build'; raw=(root/'frames.jsonl').read_bytes(); index=json.loads((root/'index.json').read_text())
    if hashlib.sha256(raw).hexdigest()!=index['frames_sha256']: raise ValueError('index frames_sha256 mismatch')
    lines=raw.splitlines(keepends=True); meta=index['meta']
    if len(meta)!=len(lines): raise ValueError('index meta count mismatch')
    try:
        ids=list(range(len(lines))) if args.all else [int(x) for x in args.frames.split(',')]
    except ValueError as e: raise ValueError('invalid frame number') from e
    if len(ids)!=len(set(ids)) or any(i<0 or i>=len(lines) for i in ids): raise ValueError('duplicate or out of range frame')
    cfg=load(str(ROOT/'config/film.json'))
    from render import scene
    folder=root/args.profile/'png'; folder.mkdir(parents=True,exist_ok=True)
    recipe=hashlib.sha256()
    for path in sorted((ROOT/'config/film.json',ROOT/'config/load.py',ROOT/'render/main.py',ROOT/'render/scene.py',ROOT/'render/look.py',ROOT/'render/camera.py',ROOT/'render/geometry.py',ROOT/'render/surface.py',ROOT/'assets/continents.json',ROOT/'assets/earth/daymap.jpg',ROOT/'assets/earth/specular.jpg',ROOT/'assets/earth/normal.jpg',ROOT/'assets/earth/clouds.jpg',ROOT/'config/camera.json')):
        recipe.update(str(path.relative_to(ROOT)).encode()+b'\0'+path.read_bytes()+b'\0')
    recipe.update(json.dumps({'backend':'CYCLES_CPU','samples':scene.SAMPLES,'denoise':False,'particles':False,'camera':args.camera,'profile':args.profile},sort_keys=True,separators=(',',':')).encode())
    for i in ids:
        row=json.loads(lines[i]); m=meta[i]
        if row['frame']!=i or m['frame']!=i: raise ValueError('frame index mismatch')
        start=time.perf_counter()
        from render.camera import pose
        view=pose(row,m,cfg,args.camera)
        current=scene.build(row,m,cfg,args.profile,args.camera)
        frame_recipe=recipe.copy()
        frame_recipe.update(json.dumps({'scale_mode':view['scale_mode'],'display_scale':view['display_scale']},sort_keys=True,separators=(',',':')).encode())
        output=folder/f'{i:06d}.png'; current.render.filepath=str(output)
        import bpy
        bpy.ops.render.render(write_still=True)
        seconds=time.perf_counter()-start
        info={'frame':i,'profile':args.profile,'width':cfg[args.profile][0],'height':cfg[args.profile][1],
              'row_sha256':hashlib.sha256(lines[i]).hexdigest(),'png_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
              'recipe_sha256':frame_recipe.hexdigest(),'scale_mode':view['scale_mode'],'display_scale':view['display_scale'],'render_seconds':seconds,'ortho_width_R':current.camera.data.ortho_scale}
        (folder/f'{i:06d}.json').write_text(json.dumps(info,sort_keys=True)+'\n')
        print(f'FRAME {i} seconds={seconds:.3f} ortho={current.camera.data.ortho_scale:.6f}',flush=True)

if __name__=='__main__': main()
