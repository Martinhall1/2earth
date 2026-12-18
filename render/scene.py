"""Create a neutral 3D composition from one exported physical state."""
import math
import bpy
from mathutils import Vector

R = 6371000
SAMPLES = 8


def build(row, meta, cfg, profile):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = cfg[profile]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.color = (0.035, 0.035, 0.035)
    mat = bpy.data.materials.new('Grey')
    mat.diffuse_color = (0.5, 0.5, 0.5, 1)
    mat.use_nodes = True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1)
    for body in row['bodies']:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=[v/R for v in body['xyz_m']])
        obj=bpy.context.object
        obj.name=body['id']
        obj.scale=[v/R for v in body['axes_m']]
        obj.data.materials.append(mat)
        for face in obj.data.polygons: face.use_smooth=True
    width=8 if row['shot']=='S4' else max(8, 1.1*(row['d_m']/R+2))
    bpy.ops.object.camera_add(location=(0,-width*2,width*0.2))
    camera=bpy.context.object
    camera.name='Camera'
    camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'; camera.data.ortho_scale=width
    camera.data.clip_end=max(10000,width*10)
    scene.camera=camera
    bpy.ops.object.light_add(type='SUN', location=(-4,-6,8))
    light=bpy.context.object
    light.rotation_euler=(Vector((0,0,0))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=2
    return scene
