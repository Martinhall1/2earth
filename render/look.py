"""Fixed world lighting and thin, UV-locked approach layers.

No simulation is advanced here. The caller supplies exported blur/vapor weights.
"""
import math
import bpy
from mathutils import Vector
from render.surface import _image


def _shell(body, name, material, thickness):
    source=bpy.data.objects[body['id']]
    mesh=source.data.copy()
    # Expand transverse to approach only: never advance the inward X tip.
    for v in mesh.vertices:
        v.co.y *= 1+thickness
        v.co.z *= 1+thickness
    obj=bpy.data.objects.new(body['id']+name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=source.location
    mesh.materials.clear(); mesh.materials.append(material)
    return obj


def _cloud_material(blur):
    mat=bpy.data.materials.new('CloudLayer');mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');mix=n.new('ShaderNodeMixShader')
    transparent=n.new('ShaderNodeBsdfTransparent');cloud=n.new('ShaderNodeBsdfPrincipled')
    cloud.inputs['Base Color'].default_value=(.82,.87,.93,1);cloud.inputs['Roughness'].default_value=.85
    uv=n.new('ShaderNodeUVMap');uv.uv_map='Geography'
    tex=n.new('ShaderNodeTexImage');tex.name='Cloud Coverage';tex.image=_image('clouds','Non-Color');tex.extension='REPEAT'
    l.new(uv.outputs['UV'],tex.inputs['Vector'])
    red=n.new('ShaderNodeSeparateColor');l.new(tex.outputs['Color'],red.inputs['Color'])
    coverage=n.new('ShaderNodeMapRange');coverage.name='Sparse Coverage';coverage.clamp=True
    coverage.inputs['From Min'].default_value=.27;coverage.inputs['From Max'].default_value=.85
    coverage.inputs['To Max'].default_value=.64 if blur else .72
    l.new(red.outputs['Red'],coverage.inputs['Value'])
    l.new(coverage.outputs['Result'],mix.inputs[0]);l.new(transparent.outputs[0],mix.inputs[1]);l.new(cloud.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
    return mat


def _air_material(vapor):
    mat=bpy.data.materials.new('ThinAtmosphere');mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');mix=n.new('ShaderNodeMixShader')
    transparent=n.new('ShaderNodeBsdfTransparent');air=n.new('ShaderNodeBsdfDiffuse')
    air.inputs['Color'].default_value=(.11,.30,.55,1);air.inputs['Roughness'].default_value=1
    layer=n.new('ShaderNodeLayerWeight');power=n.new('ShaderNodeMath');power.operation='POWER';power.inputs[1].default_value=5
    l.new(layer.outputs['Facing'],power.inputs[0])
    weight=n.new('ShaderNodeMath');weight.name='Exported Vapor';weight.operation='MULTIPLY';weight.inputs[1].default_value=.10
    # Compression mist stays on the skin near the world-space contact plane.
    # It cannot bridge empty space; only the exported vapor controls intensity.
    geometry=n.new('ShaderNodeNewGeometry');split=n.new('ShaderNodeSeparateXYZ')
    absolute=n.new('ShaderNodeMath');absolute.operation='ABSOLUTE'
    region=n.new('ShaderNodeMapRange');region.clamp=True
    region.inputs['From Max'].default_value=.06
    region.inputs['To Min'].default_value=.08*vapor;region.inputs['To Max'].default_value=0
    add=n.new('ShaderNodeMath');add.operation='ADD';add.inputs[1].default_value=.10
    l.new(geometry.outputs['Position'],split.inputs[0]);l.new(split.outputs['X'],absolute.inputs[0])
    l.new(absolute.outputs[0],region.inputs['Value']);l.new(region.outputs['Result'],add.inputs[0])
    l.new(add.outputs[0],weight.inputs[1])
    l.new(power.outputs[0],weight.inputs[0]);l.new(weight.outputs[0],mix.inputs[0]);l.new(transparent.outputs[0],mix.inputs[1]);l.new(air.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
    return mat


def apply(row, meta, profile, clouds=True):
    if profile not in ('preview','final'): raise ValueError('unknown look profile')
    vapor=row['effects']['vapor']
    if not 0<=vapor<=1: raise ValueError('vapor must be in [0,1]')
    if type(meta['blur']) is not bool: raise ValueError('blur must be boolean')
    scene=bpy.context.scene
    scene.cycles.seed=42
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0;scene.view_settings.gamma=1
    world=scene.world;world.use_nodes=True;n=world.node_tree.nodes;l=world.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputWorld');mix=n.new('ShaderNodeMixShader');path=n.new('ShaderNodeLightPath')
    fill=n.new('ShaderNodeBackground');fill.name='Ambient Fill';fill.inputs['Color'].default_value=(.12,.16,.23,1);fill.inputs['Strength'].default_value=.24
    background=n.new('ShaderNodeBackground');background.name='Near Black';background.inputs['Color'].default_value=(.00015,.0002,.0003,1)
    l.new(path.outputs['Is Camera Ray'],mix.inputs[0]);l.new(fill.outputs[0],mix.inputs[1]);l.new(background.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    sun=next(o for o in scene.objects if o.type=='LIGHT');sun.data.energy=2.5;sun.data.angle=math.radians(8)
    sun.location=(-4,-6,8);sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    # Use exported overspeed flag to soften high-frequency contrast, never rotate UVs.
    mat=bpy.data.materials['EarthSurface'];n=mat.node_tree.nodes;l=mat.node_tree.links
    if 'Overspeed Average' not in n:
        fade=n.new('ShaderNodeMixRGB');fade.name='Overspeed Average';fade.inputs[2].default_value=(.12,.18,.21,1)
        l.new(n['Daymap'].outputs['Color'],fade.inputs[1])
    l.new(n['Overspeed Average'].outputs[0],n['Principled BSDF'].inputs['Base Color'])
    n['Overspeed Average'].inputs[0].default_value=.12 if meta['blur'] else 0
    air=_air_material(vapor);cloud=_cloud_material(meta['blur']) if clouds else None
    for body in row['bodies']:
        if clouds: _shell(body,'Clouds',cloud,.0008)
        _shell(body,'Atmosphere',air,.0015)
