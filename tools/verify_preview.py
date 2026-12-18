"""Check the default A review copy against its build and decode every frame."""
import argparse
import filecmp
from fractions import Fraction
import json
from pathlib import Path
import subprocess

def verify(card):
    name, count = {'T13': ('approach-short.mp4', 96), 'T14': ('approach.mp4', 1152)}[card]
    path = Path('reviews', card, name)
    if not filecmp.cmp(Path('build', name), path, shallow=False):
        raise SystemExit(f'{path} differs from build')
    result = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'stream=codec_name,width,height,avg_frame_rate,duration:frame=best_effort_timestamp_time',
        '-of', 'json', str(path)])
    info = json.loads(result)
    stream = info['streams'][0]
    frames = info['frames']
    if (stream['codec_name'] != 'h264' or (stream['width'], stream['height']) != (960, 540)
            or Fraction(stream['avg_frame_rate']) != 24 or len(frames) != count
            or abs(float(stream['duration']) - count / 24) > .001):
        raise SystemExit(f'Unexpected stream {stream}, frames={len(frames)}')
    for i, frame in enumerate(frames):
        if abs(float(frame['best_effort_timestamp_time']) - i / 24) > .001:
            raise SystemExit(f'Invalid timestamp at {i}')
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
                    '-map', '0:v:0', '-f', 'null', '-'], check=True)
    print(f'{path} OK: {count} frames at 24 fps, {count/24:g}s, 960x540 H.264')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('card', choices=['T13', 'T14'])
    verify(parser.parse_args().card)
