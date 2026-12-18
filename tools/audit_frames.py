"""Independent checks for exported footage, without importing future application code."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from timeline import M, R, elapsed

PHASE = ['approach']*4 + ['impact', 'rebound', 'remnant']
ENDS = {'A': 4, 'B': 6, 'C': 7}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def audit(stage, root, cfg, prefix=None):
    raw = (root/'frames.jsonl').read_bytes()
    lines = raw.splitlines(keepends=True)
    idx = json.loads((root/'index.json').read_bytes())
    fps = cfg['fps']
    counts = [round(fps*s) for s in cfg['shot_seconds']]
    total = sum(counts[:ENDS[stage]])
    check(len(lines) == len(idx['meta']) == total, 'frame count')
    check(idx['stage'] == stage and idx['fps'] == fps and idx['version'] == 2, 'index')
    check(hashlib.sha256(raw).hexdigest() == idx['frames_sha256'], 'digest')
    if prefix:
        check(stage != 'A', 'A has no prefix')
        n = sum(counts[:4 if stage == 'B' else 6])
        check(prefix.read_bytes() == b''.join(lines[:n]), 'history changed')
    prev = -math.inf
    first = 0
    for j, count in enumerate(counts[:ENDS[stage]]):
        shot = f'S{j+1}'
        stop = first+count
        check(idx['shots'][shot] == [first, stop], shot+' range')
        for i in range(first, stop):
            r = json.loads(lines[i])
            json.dumps(r, allow_nan=False)
            label = f'{shot} frame {i} '
            meta = idx['meta'][i]
            check(meta['frame'] == r['frame'] == i and r['shot'] == shot, label+'index')
            check(type(meta['blur']) is bool and math.isfinite(meta['rate']) and meta['rate'] > 0, label+'meta')
            check(r['version'] == 2 and r['phase'] == PHASE[j], label+'phase')
            check(r['basis'] == ('approx' if j < 4 else 'illustration'), label+'basis')
            t = r['t_s']
            check(prev < t and lines[i].endswith(b'\n'), label+'time or LF')
            prev = t
            bodies = r['bodies']
            check([b['id'] for b in bodies] == (['C'] if j == 6 else ['A','B']), label+'ids')
            check(math.isclose(sum(b['mass_kg'] for b in bodies),2*M), label+'mass')
            for k in range(3):
                check(abs(sum(b['mass_kg']*b['xyz_m'][k] for b in bodies)/(2*M)) < 1, label+'centroid')
            for key in ('glow','vapor','ejecta'):
                check(0 <= r['effects'][key] <= 1, label+key)
            if j < 4:
                check(t <= 0 and r['v_rel_m_s'] >= 0 and r['remaining_ref_s'] > 0, label+'orbit')
                check(abs(r['remaining_ref_s']+t-46.83) < 1, label+'clock offset')
                check(abs(r['d_m']-(bodies[1]['xyz_m'][0]-bodies[0]['xyz_m'][0])) < 1, label+'distance')
                if i == 0:
                    check(r['d_m'] == 1000*R and abs(t+elapsed(2*R)-46.83)<1, 'release')
            else:
                check(all(r[k] is None for k in ('d_m','v_rel_m_s','remaining_ref_s')), label+'nulls')
        if j < 3:
            check(abs(r['d_m']/R-[100,20,5][j]) < 1e-5, shot+' distance')
        else:
            check(prev == [0,1200,14400,172800][j-3], shot+' endpoint')
        first = stop
    return total


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=ENDS)
    p.add_argument('--root', type=Path, default=Path('build'))
    p.add_argument('--config', type=Path, default=Path('config/film.json'))
    p.add_argument('--prefix', type=Path)
    args = p.parse_args()
    try:
        print(audit(args.stage, args.root, json.loads(args.config.read_bytes()), args.prefix), 'frames OK')
    except (ValueError, KeyError, TypeError, OSError, IndexError) as err:
        p.error(str(err))
