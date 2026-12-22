"""T14D-01: isolated 84-frame Cycles pilot, with bounded reusable batches."""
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
from render.story_preview import story_rows,digest,shape_gap
from render.story_stills import build as still_build,camera_info,mesh_projection_gap,validate_image
RUN=ROOT/'build/story/T14D'
DELIVERY=ROOT/'reviews/T14D'
COUNT=84
SIZE=(384,216)
BATCHES=((0,12,23,24,35,36,60,83),tuple(range(24)),
         tuple(i for i in range(25,54) if i not in (35,36)),tuple(i for i in range(54,83) if i!=60))


def select(rows=None):
    rows=story_rows() if rows is None else rows
    by_id={r['frame']:r for r in rows}
    ids=list(range(1004,1028))+list(range(1380,1440))
    try: chosen=[copy.deepcopy(by_id[i]) for i in ids]
    except KeyError as exc: raise ValueError('missing source frame') from exc
    if any(not r.get('state') for r in chosen): raise ValueError('missing physical state')
    if any(a['t_s']>=b['t_s'] for a,b in zip(chosen,chosen[1:])): raise ValueError('nonmonotone time')
    if [i for i,r in enumerate(chosen) if r['t_s']==0]!=[83]: raise ValueError('zero only at final frame')
    return chosen


def parameters(index):
    if type(index) is not int or not 0<=index<COUNT: raise ValueError('invalid pilot frame')
    seconds=(index if index<24 else index-24)/24
    angle=-.025+.020*seconds
    return dict(environment_seconds=seconds,
                camera_position=[.65+.035*seconds,-.8+.018*seconds,.032] if index<24
                else [0,-12*math.cos(angle),12*math.sin(angle)],
                camera_target=None if index<24 else [0,0,0],
                horizontal_width_R=None if index<24 else 1.25,
                hard_cut=index==24)


def require_safe(row,multiplier=1):
    if multiplier not in (1,3): raise ValueError('unsupported multiplier')
    if shape_gap(row['state'],multiplier)<-1e-10: raise ValueError('shape would interpenetrate')
    return True


