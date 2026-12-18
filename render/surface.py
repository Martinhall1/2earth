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


def material():
    existing=bpy.data.materials.get('EarthSurface')
    if existing: return existing
    raw_polygons=json.loads((ROOT/'assets/continents.json').read_text(encoding='utf-8'))['polygons']
    polygons=[p for raw in raw_polygons for p in expand_dateline(raw)]
    width,height=720,360
    mask=bytearray(width*height)
    for y in range(height):
        lat=(y+0.5)*180/height-90
        for x in range(width):
            lon=(x+0.5)*360/width-180
            phi=math.radians(lat); theta=math.radians(lon)
            a=math.cos(phi)*math.cos(theta); b=math.cos(phi)*math.sin(theta); c=math.sin(phi)
            wobble=0.6*math.sin(57*a+19*b)*math.sin(39*c+11*b)+0.3*math.sin(113*b+27*c)
            if land_at(lon+wobble,lat+0.65*wobble,polygons): mask[y*width+x]=1
    pixels=[]
    for y in range(height):
        lat=(y+0.5)*180/height-90
        for x in range(width):
            lon=(x+0.5)*360/width-180
            land=mask[y*width+x]
            nearby=sum(mask[max(0,min(height-1,y+dy))*width+(x+dx)%width] for dy in (-3,0,3) for dx in (-3,0,3))/9
            phi=math.radians(lat); theta=math.radians(lon)
            xx=math.cos(phi)*math.cos(theta); yy=math.cos(phi)*math.sin(theta); zz=math.sin(phi)
            variation=(math.sin(13*xx+7*yy)*math.sin(11*zz-4*xx)+math.sin(35*yy+9*zz)*math.sin(19*xx)+0.25*math.sin(75*xx+30*yy)*math.sin(53*zz+12*yy))/2.25
            if land:
                def region(cx,cy,sx,sy):
                    return math.exp(-((lon-cx)/sx)**2-((lat-cy)/sy)**2)
                desert=min(1,1.45*max(region(13,23,35,15),region(47,24,17,13),region(135,-25,23,12),region(105,43,24,9)))
                ice=max(max(0,min(1,(abs(lat)-55+2*variation)/14)),region(-42,72,20,14))
                forest=(0.13,0.23,0.13); sand=(0.38,0.30,0.18); snow=(0.58,0.60,0.59)
                base=tuple((forest[k]*(1-desert)+sand[k]*desert)*(1-ice)+snow[k]*ice for k in range(3))
                color=tuple(max(0,min(1,v*(1+0.18*variation))) for v in base)
            else:
                shore=min(1,nearby*1.5)
                color=(0.009+0.008*shore,0.035+0.08*shore,0.10+0.09*shore)
                color=tuple(max(0,v*(1+0.10*variation)) for v in color)
            pixels.extend((*color,float(land)))
    image=bpy.data.images.new('Geography',width=width,height=height,alpha=True,float_buffer=False)
    image.colorspace_settings.name='Non-Color'; image.pixels.foreach_set(pixels); image.update()
    mat=bpy.data.materials.new('EarthSurface');mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    shader=nodes.get('Principled BSDF'); shader.inputs['Metallic'].default_value=0
    tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='REPEAT';tex.interpolation='Linear'
    links.new(tex.outputs['Color'],shader.inputs['Base Color'])
    rough=nodes.new('ShaderNodeMath');rough.operation='MULTIPLY_ADD';rough.inputs[1].default_value=0.45;rough.inputs[2].default_value=0.28
    links.new(tex.outputs['Alpha'],rough.inputs[0]);links.new(rough.outputs[0],shader.inputs['Roughness'])
    return mat
