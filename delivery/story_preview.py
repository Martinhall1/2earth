"""Encode the six isolated T14B segments (24 source frames each) at 12 fps."""
import argparse, json, subprocess, tempfile
from tools.check_t14b import verify
from pathlib import Path
from render.story_preview import write_plan, ROOT

def encode(output=ROOT/'reviews/T14B/preview.mp4', source=ROOT/'build/story/preview.jsonl'):
    source=Path(source)
    if not source.exists(): write_plan(source)
    rows=[json.loads(x) for x in source.read_text().splitlines()]
    if len(rows)!=144: raise ValueError('expected 144 selected frames')
    output.parent.mkdir(parents=True,exist_ok=True)
    frames = ROOT / 'build/story/frames'
    for i in range(144):
        path = frames / f'{i:06d}.png'
        if not path.is_file():
            raise FileNotFoundError(path)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / 'preview.mp4'
        subprocess.run([
            'ffmpeg', '-v', 'error', '-xerror', '-framerate', '12', '-start_number', '0',
            '-i', str(frames / '%06d.png'), '-frames:v', '144', '-c:v', 'libx264',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(candidate)
        ], check=True)
        verify(candidate)
        candidate.replace(output)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=ROOT/'reviews/T14B/preview.mp4'); encode(p.parse_args().output)
