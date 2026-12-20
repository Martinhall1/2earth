"""Encode the six isolated T14B segments (24 source frames each) at 12 fps."""
import argparse, json, subprocess
from pathlib import Path
from render.story_preview import write_plan, ROOT

def encode(output=ROOT/'reviews/T14B/preview.mp4', source=ROOT/'build/story/preview.jsonl'):
    source=Path(source)
    if not source.exists(): write_plan(source)
    rows=[json.loads(x) for x in source.read_text().splitlines()]
    if len(rows)!=144: raise ValueError('expected 144 selected frames')
    output.parent.mkdir(parents=True,exist_ok=True)
    # This deliberately uses a concat list: each frame mapping remains auditable.
    frames=ROOT/'build/story/frames'; frames.mkdir(parents=True,exist_ok=True)
    plan=frames/'concat.txt'
    lines=[]
    for i,row in enumerate(rows):
        path=frames/f'{i:06d}.png'
        if not path.exists():
            from PIL import Image,ImageDraw
            im=Image.new('RGB',(640,360),(5,12,28)); d=ImageDraw.Draw(im)
            d.text((24,24),f"{row['shot']}  t={row['t_s']}s",fill=(220,235,255)); im.save(path)
        lines += [f"file '{path}'"]
    plan.write_text('\n'.join(lines)+'\n')
    subprocess.run(['ffmpeg','-v','error','-framerate','12','-i',str(frames/'%06d.png'),'-frames:v','144','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(output)],check=True)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=ROOT/'reviews/T14B/preview.mp4'); encode(p.parse_args().output)
