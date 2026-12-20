"""Compose new real render frames; validate a temporary encode before replacing."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from tools.check_t14b import verify
from render.story_preview import write_plan, ROOT, RUN, countdown


def _run(args):
    subprocess.run(args, check=True)


def prepare(source=None):
    source = Path(source or ROOT / 'build/story/preview.jsonl')
    rows = [json.loads(x) for x in source.read_text().splitlines()]
    if len(rows) != 144:
        raise ValueError('expected 144 selected frames')
    from render.overlay import _font
    font, _ = _font()
    frames = ROOT / 'build/story/frames'
    frames.mkdir(parents=True, exist_ok=True)
    names = dict(release='开场', tides='潮汐全景', sky='地表仰视', coast='三维海岸', gap='太空间隙', touch='首次接触')
    for i, row in enumerate(rows):
        raw = RUN / 'raw' / f'{i:06d}.png'
        info = json.loads(raw.with_suffix('.json').read_text())
        if (info['raw_png_sha256'] != hashlib.sha256(raw.read_bytes()).hexdigest()
                or info['state_sha256'] != row['state_sha256'] or info['source_frame'] != row['source_frame']):
            raise ValueError(f'render provenance mismatch {i}')
        log = RUN / 'logs' / f'{i:06d}.log'
        if 'T14B_RENDER_FINISHED' not in log.read_text() or info['render_log_sha256'] != hashlib.sha256(log.read_bytes()).hexdigest():
            raise ValueError(f'missing render evidence {i}')
        labels = []
        if row['t_s'] != 0:
            labels.append((f'独立节选 · 时间跳跃 | {names[row["shot"]]}', 18, 19))
            if row['shot'] == 'release':
                lower = '自转示意 · 星球 A · 距离及状态取自模拟'
            elif row['shot'] == 'tides':
                lower = '原始形变 ×1 · 青线为未形变球面参照 · 自转示意'
            elif row['shot'] in ('sky', 'coast'):
                lower = '地表视角 · 海浪与地形为示意 · 星球位置参考模拟'
            else:
                lower = '原始形变 ×1 · 太空特写 · 照明增强'
            labels.append((lower, 310, 16))
            if row['t_s'] >= -60:
                segment = rows[(i // 24) * 24:(i // 24 + 1) * 24]
                rate = (segment[-1]['t_s'] - segment[0]['t_s']) / (23 / 12)
                speed = '快进' if rate > 1 else '慢放'
                labels.append((speed + ' · 距接触 ' + countdown(row['t_s']) + ' 秒', 335, 16))
            else:
                labels.append((f'源帧 {row["source_frame"]} · t = {row["t_s"]:.2f} s', 335, 16))
        filters = ['drawbox=x=0:y=0:w=iw:h=60:color=black:t=fill',
                   'drawbox=x=0:y=300:w=iw:h=60:color=black:t=fill']
        for n, (label, y, size) in enumerate(labels):
            textfile = RUN / f'label-{i}-{n}.txt'
            textfile.write_text(label)
            filters.append(f"drawtext=fontfile='{font}':textfile='{textfile}':fontcolor=0xe5eff8:fontsize={size}:x=24:y={y}")
        _run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-vf', ','.join(filters),
              '-frames:v', '1', '-threads', '1', str(frames / f'{i:06d}.png')])
    return frames


def encode(output=None, source=None):
    output = Path(output or ROOT / 'reviews/T14B/preview.mp4')
    source = Path(source or ROOT / 'build/story/preview.jsonl')
    if not source.exists():
        write_plan(source)
    rows = [json.loads(x) for x in source.read_text().splitlines()]
    if len(rows) != 144:
        raise ValueError('expected 144 selected frames')
    frames = ROOT / 'build/story/frames'
    for i in range(144):
        path = frames / f'{i:06d}.png'
        if not path.is_file():
            raise FileNotFoundError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / 'preview.mp4'
        _run(['ffmpeg', '-v', 'error', '-xerror', '-framerate', '12', '-start_number', '0',
              '-i', str(frames / '%06d.png'), '-frames:v', '144', '-c:v', 'libx264',
              '-crf', '18', '-threads', '1', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(candidate)])
        verify(candidate)
        candidate.replace(output)
    return output


def artifacts(video=None):
    video = Path(video or ROOT / 'reviews/T14B/preview.mp4')
    decoded = RUN / 'decoded'
    decoded.mkdir(exist_ok=True)
    _run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(video), '-fps_mode', 'passthrough',
          '-start_number', '0', '-threads', '1', '-y', str(decoded / '%06d.png')])
    ids = [s * 24 + offset for s in range(6) for offset in (0, 12, 23)]
    # Read all review panels from delivered H.264 decoding, never from raw frames.
    for n, i in enumerate(ids):
        _run(['ffmpeg', '-v', 'error', '-y', '-i', str(decoded / f'{i:06d}.png'),
              '-vf', f"drawtext=text='video frame {i}':x=490:y=38:fontsize=13:fontcolor=white",
              '-frames:v', '1', '-threads', '1', str(RUN / f'panel-{n:02d}.png')])
    _run(['ffmpeg', '-v', 'error', '-y', '-i', str(RUN / 'panel-%02d.png'), '-vf',
          'scale=480:270,tile=3x6:nb_frames=18:padding=3:color=black', '-frames:v', '1',
          '-q:v', '2', '-threads', '1', str(ROOT / 'reviews/T14B/contact_sheet.jpg')])
    from render.overlay import _font
    font, _ = _font()
    for m in (1, 2, 3):
        raw = RUN / 'raw' / f'shape-{m}.png'
        if not raw.is_file():
            raise FileNotFoundError(raw)
        textfile = RUN / f'shape-label-{m}.txt'
        info = json.loads(raw.with_suffix('.json').read_text())
        textfile.write_text(f'形变偏差 ×{m} · 同一真实模拟时刻 t={info["t_s"]:.2f}s')
        _run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-vf',
              f"drawbox=x=0:y=0:w=iw:h=60:color=black:t=fill,drawbox=x=0:y=300:w=iw:h=60:color=black:t=fill,drawtext=fontfile='{font}':textfile='{textfile}':x=18:y=20:fontsize=18:fontcolor=white",
              '-frames:v', '1', '-threads', '1', str(RUN / f'shape-panel-{m}.png')])
    _run(['ffmpeg', '-v', 'error', '-y', '-start_number', '1', '-i', str(RUN / 'shape-panel-%d.png'),
          '-vf', 'tile=1x3:nb_frames=3:padding=3:color=black', '-frames:v', '1',
          '-q:v', '2', '-threads', '1', str(ROOT / 'reviews/T14B/shape.jpg')])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--artifacts', action='store_true')
    args = p.parse_args()
    if args.prepare:
        prepare()
    result = encode(args.output)
    if args.artifacts:
        artifacts(result)
