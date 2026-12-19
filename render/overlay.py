"""Absolute-frame time cues rendered to a separate transparent PNG layer."""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import subprocess


def presentation(meta, next_meta=None):
    """A displayed frame holds over the forward interval already exported next."""
    return dict(meta, interval_rate=(next_meta or meta)['rate'])


def labels(meta, sidecar, fps, size):
    """Return visible text and opacity; no clock is derived from frame duration."""
    width,height=size; cue=meta.get('cue');result=[]
    if cue:
        if cue['kind']=='chapter':
            elapsed=(meta['frame']-cue['source'])/fps
            alpha=max(0,min(1,elapsed/.15,(1.25-elapsed)/.15))
            result.append((cue['text'],.06,.06,.05,alpha))
            if 'km' in cue:
                result.append((f"球心距离 {cue['km']:,} km · 相对速度 {cue['km_s']:.2f} km/s",.06,.12,.03,alpha))
        elif cue['kind']=='countdown':
            result.append(('距碰撞 '+cue['text'],.06,.06,.06 if cue['slow'] else .05,1))
            rate=meta.get('interval_rate',meta['rate'])
            if not math.isclose(rate,1,rel_tol=0,abs_tol=1e-9):
                result.append(('慢放' if rate<1 else '快进',.06,.135,.03,1))
        else: raise ValueError('unknown cue kind')
    if sidecar['scale_mode']=='illustrative':
        result.append(('星球已放大 · 距离为模拟值',.06,.205,.03,1))
    return result


@lru_cache(maxsize=1)
def _font():
    font=subprocess.check_output(['fc-match','Noto Sans Mono CJK SC','-f','%{file}'],text=True,stderr=subprocess.PIPE).strip()
    if not Path(font).is_file(): raise ValueError('Chinese font unavailable')
    return font,hashlib.sha256(Path(font).read_bytes()).hexdigest()


def layer(meta, sidecar, fps, size, directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    text=labels(meta,sidecar,fps,size)
    font,font_hash=_font()
    key=hashlib.sha256(json.dumps([text,size,font,font_hash,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()],ensure_ascii=False).encode()).hexdigest()
    output=directory/(key+'.png')
    if output.is_file(): return output
    width,height=size;filters=['format=rgba']
    for i,(value,x,y,scale,alpha) in enumerate(text):
        path=directory/(key+f'-{i}.txt');path.write_text(value)
        filters.append(f"drawtext=fontfile='{font}':textfile='{path.resolve()}':fontcolor=0xe5eff8:fontsize={round(height*scale)}:x={round(width*x)}:y={round(height*y)}:alpha={alpha:.6f}:shadowcolor=black@0.8:shadowx=1:shadowy=2")
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=c=black@0.0:s={width}x{height}:r={fps},format=rgba','-vf',','.join(filters),'-frames:v','1','-threads','1','-y',str(output)],check=True)
    return output
