import bpy, math, numpy as np
from mathutils import Vector
from mats import lin
from lib import coll

SUN_AZ, SUN_EL = 188, 43


def build(root):
    c = coll("00 Camera & light", root)
    sc = bpy.context.scene
    a, e = math.radians(SUN_AZ), math.radians(SUN_EL)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    L = bpy.data.lights.new("Sun", "SUN")
    L.energy = 4.9
    L.angle = math.radians(0.6)
    L.color = (1.0, 0.905, 0.76)
    o = bpy.data.objects.new("Sun", L)
    c.objects.link(o)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.location = d * 30
    w = bpy.data.worlds.new("Hazy winter sky")
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    N = t.nodes.new
    k = t.links.new
    tc = N("ShaderNodeTexCoord")
    sp = N("ShaderNodeSeparateXYZ")
    k(tc.outputs["Generated"], sp.inputs[0])
    r = N("ShaderNodeValToRGB")
    k(sp.outputs[2], r.inputs[0])
    E = r.color_ramp.elements
    E[0].position = 0
    E[0].color = lin((232, 236, 242))
    E[1].position = 1
    E[1].color = lin((196, 208, 236))
    for p, q in ((0.18, (222, 232, 246)), (0.45, (198, 211, 238))):
        x = E.new(p)
        x.color = lin(q)
    dot = N("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    k(tc.outputs["Generated"], dot.inputs[0])
    dot.inputs[1].default_value = d
    pw = N("ShaderNodeMapRange")
    k(dot.outputs["Value"], pw.inputs[0])
    pw.inputs[1].default_value = 0.35
    pw.inputs[2].default_value = 1.0
    pw.interpolation_type = "SMOOTHSTEP"
    mx = N("ShaderNodeMix")
    mx.data_type = "RGBA"
    k(pw.outputs[0], mx.inputs[0])
    k(r.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (1.5, 1.42, 1.3, 1)
    bg = N("ShaderNodeBackground")
    k(mx.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = 1.85
    ow = N("ShaderNodeOutputWorld")
    k(bg.outputs[0], ow.inputs[0])

    def cam(name, p, look, lens=24, pano=False):
        q = bpy.data.cameras.new(name)
        ob = bpy.data.objects.new(name, q)
        c.objects.link(ob)
        ob.location = p
        q.clip_start = 0.03
        q.clip_end = 400
        if pano:
            q.lens = 16
            q.type = "PANO"
            q.panorama_type = "EQUIRECTANGULAR"
            ob.rotation_euler = (math.pi / 2, 0, 0)
        else:
            ob.rotation_euler = (Vector(look) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            q.lens = lens
        return ob

    l = bpy.data.lights.new("Hall bulb", "POINT")
    l.energy = 20
    l.color = (1, 0.83, 0.58)
    l.shadow_soft_size = 0.25
    ob = bpy.data.objects.new("Hall bulb", l)
    c.objects.link(ob)
    ob.location = (2.2, 18.6, 4.1)
    from terrain import n_world

    T_ = [("Sanctum lamp", (3.55, 7.6, 3.9), 9)] + [
        (f"Hall lights {i+1}", (x, y, 3.0), 14)
        for i, (x, y) in enumerate(((0.4, -7.2), (4.7, -7.2), (0.4, -3.1), (4.7, -3.1), (-2.6, 0.8)))
    ]
    for nm, (x, y, z), e_ in T_:
        l = bpy.data.lights.new(nm, "POINT")
        l.energy = e_
        l.color = (1, 0.80, 0.52)
        l.shadow_soft_size = 0.3
        ob = bpy.data.objects.new(nm, l)
        c.objects.link(ob)
        ob.location = (*n_world(np.array([[x, y]]))[0], z)
    p = cam("CAM 360 - where you stood", (0, 0, 1.45), None, pano=True)
    sc.camera = p
    cam("CAM Brick path", (0.6, -1.2, 1.5), (1.9, -10, 0.6), 24)
    cam("CAM Red temple", (1.2, -1.6, 1.55), (7.0, -9.6, 3.6), 22)
    cam("CAM West door", (-1.3, -13.6, 1.65), (7.2, -10.7, 3.0), 21)
    cam("CAM Open hall", (-2.6, 1.2, 1.65), (3.2, 12.5, 2.9), 19)
    cam("CAM Big temple", (-8.6, 8.6, 1.75), (1.6, 17.2, 5.2), 19)
    cam("CAM Inside the hall", (3.2, 8.6, 2.0), (2.3, 16.5, 2.7), 20)
    cam("CAM Banyan & bicycles", (1.2, -0.4, 1.65), (-8, 1.6, 2.0), 20)
    cam("CAM Gate", (1.0, 0.8, 1.6), (-9, -17, 1.6), 24)
    cam("CAM Overview", (15, -31, 35), (2.5, 1.5, 0), 30)
    cam("CAM Temple close", (2.4, -6.6, 1.75), (6.6, -10.4, 3.6), 20)
    sc.render.engine = "CYCLES"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception as ex:
        print(ex)
    sc.view_settings.exposure = 0.68
    y = sc.cycles
    y.samples = 128
    y.use_adaptive_sampling = True
    y.adaptive_threshold = 0.03
    y.device = "GPU"
    y.use_denoising = True
    y.max_bounces = 7
    y.diffuse_bounces = 3
    y.glossy_bounces = 2
    y.transmission_bounces = 4
    y.transparent_max_bounces = 6
    y.sample_clamp_indirect = 6
    y.caustics_reflective = False
    y.caustics_refractive = False
    sc.render.resolution_x = 2048
    sc.render.resolution_y = 1024
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
