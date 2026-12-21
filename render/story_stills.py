"""T14C six independent real Cycles CPU stills; production input is immutable."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from render.story_preview import story_rows, display_state, digest, shape_gap, _reset, _camera
from render.geometry import vertices_faces
R=6371000
RUN=ROOT/'build/story/T14C'
DELIVERY=ROOT/'reviews/T14C'
NAMES=('01_tide','02_sky','03_coast','04_air','05_wide','06_touch')


def select(rows=None):
    rows=rows or story_rows()
    real=[r for r in rows if r.get('state')]
    tide=next((r for r in reversed(real) if r['shot']=='tides' and shape_gap(r['state'],5)>.035),None)
    if tide is None: raise ValueError('no separated fivefold tide state')
    chosen=[tide]+[min(real,key=lambda r:abs(r['t_s']-t)) for t in (-30,-8,-3,-1,0)]
    return dict(zip(NAMES,copy.deepcopy(chosen)))


def amplified_vertices(body,multiplier):
    if multiplier not in (1,3,5): raise ValueError('shape multiplier must be 1, 3 or 5')
    actual,faces=vertices_faces(body)
    base,_=vertices_faces(dict(body,axes_m=[R]*3,skew=0))
    return [tuple(s+multiplier*(v-s) for s,v in zip(a,b)) for a,b in zip(base,actual)],faces


def mesh_projection_gap(state,width=1.25,pixels=480,multiplier=1):
    if width<=0 or pixels<=0: raise ValueError('invalid projection')
    extrema=[]
    for body in state['bodies']:
        vertices,_=amplified_vertices(body,multiplier)
        xs=[v[0]+body['xyz_m'][0]/R for v in vertices]
        extrema.append((min(xs),max(xs)))
    return (extrema[1][0]-extrema[0][1])*pixels/width


def camera_info(scene):
    c=scene.camera
    return dict(position=list(c.location),rotation_rad=list(c.rotation_euler),projection=c.data.type,
                horizontal_width_R=c.data.ortho_scale if c.data.type=='ORTHO' else None,
                horizontal_fov_deg=math.degrees(c.data.angle) if c.data.type=='PERSP' else None)


def build(name,row,multiplier=1,size=(960,540),samples=24):
    import bpy
    from mathutils import Vector
    scene=_reset(); scene.render.resolution_x,scene.render.resolution_y=size
    scene.cycles.samples=samples
    state=display_state(row)
    if name in ('02_sky','03_coast'):
        from render.coast_stills import build as coast_build
        scene,info=coast_build(scene,row,state,_camera,name=='03_coast')
    else:
        from render.surface import mesh,material
        from render.look import apply
        surface=material()
        for body in state['bodies']:
            data=mesh(body)
            if multiplier!=1:
                coords,_=amplified_vertices(body,multiplier)
                for vertex,coord in zip(data.vertices,coords): vertex.co=coord
            obj=bpy.data.objects.new(body['id'],data); scene.collection.objects.link(obj)
            obj.location=[v/R for v in body['xyz_m']]; data.materials.append(surface)
            for p in data.polygons: p.use_smooth=True
        bpy.ops.object.light_add(type='SUN',location=(-4,-6,8))
        sun=bpy.context.object; sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
        state['effects']={'vapor':0}
        apply(state,{'blur':False},'preview',clouds=name in ('01_tide','05_wide'))
        info=dict(illustrative=['display rotation capped at 24 degrees per screen second'])
        if name in ('04_air','06_touch'):
            for obj in list(scene.objects):
                if obj.name.endswith('Atmosphere'): bpy.data.objects.remove(obj,do_unlink=True)
            shader=surface.node_tree.nodes['Principled BSDF']
            surface.node_tree.links.new(surface.node_tree.nodes['Daymap'].outputs['Color'],shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value=.22
            info['illustrative'].append('surface fill light')
        if name=='01_tide':
            _camera(scene,(0,-12,0),(0,0,0),5.25)
        elif name=='05_wide':
            _camera(scene,(0,-12,.9),(0,0,0),5.05)
        elif name=='04_air':
            _camera(scene,(0,-12,0),(0,0,0),.8)
            # Surface-attached thin haze: no geometry crosses the contact plane.
            from render.look import _shell,_air_material
            mist=_air_material(.8)
            for node in mist.node_tree.nodes:
                if node.bl_idname=='ShaderNodeMapRange': node.inputs['To Min'].default_value=.4
                if node.bl_idname=='ShaderNodeMath' and node.operation=='ADD': node.inputs[1].default_value=.03
            for body in state['bodies']: _shell(body,'IllustrativeMist',mist,.00015)
            info['illustrative'].append('surface attached thin mist')
        else:
            _camera(scene,(0,-12,0),(0,0,0),1.25)
        info['mesh_projected_gap_px']=mesh_projection_gap(row['state'],scene.camera.data.ortho_scale,size[0],multiplier)
    info.update(camera=camera_info(scene),state_sha256=digest(row['state']),shape_multiplier=multiplier,
                display_spins=[b['spin_rad'] for b in state['bodies']],physical_gap_R=shape_gap(row['state'],multiplier))
    return scene,info


def render_one(name,row,output,size=(960,540),samples=24,multiplier=1):
    import bpy
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    log=RUN/'logs'/(output.stem+'.log'); log.parent.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter(); scene,info=build(name,row,multiplier,size,samples)
    scene.render.filepath=str(output); sys.stdout.flush(); saved=os.dup(1)
    try:
        with log.open('w') as stream:
            os.dup2(stream.fileno(),1)
            print('T14C_REAL_RENDER',output.name,'source',row['frame'],flush=True)
            bpy.ops.render.render(write_still=True)
            print('T14C_RENDER_FINISHED',output.name,flush=True)
    finally:
        os.dup2(saved,1); os.close(saved)
    info.update(source_frame=row['frame'],t_s=row['t_s'],source_shot=row['shot'],local=row['local'],
                engine='CYCLES',device='CPU',denoising=False,samples=samples,size=list(size),
                blender=bpy.app.version_string,render_seconds=time.perf_counter()-start,
                raw_png_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                render_log_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    (RUN/(output.stem+'.json')).write_text(json.dumps(info,indent=2)+'\n')
    print('RENDERED',output,round(info['render_seconds'],3),flush=True)
    return info


def validate_image(path,size=None):
    path=Path(path)
    if not path.is_file(): raise ValueError('missing image: '+str(path))
    probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height','-of','json',str(path)],check=True,capture_output=True)
    stream=json.loads(probe.stdout)['streams'][0]
    if size and [stream['width'],stream['height']]!=list(size): raise ValueError('wrong image size')
    data=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-vf','scale=32:18','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'],check=True,capture_output=True).stdout
    if len(data)!=32*18*3 or max(data)-min(data)<12 or len(set(tuple(data[i:i+3]) for i in range(0,len(data),3)))<24:
        raise ValueError('pure or nearly pure color image')
    return True


def artifacts():
    # Standard sheet composition only; the six original PNGs are never transformed.
    for name in NAMES: validate_image(DELIVERY/(name+'.png'),(960,540))
    def montage(paths,output,columns,labels):
        args=['ffmpeg','-v','error','-y']; filters=[]
        for p in paths: args+=['-i',str(p)]
        for i,label in enumerate(labels):
            filters.append(f'[{i}:v]scale=480:270,pad=480:302:0:32:color=0x10151d,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text={label}:x=12:y=8:fontsize=17:fontcolor=white[v{i}]')
        layout='|'.join(f'{(i%columns)*480}_{(i//columns)*302}' for i in range(len(paths)))
        filters.append(''.join(f'[v{i}]' for i in range(len(paths)))+f'xstack=inputs={len(paths)}:layout={layout}[out]')
        args+=['-filter_complex',';'.join(filters),'-map','[out]','-frames:v','1','-q:v','2','-threads','1',str(output)]
        subprocess.run(args,check=True)
    montage([DELIVERY/(n+'.png') for n in NAMES],DELIVERY/'contact_sheet.jpg',2,[n.replace('_',' ') for n in NAMES])
    montage([RUN/f'shape-{m}.png' for m in (1,3,5)],DELIVERY/'shape.jpg',3,[f'Vertex deviation x{m} - illustrative' for m in (1,3,5)])
    montage([RUN/f'seam-{i}.png' for i in range(3)],DELIVERY/'seam.jpg',3,['t = -0.109375 s','t = -0.100000 s','t = 0 s - first touch'])


def main():
    p=argparse.ArgumentParser(); p.add_argument('--render',default=''); p.add_argument('--draft',action='store_true')
    p.add_argument('--comparisons',action='store_true'); p.add_argument('--artifacts',action='store_true')
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args=p.parse_args(argv); chosen=select()
    for name in filter(None,args.render.split(',')):
        if name not in chosen: raise ValueError('unknown still '+name)
        render_one(name,chosen[name],(RUN/'draft' if args.draft else DELIVERY)/(name+'.png'),
                   (480,270) if args.draft else (960,540),8 if args.draft else 24)
    if args.comparisons:
        for m in (1,3,5): render_one('01_tide',chosen['01_tide'],RUN/f'shape-{m}.png',(480,270),16,m)
        rows=[r for r in story_rows() if r.get('state')]
        for i,t in enumerate((-.11,-.1,0)):
            row=min(rows,key=lambda r:abs(r['t_s']-t))
            render_one('06_touch',row,RUN/f'seam-{i}.png',(480,270),16)
    if args.artifacts: artifacts()


if __name__=='__main__': main()
