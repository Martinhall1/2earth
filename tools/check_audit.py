"""Synthetic interface fixtures. No video or simulated results are produced."""
from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from audit_frames import audit, PHASE, ENDS
from timeline import R, M, elapsed, speed


class FrameAudit(unittest.TestCase):
    def test_stages(self):
        cfg = json.loads(Path('docs/film.example.json').read_text())
        row = json.loads(Path('docs/frame.json').read_text())
        offset = elapsed(2*R) + row['t_s']
        idx = dict(version=2, fps=24, meta=[], shots={})
        lines = []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = None
            for stage, end in ENDS.items():
                for j in range(len(idx['shots']),end):
                    start = len(lines)
                    n = cfg['shot_seconds'][j]*24
                    shot = f'S{j+1}'
                    idx['shots'][shot] = [start,start+n]
                    for k in range(n):
                        f = k/(n-1) if j == 0 else (k+1)/n
                        i = len(lines)
                        row.update(frame=i,shot=shot,phase=PHASE[j])
                        if j < 4:
                            ds = [1000*R,100*R,20*R,5*R,2.08*R]
                            d = ds[j]+f*(ds[j+1]-ds[j])
                            left = elapsed(2*R)-elapsed(d)
                            if j == 3 and k == n-1:
                                left = offset
                            row.update(d_m=d,remaining_ref_s=left,v_rel_m_s=speed(d),t_s=offset-left)
                            for b,sign in zip(row['bodies'],[-1,1]):
                                b['xyz_m'][0] = sign*d/2
                        else:
                            ts = [0,1200,14400,172800]
                            row.update(t_s=ts[j-4]+f*(ts[j-3]-ts[j-4]),basis='illustration',
                                       d_m=None,remaining_ref_s=None,v_rel_m_s=None)
                            if j == 6:
                                row['bodies'] = [dict(row['bodies'][0],id='C',mass_kg=2*M,xyz_m=[0]*3)]
                        lines.append(json.dumps(row,sort_keys=True)+'\n')
                        idx['meta'].append(dict(frame=i,rate=1,blur=False))
                raw = ''.join(lines).encode()
                (root/'frames.jsonl').write_bytes(raw)
                idx.update(stage=stage,frames_sha256=hashlib.sha256(raw).hexdigest())
                def save():
                    (root/'index.json').write_text(json.dumps(idx))
                save()
                self.assertEqual(audit(stage,root,cfg,prefix),len(lines))
                if prefix:
                    prefix.write_bytes(b'changed')
                    with self.assertRaisesRegex(ValueError,'history'):
                        audit(stage,root,cfg,prefix)
                prefix = root/(stage+'.jsonl')
                prefix.write_bytes(raw)
            idx['meta'][0]['frame'] = 2
            save()
            with self.assertRaisesRegex(ValueError,'index'):
                audit('C',root,cfg)
            (root/'frames.jsonl').write_bytes(raw[:-1])
            with self.assertRaisesRegex(ValueError,'digest'):
                audit('C',root,cfg)


if __name__ == '__main__':
    unittest.main()
