"""Generate the low-cost T14B storyboard frames from compile_story data."""
import argparse, json, math, subprocess
from pathlib import Path
from edit.story import compile_story

ROOT = Path(__file__).resolve().parents[1]
SEGMENTS = ('release','tides','sky','coast','gap','touch')

def select_frames(rows, names=SEGMENTS, per_segment=24):
    out=[]
    for name in names:
        src=[r for r in rows if r['shot']==name]
        if not src: raise ValueError('missing shot '+name)
        ids=[round(i*(len(src)-1)/(per_segment-1)) for i in range(per_segment)]
        out.extend(src[i] for i in ids)
    return out

def write_plan(output=ROOT/'build/story/preview.jsonl'):
    cfg=json.loads((ROOT/'config/story.json').read_text()); rows=compile_story(cfg)
    chosen=select_frames(rows)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(''.join(json.dumps({'source_frame':r['frame'],'shot':r['shot'],'t_s':r['t_s'],
        'display_spin_a_rad':r.get('display_spin_a_rad'),'illustrative_spin':r.get('illustrative_spin',False)},allow_nan=False)+'\n' for r in chosen))
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=ROOT/'build/story/preview.jsonl'); args=p.parse_args(); print(write_plan(args.output))
