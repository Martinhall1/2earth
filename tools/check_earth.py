"""Offline integrity and Blender decoding checks for the four Earth maps."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assets" / "earth"
MAPS = {
    "daymap": "88ab060b6e7d241cfc590c69f528fab2b3247b738d40124cb590999a6fe44abc",
    "specular": "6ad670784d900667c23ead64ecf4f8153b509656dcc9eb318f75c0e78693cf81",
    "normal": "b2cab824c1af6d323d31b5f994847b4883315ac271a7d03124c83645521da143",
    "clouds": "c792eca228989d36ebb45d3ea6ff1198be5e21a25d70d2fbcb2124ffd14ba7f5",
}


def sample(image, lon, lat):
    # Blender's first scanline is at the south pole.
    x = int((lon + 180) * 8192 / 360)
    y = int((lat + 90) * 4096 / 180)
    offset = 4 * (8192*y + x)
    return image.pixels[offset:offset+3]


def decode(bpy, name, path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = 'sRGB' if name == 'daymap' else 'Non-Color'
        if tuple(image.size) != (8192, 4096):
            raise ValueError(f'{name}: wrong size')
        ocean = sample(image, -140, 0)
        land = sample(image, 15, 24)
        if name == 'specular' and not (ocean[0] > .95 and land[0] < .05):
            raise ValueError('water mask orientation or polarity')
        if name == 'daymap' and not (ocean[2] > ocean[0] and land[0] > land[2]):
            raise ValueError('daymap landmarks')
        if name == 'normal' and not (ocean[2] > .95 and max(abs(v-.5) for v in ocean[:2]) < .03):
            raise ValueError('normal neutral vector')
        print(name, tuple(image.size), image.colorspace_settings.name)
    finally:
        bpy.data.images.remove(image)


if __name__ == '__main__':
    import sys
    for name, expected in MAPS.items():
        path = ROOT / (name + '.jpg')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'{path}: checksum mismatch')
        if 'bpy' in sys.modules:
            decode(sys.modules['bpy'], name, path)
    print('4 SHA256 checks passed')
