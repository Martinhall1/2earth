"""Validate a single version-2 frame without imposing cross-frame rules."""
import math


def validate(row):
    def fail(path):
        raise ValueError(path)
    def obj(value, keys, path):
        if not isinstance(value, dict): fail(path)
        for key in keys:
            if key not in value: fail(f'{path}.{key}')
        if set(value) != set(keys): fail(path)
    def number(value, path, minimum=None, maximum=None, strict=False):
        if type(value) not in (int, float): fail(path)
        try:
            if not math.isfinite(value): fail(path)
        except OverflowError:
            fail(path)
        if minimum is not None and (value <= minimum if strict else value < minimum): fail(path)
        if maximum is not None and value > maximum: fail(path)
    obj(row, ('version','frame','shot','phase','basis','t_s','d_m','v_rel_m_s','remaining_ref_s','bodies','effects'), 'row')
    if type(row['version']) is not int or row['version'] != 2: fail('version')
    if type(row['frame']) is not int or row['frame'] < 0: fail('frame')
    if row['shot'] not in ('S1','S2','S3','S4','S5','S6','S7'): fail('shot')
    shot = int(row['shot'][1])
    if row['phase'] != ('approach' if shot <= 4 else ('impact','rebound','remnant')[shot-5]): fail('phase')
    if row['basis'] != ('approx' if shot <= 4 else 'illustration'): fail('basis')
    number(row['t_s'], 't_s')
    if (shot <= 4 and row['t_s'] > 0) or (shot > 4 and row['t_s'] <= 0): fail('t_s')
    for key in ('d_m','v_rel_m_s','remaining_ref_s'):
        if row['t_s'] > 0:
            if row[key] is not None: fail(key)
        else:
            number(row[key], key, 0, strict=(key=='d_m'))
    bodies = row['bodies']
    if not isinstance(bodies, list) or len(bodies) != (1 if shot == 7 else 2): fail('bodies')
    if [b.get('id') if isinstance(b,dict) else None for b in bodies] != (['C'] if shot == 7 else ['A','B']): fail('bodies.id')
    for i, b in enumerate(bodies):
        path = f'bodies[{i}]'
        obj(b, ('id','xyz_m','spin_rad','axes_m','skew','mass_kg'), path)
        for key in ('xyz_m','axes_m'):
            v = b[key]
            if not isinstance(v, list) or len(v) != 3: fail(path+'.'+key)
            for j, x in enumerate(v): number(x, f'{path}.{key}[{j}]', 0 if key=='axes_m' else None, strict=key=='axes_m')
        number(b['spin_rad'],path+'.spin_rad')
        number(b['skew'],path+'.skew',0,1)
        number(b['mass_kg'],path+'.mass_kg',0,strict=True)
    obj(row['effects'], ('glow','vapor','ejecta'), 'effects')
    for key, val in row['effects'].items(): number(val, 'effects.'+key,0,1)
