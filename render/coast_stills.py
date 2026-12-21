"""T14C local coast: geometric scenery, with a physically placed companion.

The kilometre-scale shore, waves, clouds and mist are illustrative scenery.
The companion direction, size and distorted surface come from the input state.
"""
import math
from render.story_ground import ground_view


def view(row, coast=False):
    result = ground_view(row)
    result.update(position=[.65, -.8, .032 if coast else .105],
                  elevation_deg=8 if coast else 15,
                  heading_deg=-5, fov_deg=86 if coast else 74)
    p = result['companion']
    result['companion_elevation_deg'] = math.degrees(math.atan2(p[2], math.hypot(p[0], p[1])))
    result['spherical_diameter_deg'] = math.degrees(2 * result['angular_radius_rad'])
    # Also report the actual distorted mesh's visible angular extent, instead of
    # silently treating its axial bulge as an undeformed sphere.
    from render.geometry import vertices_faces
    n=result['normal']
    forward=(math.sqrt(1-n[0]*n[0]), n[0], 0)
    right=(0,0,-1)
    elevations=[]; headings=[]
    for point in vertices_faces(row['state']['bodies'][1])[0]:
        q=[result['companion'][i]+6371*sum(a*b for a,b in zip(axis,point))-result['position'][i]
           for i,axis in enumerate((right,forward,n))]
        elevations.append(math.degrees(math.atan2(q[2],math.hypot(q[0],q[1]))))
        headings.append(math.degrees(math.atan2(q[0],q[1])))
    result['mesh_elevation_range_deg']=[min(elevations),max(elevations)]
    result['mesh_horizontal_diameter_deg']=max(headings)-min(headings)
    return result


