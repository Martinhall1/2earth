"""Check the local rendering and encoding toolchain."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run():
    results = []
    def check(name, action):
        try:
            results.append({'name': name, 'ok': True, 'detail': str(action())})
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            results.append({'name': name, 'ok': False, 'detail': str(exc)})
    def command(name):
        path = shutil.which(name)
        if not path:
            raise ValueError(f'{name} not found')
        return path
    def invoke(args):
        return subprocess.run(args, capture_output=True, text=True, timeout=60, check=True).stdout
    def blender():
        output = invoke([command('blender'), '-b', '--factory-startup', '--python-exit-code', '1', '--python-expr', "import bpy; print('BYP_VERSION', bpy.app.version)"])
        marker = next((line for line in output.splitlines() if line.startswith('BYP_VERSION ')), None)
        if not marker:
            raise ValueError('bpy version marker missing')
        return marker
    check('python', lambda: sys.version.split()[0])
    check('blender bpy', blender)
    check('ffmpeg', lambda: invoke([command('ffmpeg'), '-version']).splitlines()[0])
    check('ffprobe', lambda: invoke([command('ffprobe'), '-version']).splitlines()[0])
    def writable():
        Path('build').mkdir(exist_ok=True)
        with tempfile.TemporaryFile(dir='build') as f:
            f.write(b'test')
        return 'build/ writable'
    check('build', writable)
    def encode():
        with tempfile.TemporaryDirectory(prefix='2earth preflight ') as directory:
            video = str(Path(directory) / 'test video.mp4')
            invoke([command('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'color=size=16x16:rate=1', '-frames:v', '1', '-c:v', 'libx264', '-y', video])
            output = invoke([command('ffprobe'), '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_name,width,height', '-of', 'csv=p=0', video])
            if 'h264,16,16' not in output:
                raise ValueError('unexpected video: ' + output)
            return output.strip()
    check('libx264 encode and ffprobe', encode)
    return results


def main():
    results = run()
    for item in results:
        print(f"{item['name']}: {'OK' if item['ok'] else 'FAIL'}: {item['detail']}")
    return 0 if all(item['ok'] for item in results) else 1


if __name__ == '__main__':
    sys.exit(main())
