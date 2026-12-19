"""Create a neutral 3D composition from one exported physical state."""
import math
import bpy
from mathutils import Vector
from render.camera import pose
from render.surface import mesh as surface_mesh, material as surface_material

R = 6371000
SAMPLES = 8


def build(row, meta, cfg, profile, mode=None, clouds=True):
    use_look = mode is not None
    if mode is None:
        mode = "B"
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
    scene.world.use_nodes = False
    scene.world.color = (0.035, 0.035, 0.035)
    mat=surface_material()
    # Restore the T11B material if a caller switches back after a T12 build.
    mat.node_tree.links.new(mat.node_tree.nodes["Daymap"].outputs["Color"],mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    view=pose(row,meta,cfg,mode)
    for body in row['bodies']:
        mesh=surface_mesh(body)
        for v in mesh.vertices: v.co *= view['display_scale']
        obj=bpy.data.objects.new(body['id'],mesh); scene.collection.objects.link(obj)
        obj.location=[v/R for v in body['xyz_m']]
        obj.data.materials.append(mat)
        for face in obj.data.polygons: face.use_smooth=True
    bpy.ops.object.camera_add(location=view['position'])
    camera=bpy.context.object; camera.name='Camera'
    camera.rotation_euler=(Vector(view['target'])-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type=view['projection']
    if view['projection']=='ORTHO': camera.data.ortho_scale=view['width']
    else:
        camera.data.sensor_fit='HORIZONTAL'; camera.data.angle=math.radians(view['fov_deg'])
    camera.data.clip_start=0.01; camera.data.clip_end=100000
    scene.camera=camera
    bpy.ops.object.light_add(type='SUN', location=(-4,-6,8))
    light=bpy.context.object
    light.rotation_euler=(Vector((0,0,0))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=2
    if use_look:
        from render.look import apply
        apply(row,meta,profile,clouds=clouds)
    return scene
