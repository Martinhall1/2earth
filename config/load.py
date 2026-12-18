"""Load and validate the shared film configuration."""
import hashlib
import json
import math


def counts(cfg):
    return [round(cfg['fps'] * seconds) for seconds in cfg['shot_seconds']]


def digest(cfg):
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def load(path='config/film.json'):
    try:
        with open(path, encoding='utf-8') as source:
            cfg = json.load(source)
    except (OSError, ValueError) as exc:
        raise ValueError(f'config: {exc}') from exc
    if not isinstance(cfg, dict):
        raise ValueError('config must be an object')
    for key in ('fps', 'preview', 'final', 'seed', 'shot_seconds'):
        if key not in cfg:
            raise ValueError(f'{key} missing')
    if set(cfg) != {'fps', 'preview', 'final', 'seed', 'shot_seconds'}:
        raise ValueError('config contains unexpected fields')
    if type(cfg['fps']) is not int or cfg['fps'] <= 0:
        raise ValueError('fps must be a positive integer')
    if type(cfg['seed']) is not int:
        raise ValueError('seed must be an integer')
    for key in ('preview', 'final'):
        value = cfg[key]
        if not isinstance(value, list) or len(value) != 2 or any(type(n) is not int or n <= 0 or n % 2 for n in value):
            raise ValueError(f'{key} must contain two positive even integers')
    value = cfg['shot_seconds']
    if not isinstance(value, list) or len(value) != 7 or any(type(n) not in (int, float) or not math.isfinite(n) or n <= 0 for n in value):
        raise ValueError('shot_seconds must contain seven finite positive numbers')
    try:
        frames = counts(cfg)
    except (OverflowError, ValueError) as exc:
        raise ValueError('shot_seconds produces invalid frame counts') from exc
    if any(n < minimum for n, minimum in zip(frames, (2, 2, 2, 13, 3, 3, 2))):
        raise ValueError('shot_seconds does not meet minimum frame counts')
    return cfg
