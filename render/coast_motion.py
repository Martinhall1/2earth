"""Bounded, illustrative coast motion; simulation geometry remains immutable."""
import math


def wave_height(x, y, seconds):
    # A coherent non-periodic breaking ridge travels toward the foreground.
    ridge = -.55 - .15 * seconds + .025 * math.sin(3.1*x) + .015*math.sin(8.7*x+1)
    crest = math.exp(-((y-ridge)/(.055+.012*math.sin(4*x)**2))**2)
    broken = .72+.18*math.sin(5.1*x+seconds*2)+.10*math.sin(12.3*x-seconds)
    return .004 + .005*math.sin(y*19+x*7-seconds*4.2) + .030*crest*broken


def animate(scene, seconds):
    import bpy
    from mathutils import Vector
    waves=bpy.data.objects['Illustrative ocean wave ridges']
    for vertex in waves.data.vertices:
        x,y,_=vertex.co
        vertex.co.z=wave_height(x,y,seconds)
    waves.data.update()
    # Foam is height-selected in the old continuous material, so it grows and
    # recedes with these actual vertices rather than with a random image seed.
    water=waves.data.materials[0]
    for node in water.node_tree.nodes:
        if node.bl_idname=='ShaderNodeValToRGB':
            node.color_ramp.elements[0].position=.014
            node.color_ramp.elements[1].position=.019
    haze=bpy.data.objects['Illustrative distant sea mist']
    haze.location.x=.8*seconds
    material=haze.data.materials[0]; n=material.node_tree.nodes; l=material.node_tree.links
    volume=next(x for x in n if x.bl_idname=='ShaderNodeVolumePrincipled')
    coord=n.new('ShaderNodeTexCoord'); add=n.new('ShaderNodeVectorMath'); add.operation='ADD'
    add.inputs[1].default_value=(seconds*.18,0,0)
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6;noise.inputs['Detail'].default_value=1
    density=n.new('ShaderNodeMath');density.operation='MULTIPLY';density.inputs[1].default_value=.045
    l.new(coord.outputs['Generated'],add.inputs[0]);l.new(add.outputs[0],noise.inputs['Vector'])
    l.new(noise.outputs['Fac'],density.inputs[0]);l.new(density.outputs[0],volume.inputs['Density'])
    cloud=bpy.data.objects['B UV locked cloud bands']
    material=cloud.data.materials[0]; n=material.node_tree.nodes;l=material.node_tree.links
    uv=next(x for x in n if x.bl_idname=='ShaderNodeUVMap')
    texture=next(x for x in n if x.bl_idname=='ShaderNodeTexImage')
    drift=n.new('ShaderNodeVectorMath');drift.operation='ADD';drift.inputs[1].default_value=(.012*seconds,0,0)
    l.new(uv.outputs['UV'],drift.inputs[0]);l.new(drift.outputs[0],texture.inputs['Vector'])
    camera=scene.camera
    camera.location.x += .035*seconds
    camera.location.y += .018*seconds
    # Keep a common view direction; the scene supplies the actual companion.
    return dict(wave_seconds=seconds, crest_center_y=-.55-.15*seconds,
                mist_drift_x=.8*seconds,cloud_uv_drift=.012*seconds,
                wave_samples=[wave_height(x,y,seconds) for x,y in ((.5,.1),(.8,.2),(1,.3))])