def build(index,row):
    import bpy
    from mathutils import Vector
    require_safe(row)
    before=digest(row)
    local=copy.deepcopy(row)
    # The selected near-contact window has no capped spin. Enforce that this
    # reused still builder preserves both physical spins, including B's phase.
    physical=[b['spin_rad'] for b in row['state']['bodies']]
    local['display_spin_a_rad']=physical[0]
    if abs(physical[1]-physical[0]-math.pi/2)>1e-9: raise ValueError('unexpected physical spin phase')
    scene,info=still_build('03_coast' if index<24 else '06_touch',local,1,SIZE,4)
    p=parameters(index)
    if index<24:
        from render.coast_motion import animate
        environment=animate(scene,p['environment_seconds'])
    else:
        scene.camera.location=p['camera_position']
        scene.camera.rotation_euler=(-scene.camera.location).to_track_quat('-Z','Y').to_euler()
        # A low-opacity cloud film lies on the true mesh; expansion only in Y/Z
        # leaves the exact inward X tips unchanged and cannot fill the gap.
        from render.look import _shell
        mist=bpy.data.materials.new('T14D illustrative attached mist');mist.use_nodes=True
        n=mist.node_tree.nodes;l=mist.node_tree.links;n.clear()
        out=n.new('ShaderNodeOutputMaterial');mix=n.new('ShaderNodeMixShader')
        clear=n.new('ShaderNodeBsdfTransparent');air=n.new('ShaderNodeBsdfDiffuse')
        air.inputs['Color'].default_value=(.30,.45,.60,1)
        uv=n.new('ShaderNodeUVMap');uv.uv_map='Geography'
        add=n.new('ShaderNodeVectorMath');add.operation='ADD'
        add.inputs[1].default_value=(.024*p['environment_seconds'],0,0)
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8;noise.inputs['Detail'].default_value=1
        weight=n.new('ShaderNodeMath');weight.operation='MULTIPLY';weight.inputs[1].default_value=.15
        l.new(uv.outputs[0],add.inputs[0]);l.new(add.outputs[0],noise.inputs['Vector'])
        l.new(noise.outputs['Fac'],weight.inputs[0]);l.new(weight.outputs[0],mix.inputs[0])
        l.new(clear.outputs[0],mix.inputs[1]);l.new(air.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
        for body in row['state']['bodies']: _shell(body,'T14D_Mist',mist,.0006)
        environment=dict(mist_uv_drift=.024*p['environment_seconds'],phase=p['environment_seconds'])
    scene.cycles.seed=42;scene.cycles.use_animated_seed=False
    if digest(row)!=before: raise RuntimeError('mutated input')
    info.update(camera=camera_info(scene),physical_spins=physical,display_spins=physical,
                environment=environment,parameters=p,input_row_sha256=before,
                illustrative=['geometric waves, foam and drifting mist/cloud film'] if index<24 else ['surface fill light','surface attached drifting mist'],
                mesh_projected_gap_px=mesh_projection_gap(row['state'],1.25,SIZE[0]) if index>=24 else None)
    return scene,info


def render_one(index,row,run=RUN):
    import bpy
    run=Path(run);output=run/'raw'/f'{index:06}.png';log=run/'logs'/f'{index:06}.log'
    sidecar=run/'metadata'/f'{index:06}.json'
    if output.exists() or sidecar.exists(): raise ValueError('refuse to rerender existing pilot frame')
    for p in (output,log,sidecar):p.parent.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();scene,info=build(index,row);scene.render.filepath=str(output)
    sys.stdout.flush();saved=os.dup(1)
    try:
        with log.open('w') as stream:
            os.dup2(stream.fileno(),1)
            print('T14D_REAL_RENDER',index,'source',row['frame'],flush=True)
            bpy.ops.render.render(write_still=True)
            print('T14D_RENDER_FINISHED',index,flush=True)
    finally:os.dup2(saved,1);os.close(saved)
    info.update(output_frame=index,source_frame=row['frame'],t_s=row['t_s'],source_shot=row['shot'],local=row['local'],
                state_sha256=digest(row['state']),engine='CYCLES',device='CPU',threads=4,denoising=False,
                samples=4,seed=42,size=list(SIZE),blender=bpy.app.version_string,
                render_seconds=time.perf_counter()-start,raw_png_sha256=sha(output),render_log_sha256=sha(log))
    sidecar.write_text(json.dumps(info,sort_keys=True)+'\n')
    print('T14D_FRAME',index,round(info['render_seconds'],3),flush=True)
    return info


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_inputs(run=RUN):
    run=Path(run);rows=select();infos=[]
    for index,row in enumerate(rows):
        path=run/'raw'/f'{index:06}.png';sidecar=run/'metadata'/f'{index:06}.json';log=run/'logs'/f'{index:06}.log'
        if not sidecar.is_file() or not log.is_file():raise ValueError('missing evidence')
        info=json.loads(sidecar.read_text());validate_image(path,SIZE)
        if (info['output_frame'],info['source_frame'],info['state_sha256'],info['input_row_sha256'])!=(index,row['frame'],digest(row['state']),digest(row)):raise ValueError('source mismatch')
        if info['raw_png_sha256']!=sha(path) or info['render_log_sha256']!=sha(log):raise ValueError('digest mismatch')
        if 'T14D_RENDER_FINISHED' not in log.read_text():raise ValueError('unfinished render')
        if (info['engine'],info['device'],info['samples'],info['seed'],info['denoising'])!=('CYCLES','CPU',4,42,False):raise ValueError('render settings mismatch')
        infos.append(info)
    return infos


def artifacts():
    infos=validate_inputs();DELIVERY.mkdir(parents=True,exist_ok=True)
    (DELIVERY/'frames.jsonl').write_text(''.join(json.dumps(i,sort_keys=True)+'\n' for i in infos))
    # All frames remain actual Cycles PNGs; the only overlay explains the cut.
    vf="drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Coast - illustrative waves':fontsize=12:fontcolor=white:x=10:y=10:enable='lt(n,24)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Time omitted - contact approach':fontsize=12:fontcolor=white:x=10:y=10:enable='between(n,24,82)'"
    temp=RUN/'pilot.tmp.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',str(RUN/'raw/%06d.png'),'-frames:v','84','-vf',vf,'-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-an','-threads','4',str(temp)],check=True)
    probe=json.loads(subprocess.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(temp)],check=True,capture_output=True).stdout)
    streams=probe['streams'];video=streams[0]
    if len(streams)!=1 or video['codec_type']!='video' or video['nb_read_frames']!='84' or video['r_frame_rate']!='24/1' or abs(float(probe['format']['duration'])-3.5)>1e-6:raise ValueError('invalid video')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(temp),'-f','null','-'],check=True)
    os.replace(temp,DELIVERY/'pilot.mp4')
    decoded=RUN/'decoded';decoded.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(DELIVERY/'pilot.mp4'),'-vsync','0','-start_number','0','-threads','1',str(decoded/'%06d.png')],check=True)
    sheet=RUN/'sheet';sheet.mkdir(exist_ok=True)
    ids=(0,6,12,18,23,24,35,36,48,60,72,83)
    for j,i in enumerate(ids):
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(decoded/f'{i:06}.png'),'-vf',f"pad=384:242:0:26:color=0x111722,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='output {i} - source {infos[i]['source_frame']}':fontsize=13:fontcolor=white:x=10:y=6",'-frames:v','1','-threads','1',str(sheet/f'{j:02}.png')],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','1','-i',str(sheet/'%02d.png'),'-vf','tile=3x4','-frames:v','1','-q:v','2','-threads','1',str(DELIVERY/'contact_sheet.jpg')],check=True)
    (RUN/'probe.json').write_text(json.dumps(probe,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser();p.add_argument('--render',default='');p.add_argument('--artifacts',action='store_true')
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args=p.parse_args(argv)
    if args.render:
        ids=tuple(map(int,args.render.split(',')))
        if ids not in BATCHES:raise ValueError('render must be one of four approved batches')
        ledger=RUN/'batches.json';batches=json.loads(ledger.read_text()) if ledger.exists() else []
        if len(batches)>=4 or sum(b['wall_seconds'] for b in batches)>=600:raise ValueError('render budget exhausted')
        if ids!=BATCHES[len(batches)]:raise ValueError('batch order mismatch')
        if len(batches)==1:
            # Preserve the three first-batch coast diagnostics exactly once.
            for i in (0,12,23):
                for folder,suffix in (('raw','.png'),('logs','.log'),('metadata','.json')):
                    source=RUN/folder/f'{i:06}{suffix}'
                    destination=RUN/'diagnostic'/folder/f'{i:06}{suffix}'
                    if source.exists():
                        if destination.exists():raise ValueError('diagnostic already preserved')
                        destination.parent.mkdir(parents=True,exist_ok=True)
                        os.replace(source,destination)
        started=time.perf_counter();rows=select();completed=[]
        try:
            for i in ids:
                if sum(b['wall_seconds'] for b in batches)+time.perf_counter()-started>=600:raise RuntimeError('600s rendering ceiling reached')
                render_one(i,rows[i]);completed.append(i)
        finally:
            batches.append(dict(requested=list(ids),completed=completed,wall_seconds=time.perf_counter()-started))
            ledger.write_text(json.dumps(batches,indent=2)+'\n')
    if args.artifacts:artifacts()

if __name__=='__main__':main()
