"""Stateless shot camera poses in Earth radii."""
import json
import math
from pathlib import Path
from config.load import counts

R=6371000
SETTINGS=json.loads((Path(__file__).resolve().parents[1]/'config/camera.json').read_text())


def _pose(row,meta,cfg,mode='B',settings=None):
    s=SETTINGS if settings is None else settings
    if mode not in ('B','baseline'): raise ValueError('invalid camera mode')
    try:
        values = [s['reveal_factor'], s['reverse_shift'], s['shoulder_fov_deg']]
        for key, size in (('reveal_diameter_fraction',2), ('reveal_separation_fraction',2), ('opening_width',2), ('opening_elevation_deg',2), ('reverse_width',2), ('overhead_elevation_deg',2), ('overhead_factor',2), ('shoulder_offset_start',3), ('shoulder_offset_end',3), ('s4_width',6)):
            if len(s[key]) != size: raise ValueError('invalid camera parameters')
            values.extend(s[key])
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in values): raise ValueError('invalid camera parameters')
        if not 0 < s['shoulder_fov_deg'] < 180 or s['reveal_factor'] <= 0 or any(x<=0 for key in ('opening_width','reverse_width','overhead_factor','s4_width') for x in s[key]): raise ValueError('invalid camera parameters')
        if any(not -90 < x < 90 for key in ('opening_elevation_deg','overhead_elevation_deg') for x in s[key]): raise ValueError('invalid camera parameters')
    except (KeyError,TypeError):
        raise ValueError('invalid camera parameters') from None
    d=row['d_m']/R; a=row['bodies'][0]['xyz_m'][0]/R; b=row['bodies'][1]['xyz_m'][0]/R
    n=counts(cfg); j=int(row['shot'][1])-1
    if j not in range(4): raise ValueError('unsupported shot')
    i=row['frame']-sum(n[:j]); f=max(0,min(1,i/max(1,n[j]-1)))
    def smooth(x):
        x=max(0,min(1,x)); return x*x*(3-2*x)
    def lerp(x,y,t): return x+(y-x)*smooth(t)
    def ortho(name,w,target=(0,0,0),elev=5.710593):
        angle=math.radians(elev); distance=max(4,w*2)
        return {'id':name,'projection':'ORTHO','position':[target[0],-distance*math.cos(angle),target[2]+distance*math.sin(angle)],'target':list(target),'width':w}
    if mode=='baseline': return ortho('baseline',8 if j==3 else max(8,1.1*(d+2)))
    if j==0:
        if f<1/3: return ortho('opening',lerp(*s['opening_width'],f*3),(a,0,0),lerp(*s['opening_elevation_deg'],f*3))
        start=n[0]//3
        u=max(0,min(1,(i-start)/max(1,n[0]-1-start)))
        h=smooth(u)
        separation=s['reveal_separation_fraction'][0]+(s['reveal_separation_fraction'][1]-s['reveal_separation_fraction'][0])*h
        diameter=s['reveal_diameter_fraction'][0]+(s['reveal_diameter_fraction'][1]-s['reveal_diameter_fraction'][0])*h
        if not 0 < diameter < separation < 1: raise ValueError('invalid illustrative composition')
        width=d/separation
        view=ortho('reveal',width)
        view['display_scale']=width*diameter/2
        return view
    if j==1:
        return ortho('reverse',lerp(*s['reverse_width'],f),(b-s['reverse_shift']*smooth(f),0,0))
    if j==2:
        if f<0.5:
            return ortho('high',lerp(*s['overhead_factor'],f*2)*(d+2),elev=lerp(*s['overhead_elevation_deg'],f*2))
        off=[lerp(x,y,(f-.5)*2) for x,y in zip(s['shoulder_offset_start'],s['shoulder_offset_end'])]
        return {'id':'shoulder','projection':'PERSP','position':[a+off[0],off[1],off[2]],'target':[b-0.6,0,0],'fov_deg':s['shoulder_fov_deg']}
    t=row['t_s']; widths=s['s4_width']
    if t<=-600:
        u=min(1,i/max(1,cfg['fps']*4)); w=lerp(widths[0],widths[1],u); name='wide'
    elif t<=-60:
        u=(t+600)/540; w=lerp(widths[1],widths[2],u); name='approach'
    elif t< -10:
        u=(t+60)/50; eased=0.6*u+0.4*smooth(u); w=widths[2]+(widths[3]-widths[2])*eased; name='push'
    else:
        u=(t+10)/10; w=lerp(widths[4],widths[5],u); name='contact'
    return ortho(name,w,elev=0)


def pose(row,meta,cfg,mode='B',settings=None):
    result=_pose(row,meta,cfg,mode,settings)
    result.setdefault('display_scale',1.0)
    result['scale_mode']='illustrative' if result['id']=='reveal' else 'physical'
    return result
