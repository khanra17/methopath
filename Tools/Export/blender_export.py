"""What the temple and the home export share: joining objects, baking shade and writing textures. Runs inside Blender."""

import bpy, math, sys, time, numpy as np
import paths

START = time.time()
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
D = bpy.data.objects
parts = sys.argv[sys.argv.index("--") + 1 :]


def log(*a):
    print(f"[{parts[0]} {time.time()-START:5.1f}s]", *a, flush=True)


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def to_srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def matrix(o):
    return [list(r) for r in o.matrix_world]


def scatter_points(o):
    """positions, turns, sizes and shape numbers of the grass, leaves or pebbles in one scatter object"""
    me = o.data
    n = len(me.vertices)
    c = np.empty(n * 3, "f4")
    r = np.empty(n * 3, "f4")
    s = np.empty(n, "f4")
    i = np.empty(n, "i4")
    me.vertices.foreach_get("co", c)
    me.attributes["rot"].data.foreach_get("vector", r)
    me.attributes["scl"].data.foreach_get("value", s)
    me.attributes["idx"].data.foreach_get("value", i)
    return c.reshape(-1, 3), r.reshape(-1, 3), s, i


def combine(objs, mods=True):
    """join evaluated objects -> new object with face attribute 'part' and a shared material list"""
    vs = []
    fs = []
    mi = []
    pt = []
    nr = []
    slots = []
    n = 0
    at = {}
    for k, o in enumerate(objs):
        e = o.evaluated_get(dg) if mods else o
        me = e.to_mesh()
        me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        v = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, "i4")
        me.loop_triangles.foreach_get("loops", t)
        lv = np.empty(len(me.loops), "i4")
        me.loops.foreach_get("vertex_index", lv)
        m = np.empty(len(me.loop_triangles), "i4")
        me.loop_triangles.foreach_get("material_index", m)
        cn = np.empty(len(me.loops) * 3, "f4")
        me.corner_normals.foreach_get("vector", cn)
        cn = nrm(cn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]))
        names = [s.material.name for s in o.material_slots]
        for q in names:
            if q not in slots:
                slots.append(q)
        lut = np.array([slots.index(q) for q in names])
        vs.append(v)
        fs.append(lv[t].reshape(-1, 3) + n)
        mi.append(lut[np.clip(m, 0, len(lut) - 1)])
        pt.append(np.full(len(m), k))
        nr.append(cn[t].reshape(-1, 3, 3))
        rn = np.zeros(len(v))
        if "rnd" in me.attributes:
            me.attributes["rnd"].data.foreach_get("value", (b := np.empty(len(v), "f4")))
            rn = b
        at.setdefault("rnd", []).append(rn)
        n += len(v)
        e.to_mesh_clear()
    V = np.concatenate(vs)
    F = np.concatenate(fs)
    return dict(
        V=V,
        F=F,
        M=np.concatenate(mi),
        part=np.concatenate(pt),
        N=np.concatenate(nr),
        slots=slots,
        rnd=np.concatenate(at["rnd"]),
    )


def boxuv(V, F, FN, s=1.0):
    """per corner box projection in metres"""
    p = V[F]
    a = np.abs(FN)
    ax = np.argmax(a * [1, 1, 1.05], 1)[:, None]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    u = np.where(ax == 0, y * np.sign(FN[:, :1]), np.where(ax == 1, -x * np.sign(FN[:, 1:2]), x))
    v = np.where(ax == 2, y, z)
    return np.stack([u, v], -1) * s


def weld(c, uv0, uv1, col):
    """corner data -> unique vertices"""
    F = c["F"].reshape(-1)
    key = np.c_[
        F,
        c["M"].repeat(3),
        np.round(c["N"].reshape(-1, 3) * 300),
        np.round(uv0.reshape(-1, 2) * 2000),
        np.round(uv1.reshape(-1, 2) * 8192),
    ].astype("i8")
    _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    C = col.reshape(-1, 4)[i]
    return (
        c["V"][F[i]],
        c["N"].reshape(-1, 3)[i],
        uv0.reshape(-1, 2)[i],
        uv1.reshape(-1, 2)[i],
        C,
        inv.reshape(-1, 3),
        c["M"],
    )


def geo(c):
    t = c["V"][c["F"]]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return nrm(n)


def gpu():
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.use_denoising = False


