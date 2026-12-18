"""Map approach shots to physical time relative to deformed contact."""
import json
import math
from pathlib import Path
from config.load import counts
from sim.contact import solve
from tools.timeline import R, elapsed


def samples(cfg, stage):
    if stage != 'A':
        raise ValueError('stage: only A is implemented')
    fps=cfg['fps']; sizes=counts(cfg); contact=solve()
    rows=[]
    plan = json.loads(Path(__file__).with_name('shots.json').read_text())
    times = [elapsed(d * R) - contact for d in plan['approach_distance_R']] + [0]
    rows.append(dict(frame=0, shot='S1', t_s=times[0]))
    for j, anchors in enumerate(plan['anchors']):
        n = sizes[j] - int(j == 0)
        # Reserve the last frame for the boundary shared with the next shot.
        knots = [(0, times[j])]
        for fraction, t in anchors:
            k = round(n * fraction)
            if knots[-1][0] < k < n and knots[-1][1] < t < times[j+1]:
                knots.append((k, t))
        knots.append((n, times[j+1]))
        for (left, a), (right, b) in zip(knots, knots[1:]):
            for k in range(left + 1, right + 1):
                u = (k - left) / (right - left)
                if k == right:
                    t = b
                elif b <= -60:
                    t = -math.exp((1-u)*math.log(-a) + u*math.log(-b))
                else:
                    t = a + (b-a)*u
                rows.append(dict(frame=len(rows), shot=f'S{j+1}', t_s=t))
    for i,row in enumerate(rows):
        dt=rows[1]['t_s']-row['t_s'] if i==0 else row['t_s']-rows[i-1]['t_s']
        row['rate']=dt*fps
        row['blur']=dt*2*math.pi/86400 > math.pi/12
    return rows
