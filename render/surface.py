"""Geographic material and rotating spherical UVs on the tidal mesh."""
import json
import math
from pathlib import Path
import bpy
from render.geometry import vertices_faces

ROOT=Path(__file__).resolve().parents[1]


def _inside(lon, lat, polygon):
    hit=False
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if (a[1]>lat)!=(b[1]>lat) and lon < (b[0]-a[0])*(lat-a[1])/(b[1]-a[1])+a[0]:
            hit=not hit
    return hit


def expand_dateline(polygon):
    """Unwrap crossing polygons and provide periodic copies for [-180,180)."""
    unwrapped=[list(polygon[0])]
    crossed=False
    offset=0
    previous=polygon[0][0]
    for lon,lat in polygon[1:]:
        delta=lon-previous
        if 180 < abs(delta) < 359.999:
            crossed=True
            offset += -360 if delta>0 else 360
        unwrapped.append([lon+offset,lat])
        previous=lon
    if not crossed: return [polygon]
    return [[[lon+shift,lat] for lon,lat in unwrapped] for shift in (-360,0,360)]


def land_at(lon,lat,polygons):
    lon=(lon+180)%360-180
    return any(_inside(lon,lat,p) for p in polygons)


def uv_direction(x,y,z,spin):
    angle=math.atan2(y,x)-spin
    return ((angle/(2*math.pi)+0.5)%1, math.asin(max(-1,min(1,z)))/math.pi+0.5)


def mesh(body):
    vertices,faces=vertices_faces(body)
    result=bpy.data.meshes.new(body['id']+'Surface')
    result.from_pydata(vertices,[],faces); result.update()
    layer=result.uv_layers.new(name='Geography')
    direction=1 if body['id']=='A' else -1
    uv=[]
    for i in range(97):
        u=-math.cos(math.pi*i/96); radius=math.sin(math.pi*i/96)
        for j in range(96):
            angle=2*math.pi*j/96
            uv.append(uv_direction(direction*u,radius*math.cos(angle),radius*math.sin(angle),body['spin_rad']))
    for poly in result.polygons:
        indices=list(poly.loop_indices)
        coords=[list(uv[result.loops[k].vertex_index]) for k in indices]
        # ±Z, not the ±X mesh tips, are the geographic poles.
        poles=[q for q,k in enumerate(indices) if (result.loops[k].vertex_index//96==48 and result.loops[k].vertex_index%96 in (24,72))]
        ordinary=[q for q in range(len(coords)) if q not in poles]
        if ordinary:
            anchor=coords[ordinary[0]][0]
            for q in ordinary:
                while coords[q][0]-anchor>0.5: coords[q][0]-=1
                while coords[q][0]-anchor< -0.5: coords[q][0]+=1
            for q in poles: coords[q][0]=sum(coords[k][0] for k in ordinary)/len(ordinary)
        for k,c in zip(indices,coords): layer.data[k].uv=c
    return result


def _image(name, color_space):
    path=(ROOT/'assets'/'earth'/f'{name}.jpg').resolve()
    if not path.is_file(): raise ValueError(f'missing texture: {path}')
    try:
        image=bpy.data.images.load(str(path),check_existing=True)
        image.colorspace_settings.name=color_space
        dimensions=tuple(image.size)  # Accessing size forces Blender's lazy decoder.
        if not image.has_data or dimensions==(0,0):
            raise ValueError(f'{name}: cannot decode {path}')
        if dimensions!=(8192,4096):
            raise ValueError(f'{name}: expected a decodable 8192x4096 image')
    except (RuntimeError, OSError) as exc:
        raise ValueError(f'{name}: cannot decode {path}: {exc}') from exc
    print(f'EARTH_MAP {name} {image.size[0]}x{image.size[1]} {color_space}',flush=True)
    return image


def material():
    existing=bpy.data.materials.get('EarthSurface')
    if existing: return existing
    images={'Daymap':_image('daymap','sRGB'), 'Specular':_image('specular','Non-Color'), 'Normal':_image('normal','Non-Color')}
    mat=bpy.data.materials.new('EarthSurface');mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    shader=nodes.get('Principled BSDF');shader.inputs['Metallic'].default_value=0
    shader.inputs['IOR'].default_value=1.33
    uv=nodes.new('ShaderNodeUVMap');uv.name='Geography UV';uv.uv_map='Geography'
    sep=nodes.new('ShaderNodeSeparateXYZ');links.new(uv.outputs['UV'],sep.inputs['Vector'])
    frac=nodes.new('ShaderNodeMath');frac.operation='FRACT';links.new(sep.outputs['X'],frac.inputs[0])
    vec=nodes.new('ShaderNodeCombineXYZ');links.new(frac.outputs[0],vec.inputs['X']);links.new(sep.outputs['Y'],vec.inputs['Y'])
    tex={}
    for name,image in images.items():
        node=nodes.new('ShaderNodeTexImage');node.name=name;node.label=name;node.image=image;node.extension='EXTEND';node.interpolation='Linear'
        links.new(vec.outputs['Vector'],node.inputs['Vector']);tex[name]=node
    links.new(tex['Daymap'].outputs['Color'],shader.inputs['Base Color'])
    split=nodes.new('ShaderNodeSeparateColor');split.name='Mask Red';links.new(tex['Specular'].outputs['Color'],split.inputs['Color'])
    mask=nodes.new('ShaderNodeMapRange');mask.name='Water Mask';mask.interpolation_type='SMOOTHSTEP';mask.clamp=True
    mask.inputs['From Min'].default_value=.2;mask.inputs['From Max'].default_value=.8
    links.new(split.outputs['Red'],mask.inputs['Value'])
    rough=nodes.new('ShaderNodeMath');rough.name='Land Ocean Roughness';rough.operation='MULTIPLY_ADD';rough.inputs[1].default_value=-.41;rough.inputs[2].default_value=.75
    links.new(mask.outputs['Result'],rough.inputs[0]);links.new(rough.outputs[0],shader.inputs['Roughness'])
    spec=nodes.new('ShaderNodeMath');spec.name='Land Ocean Specular';spec.operation='MULTIPLY_ADD';spec.inputs[1].default_value=-.12;spec.inputs[2].default_value=.30
    links.new(mask.outputs['Result'],spec.inputs[0]);links.new(spec.outputs[0],shader.inputs['Specular IOR Level'])
    land=nodes.new('ShaderNodeMath');land.name='Land Weight';land.operation='SUBTRACT';land.inputs[0].default_value=1
    links.new(mask.outputs['Result'],land.inputs[1])
    strength=nodes.new('ShaderNodeMath');strength.name='Normal Strength';strength.operation='MULTIPLY';strength.inputs[1].default_value=.20
    links.new(land.outputs[0],strength.inputs[0])
    normal=nodes.new('ShaderNodeNormalMap');normal.name='Terrain Normal';normal.space='TANGENT';normal.uv_map='Geography'
    links.new(tex['Normal'].outputs['Color'],normal.inputs['Color']);links.new(strength.outputs[0],normal.inputs['Strength']);links.new(normal.outputs['Normal'],shader.inputs['Normal'])
    return mat