def bake_obj(c, uv1, name, size, samples, vert=False):
    """AO + sun visibility of merged geometry; returns image arrays (or per vertex)"""
    me = bpy.data.meshes.new(name)
    nf = len(c["F"])
    me.vertices.add(len(c["V"]))
    me.vertices.foreach_set("co", c["V"].astype("f4").ravel())
    me.loops.add(nf * 3)
    me.loops.foreach_set("vertex_index", c["F"].astype("i4").ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(nf, dtype="i4") * 3)
    me.update(calc_edges=True)
    me.normals_split_custom_set(c["N"].reshape(-1, 3).tolist()) if nf < 300000 else None
    m = bpy.data.materials.new("bake")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    d = t.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value = (1, 1, 1, 1)
    o = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(d.outputs[0], o.inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    sc.world.light_settings.distance = 5.0
    sc.cycles.samples = samples
    b = sc.render.bake
    b.margin = 6
    b.use_clear = True
    b.use_pass_direct = True
    b.use_pass_indirect = False
    b.use_pass_color = False
    res = {}
    if not vert:
        l = me.uv_layers.new(name="lm")
        l.data.foreach_set("uv", uv1.astype("f4").ravel())
        im = bpy.data.images.new(name, size, size, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        tx = t.nodes.new("ShaderNodeTexImage")
        tx.image = im
        t.nodes.active = tx

        def grab():
            a = np.empty(size * size * 4, "f4")
            im.pixels.foreach_get(a)
            return a.reshape(size, size, 4)[::-1].copy()

        tgt = {}
    else:
        ca = me.color_attributes.new("bk", "FLOAT_COLOR", "POINT")
        me.color_attributes.active_color = ca

        def grab():
            a = np.empty(len(me.vertices) * 4, "f4")
            ca.data.foreach_get("color", a)
            return a.reshape(-1, 4).copy()

        tgt = dict(target="VERTEX_COLORS")
    bpy.ops.object.bake(type="AO", **tgt)
    res["ao"] = grab()
    log("ao", name)
    wb = [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"][0].inputs[1]
    ws = wb.default_value
    wb.default_value = 0
    pl_ = [(o.data, o.data.energy) for o in D if o.type == "LIGHT" and o.data.type == "POINT"]
    [setattr(l_, "energy", 0) for l_, _ in pl_]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT"}, **tgt)
    res["sun"] = grab()
    wb.default_value = ws
    [setattr(l_, "energy", e_) for l_, e_ in pl_]
    log("sun", name)
    bpy.ops.object.bake(type="NORMAL", normal_space="OBJECT", **tgt)
    res["nor"] = grab()
    bpy.data.objects.remove(ob)
    s = D["Sun"].matrix_world.to_3x3().col[2]
    S = np.array(s.normalized())
    nl = np.clip((res["nor"][..., :3] * 2 - 1) @ S, 0, 1)
    peak = np.percentile(res["sun"][..., 0][nl > 0.3] / nl[nl > 0.3], 98) if (nl > 0.3).any() else 1.0
    vis = np.clip(res["sun"][..., 0] / np.maximum(nl * peak, 0.06 * peak), 0, 1)
    vis = np.where(nl < 0.08, np.maximum(vis, 0.6), vis)
    log("sun peak", float(peak))
    return np.clip(res["ao"][..., 0], 0, 1), vis


def png(name, a):
    a = np.clip(a, 0, 1)
    a = a[::-1] if name.startswith(("T_Bake", "T_GroundMask")) else a
    h, w = a.shape[:2]
    # these use uv channel 1, whose v runs downwards in Unreal
    im = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4)
    im.colorspace_settings.name = "Non-Color"
    q = np.ones((h, w, 4), "f4")
    q[..., : a.shape[2]] = a
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(q[::-1].ravel())
    im.filepath_raw = paths.TEXTURES + name + ".png"
    im.file_format = "PNG"
    im.save()
    log("saved", name, a.shape, a.reshape(-1, a.shape[2]).mean(0).round(3).tolist())


def lightmap_uv(c, margin=0.0015):
    me = bpy.data.meshes.new("u")
    me.from_pydata(c["V"].tolist(), [], c["F"].tolist())
    ob = bpy.data.objects.new("u", me)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for x in bpy.context.view_layer.objects:
        x.select_set(x is ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    u = np.empty(len(me.loops) * 2, "f4")
    me.uv_layers.active.data.foreach_get("uv", u)
    bpy.data.objects.remove(ob)
    log("uv islands packed")
    return u.reshape(-1, 3, 2)
