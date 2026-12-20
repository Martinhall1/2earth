"""Local 3D coast and horizon, with the companion placed from simulation."""
import math

R = 6371000


def ground_view(row, state=None):
    state = state or row['state']
    # Fixed ground longitude follows the displayed body rotation. A local rotating
    # tangent frame carries both the camera and the 3D shore.
    phase = row['display_spin_a_rad'] - 1454.724161367548
    theta = math.radians(-46) + phase
    normal = (math.cos(theta), math.sin(theta), 0)
    distance = state['d_m'] / R
    direction = [distance - normal[0], -normal[1], 0]
    up = sum(a * b for a, b in zip(direction, normal))
    horizontal = math.sqrt(sum(v * v for v in direction) - up * up)
    return dict(position=[0, -.6, .10], target=[0, horizontal * 6371, up * 6371],
                companion=[0, horizontal * 6371, up * 6371], normal=normal,
                angular_radius_rad=math.asin(min(1, 1 / math.sqrt(sum(v*v for v in direction)))),
                coast_demo=True)


def validate_ground_view(view):
    if not view.get('coast_demo') or len(view.get('position', [])) != 3:
        raise ValueError('invalid ground view')
    if not 0 < view['angular_radius_rad'] < math.pi / 2:
        raise ValueError('invalid companion scale')
    return True


def build(scene, row, state, camera):
    import bpy
    from mathutils import Vector
    from render.surface import material, mesh
    from render.story_preview import digest
    view = ground_view(row, state)
    validate_ground_view(view)
    world = scene.world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputWorld')
    bg = nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = .65
    coord = nodes.new('ShaderNodeTexCoord')
    separate = nodes.new('ShaderNodeSeparateXYZ')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0
    ramp.color_ramp.elements[0].color = (.35, .58, .8, 1)
    ramp.color_ramp.elements[1].position = .8
    ramp.color_ramp.elements[1].color = (.025, .10, .28, 1)
    links.new(coord.outputs['Normal'], separate.inputs[0])
    links.new(separate.outputs['Z'], ramp.inputs[0])
    links.new(ramp.outputs[0], bg.inputs['Color'])
    links.new(bg.outputs[0], out.inputs[0])

    def mat(name, color, rough):
        m = bpy.data.materials.new(name); m.use_nodes = True
        s = m.node_tree.nodes.get('Principled BSDF')
        s.inputs['Base Color'].default_value = (*color, 1)
        s.inputs['Roughness'].default_value = rough
        return m

    water = mat('Blue ocean', (.016, .12, .19), .28)
    sand = mat('Three dimensional coastline', (.25, .20, .12), .8)
    # A curved Earth provides the true horizon. Local waves are geometric.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=6371, location=(0, 0, -6371))
    horizon = bpy.context.object; horizon.name = 'Curved ocean horizon'
    horizon.data.materials.append(water)
    for p in horizon.data.polygons: p.use_smooth = True
    verts, faces = [], []
    for j in range(49):
        y = -2 + j * .16
        for i in range(49):
            x = -4 + i * .16
            shore = -.7 + .25 * math.sin(1.4 * y)
            land = max(0, shore - x)
            z = .015 * land + .009 * math.sin(x * 5 + y * 3) * min(1, land) if x < shore else .008 * math.sin(y * 34 + row['local'] / 24 * 2) * math.cos(x * 12)
            verts.append((x, y, z))
    for j in range(48):
        for i in range(48):
            k = j * 49 + i
            faces.append((k, k+1, k+50, k+49))
    data = bpy.data.meshes.new('Shore and waves'); data.from_pydata(verts, [], faces); data.update()
    obj = bpy.data.objects.new('3D shoreline', data); scene.collection.objects.link(obj)
    data.materials.append(water); data.materials.append(sand)
    for poly in data.polygons:
        x, y, _ = poly.center
        poly.material_index = int(x < -.7 + .25 * math.sin(1.4 * y))
        poly.use_smooth = True
    body = state['bodies'][1]
    data = mesh(body)
    for vertex in data.vertices: vertex.co *= 6371
    companion = bpy.data.objects.new('B in simulated direction and angular scale', data)
    scene.collection.objects.link(companion)
    companion.location = view['companion']
    # Transform approach X to the local ground tangent while preserving mesh shape.
    n = Vector(view['normal']); up = n
    forward = Vector((1, 0, 0)) - n * n.x
    forward.normalize()
    right = forward.cross(up).normalized()
    from mathutils import Matrix
    basis = Matrix((right, forward, up))
    companion.rotation_euler = basis.to_euler()
    data.materials.append(material())
    for p in data.polygons: p.use_smooth = True
    bpy.ops.object.light_add(type='SUN', location=(-3, -4, 6))
    sun = bpy.context.object; sun.data.energy = 2.3; sun.data.angle = math.radians(6)
    sun.rotation_euler = (Vector((0, 0, 0)) - sun.location).to_track_quat('-Z', 'Y').to_euler()
    # Coast looks lower across the visible shore; sky looks up at the companion.
    target = [0, 8, 2] if row['shot'] == 'coast' else [0, 8, 2.4]
    position = view['position'] if row['shot'] == 'sky' else [-.2, -.6, .025]
    camera(scene, position, target, fov=140)
    scene.camera.data.clip_end = 100000
    return scene, dict(state_sha256=digest(row['state']), ground=view,
                       display_spins=[b['spin_rad'] for b in state['bodies']],
                       coast_demo=True, shape_multiplier=1)
