"""Reject blank or frozen T14B previews. Visual review remains required."""
import argparse
from fractions import Fraction
import json
import subprocess


def check_pixels(raw):
    size = 160 * 60
    if len(raw) != 144 * size:
        raise ValueError("expected 144 decoded frames")
    for i in range(144):
        pixels = raw[i * size:(i + 1) * size]
        levels = sorted(pixels)
        lo, hi = levels[48], levels[-49]
        if hi - lo < 10:
            raise ValueError(f"frame {i}: blank or insufficient scene contrast")
        if i % 24 == 0:
            segment = set()
        segment.add(pixels)
        if i % 24 == 23 and len(segment) < 3:
            raise ValueError(f"frozen segment {i // 24}")


def verify(path):
    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)
    ]))['streams']
    if len(streams) != 1:
        raise ValueError("expected one silent video stream")
    s = streams[0]
    if (s['codec_name'] != 'h264' or (s['width'], s['height']) != (640, 360)
            or Fraction(s['avg_frame_rate']) != 12 or abs(float(s['duration']) - 12) > .001):
        raise ValueError("expected 640x360 H.264, 12 fps, 12 seconds")
    # Ignore top and bottom labels. Keep at most one extra frame to detect overflow.
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-vf',
        'crop=640:240:0:60,scale=160:60:flags=area', '-fps_mode', 'passthrough',
        '-frames:v', '145', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
    check_pixels(raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path', nargs='?', default='reviews/T14B/preview.mp4')
    verify(parser.parse_args().path)
    print("144 frames passed contrast and freeze checks; visual review still required")
