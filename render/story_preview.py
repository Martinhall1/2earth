"""Isolated, auditable Cycles CPU experiment; never reads production PNGs."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from edit.story import compile_story

SEGMENTS = ('release', 'tides', 'sky', 'coast', 'gap', 'touch')
R = 6371000
SAMPLES = 4
RUN = ROOT / 'build/story/rework'


def select_frames(rows, names=SEGMENTS, per_segment=24):
    if type(per_segment) is not int or not 2 <= per_segment <= 48:
        raise ValueError('selection requires 2..48 samples')
    out = []
    for name in names:
        src = [r for r in rows if r['shot'] == name]
        if len(src) < 48:
            raise ValueError('missing 48-frame shot window: ' + name)
        window = src[:48] if name == 'release' else src[-48:]
        ids = [round(i * 47 / (per_segment - 1)) for i in range(per_segment)]
        out.extend(window[i] for i in ids)
    return out


def story_rows():
    return compile_story(json.loads((ROOT / 'config/story.json').read_text()))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def write_plan(output=None):
    output = Path(output or ROOT / 'build/story/preview.jsonl')
    chosen = select_frames(story_rows())
    mapped = []
    for i, row in enumerate(chosen):
        mapped.append(dict(output_frame=i, source_frame=row['frame'], local=row['local'],
                           shot=row['shot'], t_s=row['t_s'],
                           window=[row['frame'] - row['local'], row['frame'] - row['local'] + 47]
                           if row['shot'] == 'release' else
                           [next(r['frame'] for r in chosen if r['shot'] == row['shot']),
                            next(r['frame'] for r in reversed(chosen) if r['shot'] == row['shot'])],
                           display_spin_a_rad=row['display_spin_a_rad'],
                           illustrative_spin=row['illustrative_spin'], state_sha256=digest(row['state'])))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(''.join(json.dumps(r, allow_nan=False) + '\n' for r in mapped))
    return output


def display_state(row):
    state = copy.deepcopy(row['state'])
    for body, spin in zip(state['bodies'], (row['display_spin_a_rad'], row['display_spin_a_rad'] + math.pi / 2)):
        body['spin_rad'] = spin
    return state


def shape_gap(state, multiplier=1):
    return state['d_m'] / R - sum(1 + multiplier * (b['axes_m'][0] / R * (1 + b['skew']) - 1)
                                 for b in state['bodies'])


def shape_row(rows):
    candidates = [r for r in rows if r['shot'] == 'tides' and shape_gap(r['state'], 3) > .025]
    if not candidates:
        raise ValueError('no separated shape comparison state')
    return candidates[-1]


def countdown(t_s):
    if t_s == 0:
        return None
    ticks = math.ceil(-t_s * 100 - 1e-9)
    return f'{ticks // 100:02d}.{ticks % 100:02d}'


def _reset():
    import bpy
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    scene.cycles.seed = 42
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = 640, 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    return scene


def _camera(scene, position, target, width=None, fov=70):
    import bpy
    from mathutils import Vector
    bpy.ops.object.camera_add(location=position)
    camera = bpy.context.object
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.clip_start = .0000001
    camera.data.clip_end = 100000
    if width:
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = width
    else:
        camera.data.type = 'PERSP'
        camera.data.sensor_fit = 'HORIZONTAL'
        camera.data.angle = math.radians(fov)
    scene.camera = camera


def reference(center, radius=1):
    import bpy
    curve = bpy.data.curves.new('Spherical reference', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = .002
    curve.bevel_resolution = 0
    spline = curve.splines.new('POLY')
    spline.points.add(127)
    for i, p in enumerate(spline.points):
        a = 2 * math.pi * i / 128
        p.co = (center + radius * math.cos(a), -1.08, radius * math.sin(a), 1)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new('Undeformed radius reference', curve)
    bpy.context.scene.collection.objects.link(obj)
    mat = bpy.data.materials.new('Reference line'); mat.diffuse_color = (.12, .48, .52, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.12, .48, .52, 1)
    shader.inputs['Emission Color'].default_value = (.12, .48, .52, 1)
    shader.inputs['Emission Strength'].default_value = .4
    curve.materials.append(mat)


def build(row, multiplier=1, comparison=False):
    import bpy
    from mathutils import Vector
    from render.surface import mesh, material
    scene = _reset()
    state = display_state(row)
    if row['shot'] in ('sky', 'coast') and not comparison:
        from render.story_ground import build as ground_build
        return ground_build(scene, row, state, _camera)
    surface = material()
    for body in state['bodies']:
        data = mesh(body)
        if multiplier != 1:
            from render.geometry import vertices_faces
            sphere = dict(body, axes_m=[R] * 3, skew=0)
            base, _ = vertices_faces(sphere)
            for vertex, initial in zip(data.vertices, base):
                vertex.co = Vector(initial) + multiplier * (vertex.co - Vector(initial))
        obj = bpy.data.objects.new(body['id'], data)
        scene.collection.objects.link(obj)
        obj.location = [v / R for v in body['xyz_m']]
        data.materials.append(surface)
        for p in data.polygons:
            p.use_smooth = True
    bpy.ops.object.light_add(type='SUN', location=(-4, -6, 8))
    sun = bpy.context.object
    sun.rotation_euler = (-sun.location).to_track_quat('-Z', 'Y').to_euler()
    state['effects'] = {'vapor': 0}
    from render.look import apply
    apply(state, {'blur': False}, 'preview', clouds=row['shot'] not in ('gap', 'touch'))
    if row['shot'] in ('gap', 'touch'):
        # At metre-scale gaps, almost coincident shells self-intersect at Cycles'
        # ray epsilon. Keep the physical surface and an unobstructed gap.
        for obj in list(scene.objects):
            if obj.name.endswith('Atmosphere'):
                bpy.data.objects.remove(obj, do_unlink=True)
        shader = surface.node_tree.nodes['Principled BSDF']
        surface.node_tree.links.new(surface.node_tree.nodes['Daymap'].outputs['Color'], shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value = .85
    u = row['local'] / 24
    if comparison or row['shot'] == 'tides':
        width = max(5.8, 1.15 * (state['d_m'] / R + 2))
        _camera(scene, (0, -12, 1.0), (0, 0, 0), width)
        for body in state['bodies']:
            reference(body['xyz_m'][0] / R)
    elif row['shot'] == 'release':
        a = state['bodies'][0]['xyz_m'][0] / R
        _camera(scene, (a, -8, 1.4), (a, 0, 0), 5.7 + .3 * u)
    else:
        width = .014 if row['shot'] == 'gap' else .0032
        _camera(scene, (0, -12, 0), (0, 0, 0), width)
    return scene, dict(state_sha256=digest(row['state']), display_spins=[b['spin_rad'] for b in state['bodies']],
                       shape_multiplier=multiplier, gap_R=shape_gap(row['state'], multiplier))


def render_one(row, name, multiplier=1, comparison=False):
    import bpy
    output = RUN / 'raw' / (name + '.png')
    log = RUN / 'logs' / (name + '.log')
    output.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    scene, info = build(row, multiplier, comparison)
    scene.render.filepath = str(output)
    # Capture Cycles' native stdout separately for every real render.
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        with log.open('w') as stream:
            os.dup2(stream.fileno(), 1)
            print('T14B_REAL_RENDER', name, 'source', row['frame'], flush=True)
            bpy.ops.render.render(write_still=True)
            print('T14B_RENDER_FINISHED', name, flush=True)
    finally:
        os.dup2(saved, 1)
        os.close(saved)
    if not output.is_file():
        raise RuntimeError('Blender did not write image')
    info.update(source_frame=row['frame'], shot=row['shot'], t_s=row['t_s'], local=row['local'],
                engine='CYCLES', device='CPU', denoising=False, samples=SAMPLES,
                blender=bpy.app.version_string, width=640, height=360,
                raw_png_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                render_seconds=time.perf_counter() - start,
                render_log_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    output.with_suffix('.json').write_text(json.dumps(info, sort_keys=True) + '\n')
    print(f'RENDERED {name} source={row["frame"]} seconds={info["render_seconds"]:.3f}', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path)
    p.add_argument('--render', help='comma separated output indices; explicitly renders afresh')
    p.add_argument('--shapes', action='store_true')
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = p.parse_args(argv)
    write_plan(args.output)
    rows = story_rows()
    chosen = select_frames(rows)
    if args.render:
        ids = [int(i) for i in args.render.split(',')]
        if len(set(ids)) != len(ids) or any(i < 0 or i >= 144 for i in ids):
            raise ValueError('invalid output indices')
        for i in ids:
            render_one(chosen[i], f'{i:06d}')
    if args.shapes:
        row = shape_row(rows)
        for multiplier in (1, 2, 3):
            render_one(row, f'shape-{multiplier}', multiplier, True)


if __name__ == '__main__':
    main()
