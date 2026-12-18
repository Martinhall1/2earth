"""Map approach shots to physical time relative to deformed contact."""
import math
from config.load import counts
from sim.contact import solve
from tools.timeline import R, elapsed


def samples(cfg, stage):
    if stage != 'A':
        raise ValueError('stage: only A is implemented')
    fps=cfg['fps']; sizes=counts(cfg); contact=solve()
    rows=[]
    distances=(1000,100,20,5)
    for j in range(3):
        n=sizes[j]
        for i in range(n):
            f=i/(n-1) if j==0 else (i+1)/n
            d=R*math.exp(math.log(distances[j])*(1-f)+math.log(distances[j+1])*f)
            t=-contact if j==0 and i==0 else elapsed(d)-contact
            rows.append({'frame':len(rows),'shot':f'S{j+1}','t_s':t})
    n=sizes[3]
    slow=min(n-1,max(12,round(fps/2)))
    initial=n-slow
    start=elapsed(5*R)-contact
    if start >= -18:
        raise ValueError('contact is too early for S4')
    for i in range(initial):
        t=start+(-18-start)*(i+1)/initial
        rows.append({'frame':len(rows),'shot':'S4','t_s':t})
    for i in range(slow):
        t=-18+18*(i+1)/slow
        rows.append({'frame':len(rows),'shot':'S4','t_s':t})
    for i,row in enumerate(rows):
        dt=rows[1]['t_s']-row['t_s'] if i==0 else row['t_s']-rows[i-1]['t_s']
        row['rate']=dt*fps
        row['blur']=dt*2*math.pi/86400 > math.pi/12
    return rows