def build(scene, row, state, camera, coast=False):
    import bpy
    from mathutils import Matrix, Vector
    from render.surface import mesh, material
    from render.look import _cloud_material
    v = view(row, coast)
    world = scene.world
    world.use_nodes = True
    n, links = world.node_tree.nodes, world.node_tree.links
    n.clear()
    out = n.new('ShaderNodeOutputWorld')
    bg = n.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = .55
    coord = n.new('ShaderNodeTexCoord'); split = n.new('ShaderNodeSeparateXYZ')
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.36, .49, .62, 1)
    ramp.color_ramp.elements[1].position = .7
    ramp.color_ramp.elements[1].color = (.055, .16, .34, 1)
    links.new(coord.outputs['Normal'], split.inputs[0])
    links.new(split.outputs['Z'], ramp.inputs[0]); links.new(ramp.outputs[0], bg.inputs['Color'])
    links.new(bg.outputs[0], out.inputs[0])

    def mat(name, color, rough=.8):
        m = bpy.data.materials.new(name); m.use_nodes = True
        s = m.node_tree.nodes.get('Principled BSDF')
        s.inputs['Base Color'].default_value = (*color, 1)
        s.inputs['Roughness'].default_value = rough
        return m

    water = mat('Illustrative ocean', (.012, .085, .125), .27)
    wn, wl = water.node_tree.nodes, water.node_tree.links
    noise = wn.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 45
    noise.inputs['Detail'].default_value = 3
    bump = wn.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .3
    bump.inputs['Distance'].default_value = .008
    wl.new(noise.outputs['Fac'], bump.inputs['Height'])
    wl.new(bump.outputs['Normal'], wn['Principled BSDF'].inputs['Normal'])
    geom=wn.new('ShaderNodeNewGeometry'); separate=wn.new('ShaderNodeSeparateXYZ')
    foam_ramp=wn.new('ShaderNodeValToRGB')
    foam_ramp.color_ramp.elements[0].position=.013
    foam_ramp.color_ramp.elements[0].color=(.012,.085,.125,1)
    foam_ramp.color_ramp.elements[1].position=.0165
    foam_ramp.color_ramp.elements[1].color=(.65,.74,.73,1)
    wl.new(geom.outputs['Position'],separate.inputs[0])
    perturb=wn.new('ShaderNodeMath'); perturb.operation='MULTIPLY_ADD'
    perturb.inputs[1].default_value=.007; perturb.inputs[2].default_value=-.0035
    add=wn.new('ShaderNodeMath'); add.operation='ADD'
    wl.new(noise.outputs['Fac'],perturb.inputs[0]); wl.new(separate.outputs['Z'],add.inputs[0])
    wl.new(perturb.outputs[0],add.inputs[1]); wl.new(add.outputs[0],foam_ramp.inputs[0])
    wl.new(foam_ramp.outputs[0],wn['Principled BSDF'].inputs['Base Color'])
    rock = mat('Layered grey brown cliff', (.16, .135, .10))
    rn, rl = rock.node_tree.nodes, rock.node_tree.links
    tex = rn.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = 24
    bump = rn.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .65
    bump.inputs['Distance'].default_value = .035
    rl.new(tex.outputs['Fac'], bump.inputs['Height']); rl.new(bump.outputs['Normal'], rn['Principled BSDF'].inputs['Normal'])
    foam = mat('Illustrative white foam', (.66, .75, .73), .65)
    grass = mat('Sparse cliff vegetation', (.095, .13, .065))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=6371, location=(0, 0, -6371))
    ocean = bpy.context.object; ocean.name = 'True curved sea horizon'; ocean.data.materials.append(water)
    for p in ocean.data.polygons: p.use_smooth = True

    def surface(name, vertices, faces, material):
        data = bpy.data.meshes.new(name); data.from_pydata(vertices, [], faces); data.update()
        obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj)
        data.materials.append(material)
        for p in data.polygons: p.use_smooth = True
        return obj

    def shore(y): return -.5 + .34 * math.sin(y * .60) + .1 * math.sin(y * 1.8)
    # Continuous cliff wall plus top, receding along the left edge.
    verts, faces = [], []
    for j in range(151):
        y = -2 + j * .12; x = shore(y)
        height = .22 + .05 * math.sin(y * 1.4) + .022 * math.sin(y * 5)
        verts.extend([(x, y, -.025), (x-.075, y, height), (x-2, y, height+.04)])
    for j in range(150):
        k=j*3; faces.extend([(k,k+3,k+4,k+1),(k+1,k+4,k+5,k+2)])
    cliff = surface('Illustrative receding coast and cliff', verts, faces, rock)
    cliff.data.materials.append(grass)
    for i,p in enumerate(cliff.data.polygons): p.material_index = i % 2
    # Waves are three-dimensional; white foam follows crests and nearshore water.
    verts, faces = [], []
    for j in range(401):
        y = -2 + j*.03
        for i in range(241):
            x=-2+i*.03
            crest = math.sin(y*24 + x*9 + math.sin(x*7))
            z=.006+.008*crest + .003*math.sin(y*43-x*7)
            verts.append((x,y,z))
    for j in range(400):
        for i in range(240):
            k=j*241+i; faces.append((k,k+1,k+242,k+241))
    waves=surface('Illustrative ocean wave ridges',verts,faces,water)
    waves.data.materials.append(foam)
    for p in waves.data.polygons:
        x,y,z=p.center
        p.material_index=0
    for i in range(18):
        y=-.3+i*.34; x=shore(y)+.12+.13*math.sin(i*3.7)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x,y,.01))
        obj=bpy.context.object; obj.name='Illustrative shore reef'
        obj.scale=(.08+.03*math.sin(i),.12,.045+.018*math.cos(i)); obj.data.materials.append(rock)

    body=state['bodies'][1]
    data=mesh(body)
    for vertex in data.vertices: vertex.co *= 6371
    companion=bpy.data.objects.new('B actual simulated scale and direction',data)
    scene.collection.objects.link(companion); companion.location=v['companion']
    up=Vector(v['normal']); forward=Vector((1,0,0))-up*up.x; forward.normalize()
    basis=Matrix((forward.cross(up).normalized(),forward,up))
    companion.rotation_euler=basis.to_euler(); data.materials.append(material())
    for p in data.polygons: p.use_smooth=True
    clouds=data.copy()
    for vertex in clouds.vertices: vertex.co *= 1.0008
    cloud=bpy.data.objects.new('B UV locked cloud bands',clouds); scene.collection.objects.link(cloud)
    cloud.location=companion.location; cloud.rotation_euler=companion.rotation_euler
    clouds.materials.clear(); clouds.materials.append(_cloud_material(False))
    # Low horizon haze occupies a bounded local volume, never a substitute planet.
    mist=bpy.data.materials.new('Illustrative sea mist'); mist.use_nodes=True
    mn,ml=mist.node_tree.nodes,mist.node_tree.links; mn.clear()
    out=mn.new('ShaderNodeOutputMaterial'); volume=mn.new('ShaderNodeVolumePrincipled')
    volume.inputs['Density'].default_value=.016; volume.inputs['Color'].default_value=(.42,.52,.62,1)
    ml.new(volume.outputs['Volume'],out.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,35,.35))
    haze=bpy.context.object; haze.name='Illustrative distant sea mist'; haze.scale=(100,40,.65); haze.data.materials.append(mist)
    bpy.ops.object.light_add(type='SUN',location=(-3,-4,6))
    sun=bpy.context.object; sun.data.energy=2.4; sun.data.angle=math.radians(5)
    sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    elev=math.radians(v['elevation_deg']); heading=math.radians(v['heading_deg'])
    p=v['position']; target=[p[0]+10*math.sin(heading),p[1]+10*math.cos(heading),p[2]+10*math.tan(elev)]
    camera(scene,p,target,fov=v['fov_deg'])
    scene.camera.data.clip_end=100000
    return scene,dict(ground=v, illustrative=['coast geometry','cloud sea','waves and foam','sea mist'])
