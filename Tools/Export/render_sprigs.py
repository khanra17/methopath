"""Render leaf sprig atlases (2x2 variants) with an orthographic camera: R per-leaf random, G shading/veins, B inner occlusion, A alpha + normal map."""

import bpy, math, os, sys, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

nrm = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def leafgrid(kind, ns=9, nw=4):
    u = np.linspace(0, 1, ns)
    v = np.linspace(-1, 1, 2 * nw + 1)
    p = {
        "obovate": lambda t: 0.265 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.45) ** 0.8,
        "lance": lambda t: 0.155 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.92) ** 0.85,
        "broad": lambda t: 0.29 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.85) ** 0.72,
    }[kind]
    V = []
    U = []
    for a in u:
        w = max(p(a), 0.004)
        for b in v:
            V.append(
                (a, b * w, -0.16 * a**2.2 + 0.10 * w / 0.25 * abs(b) ** 1.6 * 0.6 + 0.012 * math.sin(a * 34) * abs(b))
            )
            U.append((a, b * w))
    k = 2 * nw + 1
    F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(ns - 1) for j in range(k - 1)]
    return np.array(V), np.array(U), np.array(F)


def sprig(kind, seed):
    r = np.random.default_rng(seed)
    v0, u0, f0 = leafgrid(kind)
    V = []
    F = []
    Rn = []
    U = []
    Dp = []
    n = 0
    size = {"obovate": 0.34, "lance": 0.30, "broad": 0.30}[kind]
    stems = []
    main = [(0, -0.50), (r.normal() * 0.05, -0.15), (r.normal() * 0.08, 0.2), (r.normal() * 0.1, 0.38)]
    st = [np.array(main)]
    [
        st.append(
            np.array(
                [
                    p,
                    p + np.array([s * 0.16, 0.12]) + r.normal(size=2) * 0.03,
                    p + np.array([s * 0.27, 0.23]) + r.normal(size=2) * 0.04,
                ]
            )
        )
        for p, s in (
            (np.array([0, -0.30]), 1),
            (np.array([0, -0.24]), -1),
            (np.array([main[1][0], -0.05]), 1),
            (np.array([main[1][0], 0.02]), -1),
        )
    ]
    for q, P in enumerate(st):
        t = np.linspace(0, 1, 12)
        s = np.linspace(0, 1, len(P))
        X = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
        stems.append(X)
        k = {"obovate": (9, 6), "lance": (15, 9), "broad": (10, 6)}[kind][0 if q == 0 else 1]
        for i in range(k):
            a = 0.16 + 0.84 * (i + 0.6 * r.random()) / k
            o = np.array([np.interp(a, t, X[:, 0]), np.interp(a, t, X[:, 1])])
            T = nrm(P[-1] - P[0])
            sd = 1 if i % 2 else -1
            ang = (
                math.atan2(T[1], T[0]) + sd * r.uniform(0.45, 1.25) * (1 - 0.55 * a)
                if i < k - 1
                else math.atan2(T[1], T[0])
            )
            tl = r.normal() * 0.55
            pt = r.normal() * 0.42 - 0.12
            z = r.uniform(-0.10, 0.10)
            D = np.array([math.cos(ang) * math.cos(pt), math.sin(ang) * math.cos(pt), math.sin(pt)])
            S = nrm(np.cross([0, 0, 1.0], D))
            N = np.cross(D, S)
            S2 = S * math.cos(tl) + N * math.sin(tl)
            N2 = np.cross(D, S2)
            sz = size * r.uniform(0.72, 1.1)
            lim = 0.485
            w = np.array([*o, z]) + (v0[:, 0:1] * D + v0[:, 1:2] * S2 + v0[:, 2:] * N2) * sz
            m = np.abs(w[:, :2]).max()
            if m > lim:
                w[:, :2] *= lim / m
            V.append(w)
            F.append(f0 + n)
            Rn += [r.random()] * len(v0)
            U.append(u0)
            Dp += [z] * len(v0)
            n += len(v0)
    return np.concatenate(V), np.concatenate(F), np.array(Rn), np.concatenate(U), np.array(Dp), stems


def make(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    m = bpy.data.materials.new("x")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission")
    o = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])
    a = t.nodes.new("ShaderNodeAttribute")
    g = t.nodes.new("ShaderNodeNewGeometry")
    mp = t.nodes.new("ShaderNodeVectorMath")
    mp.operation = "MULTIPLY_ADD"
    mp.inputs[1].default_value = (0.5, 0.5, 0.5)
    mp.inputs[2].default_value = (0.5, 0.5, 0.5)
    t.links.new(g.outputs["Normal"], mp.inputs[0])
    for c in range(4):
        V, F, Rn, U, Dp, st = sprig(kind, c * 7 + 3)
        off = np.array([(c % 2) - 0.5, 0.5 - (c // 2), 0])
        me = bpy.data.meshes.new("l")
        me.from_pydata((V + off).tolist(), [], F.tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        x, y = U[:, 0], U[:, 1]
        mid = np.exp(-((y / 0.012) ** 2))
        vein = 0.5 + 0.5 * np.sin((x - np.abs(y) * 1.1) * 58)
        sh = np.clip(0.62 + 0.30 * mid + 0.10 * vein - 0.12 * x + Dp * 1.0, 0, 1)
        oc = np.clip(0.72 + Dp * 2.6 - 0.25 * (1 - x) * 0.8, 0, 1)
        q = me.attributes.new("pack", "FLOAT_VECTOR", "POINT")
        q.data.foreach_set("vector", np.c_[Rn, sh, oc].ravel())
        me.materials.append(m)
        ob = bpy.data.objects.new("l", me)
        sc.collection.objects.link(ob)
        for X in st:
            cu = bpy.data.curves.new("s", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = 0.006
            sp = cu.splines.new("POLY")
            sp.points.add(len(X) - 1)
            [setattr(sp.points[i], "co", (X[i][0] + off[0], X[i][1] + off[1], -0.02, 1)) for i in range(len(X))]
            oc_ = bpy.data.objects.new("s", cu)
            sc.collection.objects.link(oc_)
            cu.materials.append(m)
    cd = bpy.data.cameras.new("c")
    cd.type = "ORTHO"
    cd.ortho_scale = 2
    co = bpy.data.objects.new("c", cd)
    co.location = (0, 0, 5)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Raw"
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 3
    for nm in ("pack", "nor"):
        a.attribute_name = "pack"
        t.links.new((a.outputs["Vector"] if nm == "pack" else mp.outputs[0]), e.inputs[0])
        sc.render.filepath = paths.TEXTURES + f"raw_{kind}_{nm}.png"
        bpy.ops.render.render(write_still=True)


for kind in sys.argv[sys.argv.index("--") + 1 :]:
    make(kind)
