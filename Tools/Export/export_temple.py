"""Exports one part of the temple scene as .jtm meshes and baked shade textures:
blender -b Art/Village_Temple.blend -P Tools/Export/export_temple.py -- <layout|ground|red|new|yard|hall|props|wood>
Use a new Blender for every part: baking hides the objects it works on."""

import bpy, json, os, sys, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths, jtm
from blender_export import *

part = parts[0]
P = json.load(open(paths.MATERIALS))


def group(name, objs, meshes, size, samples):
    c = combine([D[o] for o in objs])
    log(name, "tris", len(c["F"]), c["slots"])
    fn = geo(c)
    uv0 = boxuv(c["V"], c["F"], fn)
    uv1 = lightmap_uv(c)
    gpu()
    for o in objs:
        D[o].hide_render = True
    ao, sun = bake_obj(c, uv1, name, size, samples)
    png("T_Bake_" + name, np.dstack([ao, sun, np.zeros_like(ao)]))
    col = np.concatenate([np.repeat(c["rnd"][c["F"]][..., None], 3, -1), np.ones((*c["F"].shape, 1))], -1)
    for mn, members in meshes.items():
        m = np.isin(c["part"], [objs.index(x) for x in members])
        used = np.unique(c["M"][m])
        lut = np.full(len(c["slots"]), -1)
        lut[used] = np.arange(len(used))
        s = dict(V=c["V"], F=c["F"][m], M=lut[c["M"][m]], N=c["N"][m])
        org = s["V"][s["F"]].reshape(-1, 3)
        org = np.array([*((org.min(0) + org.max(0)) / 2)[:2], 0.0]).round(2)
        s["V"] = s["V"] - org
        v = weld(s, uv0[m], uv1[m], col[m])
        h = jtm.save(
            paths.TEMPLE + f"SM_{mn}.jtm",
            [c["slots"][i] for i in used],
            [jtm.mesh(*v)],
            origin=[float(org[0] * 100), float(-org[1] * 100), float(org[2] * 100)],
            bake=name,
            reduce=[0.5, 0.22],
            screens=[1, 0.35, 0.12],
            nanite=dict(on=True),
            collision="complex",
        )
        log(mn, h["lods"], len(h["slots"]), "slots")


if "Incense smoke" in D:
    D["Incense smoke"].hide_render = True
if part == "layout":
    L = dict(trees=[], objects=[], scatter={}, cams=[])
    for o in bpy.data.objects:
        if o.type == "CAMERA":
            L["cams"].append([o.name, matrix(o), o.data.lens])
        if o.type == "MESH" and o.data.name.split(".")[0].startswith("wood_"):
            L["trees"].append([o.name.replace(" trunk", ""), o.data.name[5:].split(".")[0], matrix(o)])
        if o.type == "MESH" and o.data.name.startswith("tmp"):
            L["objects"].append(
                [
                    o.name.replace(" trunk", ""),
                    {"tmp": "PalmA", "tmp.001": "PalmB", "tmp.002": "Areca"}[o.data.name],
                    matrix(o),
                ]
            )
    vm = {
        "Purple bicycle": "BikePurple",
        "Blue roadster 2": "BikeBlue2",
        "Blue roadster (nearest)": "BikeBlue1",
        "Red commuter motorbike": "MotoCommuter",
        "Motorbike by the planter": "MotoRed",
        "Red bicycle with basket": "BikeRedBasket",
        "Red bicycle": "BikeRed",
        "Black bicycle": "BikeBlack",
        "Red scooter": "Scooter",
    }
    for o in bpy.data.collections["05 Bicycles & motorbikes"].objects:
        L["objects"].append([o.name, vm[o.data.name], matrix(o)])
    json.dump(vm, open(paths.TEMPLE + "vehicles.json", "w"))
    for o in ("Dry leaf litter", "Pebbles", "Grass tufts", "Outer undergrowth"):
        co, rot, scl, idx = scatter_points(D[o])
        L["scatter"][o] = dict(
            co=co.round(4).tolist(), rot=rot.round(4).tolist(), scl=scl.round(4).tolist(), idx=idx.tolist()
        )
    json.dump(L, open(paths.TEMPLE + "layout.json", "w"))
    log("trees", len(L["trees"]), "objects", len(L["objects"]), "cams", len(L["cams"]))
    for cn in ("src_dry_leaves", "src_grass", "src_pebbles"):
        for k, o in enumerate(sorted(bpy.data.collections[cn].objects, key=lambda o: o.name)):
            me = o.data.copy()
            me.calc_loop_triangles()
            n = len(me.vertices)
            V = np.empty(n * 3, "f4")
            me.vertices.foreach_get("co", V)
            V = V.reshape(-1, 3)
            N = np.empty(n * 3, "f4")
            me.vertices.foreach_get("normal", N)
            N = N.reshape(-1, 3)
            t = np.empty(len(me.loop_triangles) * 3, "i4")
            me.loop_triangles.foreach_get("vertices", t)
            t = t.reshape(-1, 3)
            R = np.zeros(n)
            mat = o.material_slots[0].material.name
            if "rnd" in me.attributes:
                a = np.empty(n, "f4")
                me.attributes["rnd"].data.foreach_get("value", a)
                R = a
            zz = np.clip(V[:, 2] / max(V[:, 2].max(), 1e-6), 0, 1)
            lods = []

            def mk(V, N, R, zz, t):
                if cn == "src_grass":
                    N = nrm(N * 0.35 + [0, 0, 1.0])
                    C = np.c_[R, zz, zz**1.5 * 0.6, 0.45 + 0.55 * zz]
                else:
                    C = np.c_[R, np.zeros(len(V)), np.zeros(len(V)), np.ones(len(V))]
                return jtm.mesh(
                    V, N, V[:, :2] * 4 if cn != "src_grass" else np.c_[R, zz], np.tile([1.0, 0], (len(V), 1)), C, t, 0
                )

            lods.append(mk(V, N, R, zz, t))
            if cn == "src_grass":
                par = np.arange(n)

                def f(x):
                    while par[x] != x:
                        par[x] = par[par[x]]
                        x = par[x]
                    return x

                for a, b, c_ in t:
                    par[f(a)] = f(b)
                    par[f(b)] = f(c_)
                lab = np.array([f(x) for x in range(n)])
                ids = np.unique(lab)
                for st, wd in ((2, 1.7), (5, 3.0)):
                    kp = ids[::st]
                    m = np.isin(lab, kp)
                    V2 = V.copy()
                    for i in kp:
                        s = lab == i
                        for h in np.unique(V2[s, 2].round(5)):
                            ss_ = s & (np.abs(V[:, 2] - h) < 2e-5)
                            cc = V2[ss_].mean(0)
                            V2[ss_, :2] = cc[:2] + (V2[ss_, :2] - cc[:2]) * wd
                    mp = np.cumsum(m) - 1
                    lods.append(mk(V2[m], N[m], R[m], zz[m], mp[t[m[t].all(1)]]))
            nm = {"src_dry_leaves": "DryLeaf", "src_grass": "Grass", "src_pebbles": "Pebble"}[cn]
            h = jtm.save(
                paths.TEMPLE + f"SM_{nm}{k}.jtm",
                [mat],
                lods,
                screens=[1, 0.12, 0.05][: len(lods)] if len(lods) > 1 else [1],
                reduce=[] if len(lods) > 1 else [0.4],
                nanite=dict(on=False),
                collision="none",
            )
            log(nm, k, o.name, [round(v, 3) for v in o.scale], h["lods"], mat)
if part == "ground":
    import terrain as T

    def grid(core, step, g, mx):
        a = np.arange(-core, core + 1e-6, step)
        o = [core]
        st = step * 1.2
        while o[-1] < 130:
            o.append(o[-1] + st)
            st = min(st * g, mx)
        o = np.array(o[1:])
        ax = np.r_[-o[::-1], a, o]
        X, Y = np.meshgrid(ax, ax, indexing="ij")
        Z = T.zg(X, Y)
        n = len(ax)
        e = 0.04
        N = nrm(
            np.stack(
                [
                    -(T.zg(X + e, Y) - T.zg(X - e, Y)) / (2 * e),
                    -(T.zg(X, Y + e) - T.zg(X, Y - e)) / (2 * e),
                    np.ones_like(X),
                ],
                -1,
            )
        )
        i = np.arange(n * n).reshape(n, n)
        a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        F = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
        V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
        return V, N.reshape(-1, 3), F

    ms = []
    for a in ((12, 0.10, 1.07, 6), (16, 0.30, 1.12, 8), (18, 0.6, 1.2, 12)):
        V, N, F = grid(*a)
        ms.append(jtm.mesh(V, N, V[:, :2], (V[:, :2] + 32) / 64, np.array([1.0, 1, 1, 1]), F, 0))
        log("grid", len(F))
    jtm.save(
        paths.TEMPLE + "SM_Ground.jtm",
        ["ground"],
        ms[1:],
        ms[0],
        screens=[1, 0.6],
        nanite=dict(on=True),
        collision="complex",
        bake="Ground",
        origin=[0, 0, 0],
    )
    S = 1024
    ax = (np.arange(S) + 0.5) / S * 64 - 32
    X, Y = np.meshgrid(ax, ax)
    at = T.attrs(X, Y)
    png("T_GroundMask", np.stack([at[k].reshape(S, S) for k in ("grass", "tone", "cement", "redsoil")], -1)[::-1])
    gpu()
    a = np.linspace(-32, 32, 321)
    X, Y = np.meshgrid(a, a, indexing="ij")
    V = np.c_[X.ravel(), Y.ravel(), (T.zg(X, Y) + 0.012).ravel()]
    n = len(a)
    i = np.arange(n * n).reshape(n, n)
    a0, b, c_, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    F = np.r_[np.c_[a0, b, c_], np.c_[a0, c_, d]]
    N = np.tile([0, 0, 1.0], (len(F), 3, 1))
    [
        setattr(D[k], "hide_render", True)
        for k in ("Ground", "Brick path to temple", "Brick path to gate", "Concrete road")
    ]
    c = dict(V=V, F=F, N=N)
    uv = ((V[:, :2] + 32) / 64)[F]
    ao, sun = bake_obj(c, uv, "Ground", 2048, 48)
    png("T_Bake_Ground", np.dstack([ao, sun, np.zeros_like(ao)]))
if part == "red":
    o = [x.name for x in bpy.data.collections["02 Red terracotta temple"].objects]
    pl = ["Octagonal platform", "Front stairs", "Side stairs", "Incense tray", "Red bucket"]
    group("RedTemple", o, {"RedTemple": [x for x in o if x not in pl], "RedTemple_Platform": pl}, 2048, 64)
if part == "new":
    o = [x.name for x in bpy.data.collections["03 New temple (peach)"].objects]
    gt = ["Wrought grilles", "Dhak drum", "Hall interior"]
    group("NewTemple", o, {"NewTemple": [x for x in o if x not in gt], "NewTemple_Interior": gt}, 2048, 64)
if part == "yard":
    pv = []
    yd = ["Clay oven", "Low brick wall", "Pump house & tank"]
    kb = ["Kerbs & terrace edge", "Tree planter ring", "Stone posts", "Sand heaps & rubble"]
    o = (
        pv
        + yd
        + kb
        + [
            "Brick path to temple",
            "Brick path to gate",
            "Concrete road",
            "Boundary walls & gate",
            "Village houses beyond gate",
        ]
    )
    group(
        "Yard",
        o,
        {
            "Yard_Props": yd,
            "Kerbs_Posts": kb,
            "Brick_Paths": ["Brick path to temple", "Brick path to gate"],
            "Road": ["Concrete road"],
            "Boundary_Walls": ["Boundary walls & gate"],
            "Village_Houses": ["Village houses beyond gate"],
        },
        2048,
        64,
    )
if part == "hall":
    o = [x.name for x in bpy.data.collections["04 Open hall"].objects]
    group(
        "Hall",
        o,
        {
            "Hall": ["Hall floor & steps", "Hall posts", "Hall roof timbers"],
            "Hall_Roof": ["Hall tin roof"],
            "Hall_Bulbs": ["Hall bulbs & notice board"],
        },
        2048,
        64,
    )


def propmesh(name, objs, local=True, reduce=(0.5, 0.2, 0.07), screens=(1, 0.35, 0.16, 0.06)):
    """vertex coloured mesh: RGB base colour (sRGB), A occlusion, UV0 = roughness, metal"""
    o0 = D[objs[0]]
    c = combine([D[o] for o in objs])
    log(name, len(c["F"]))
    col = np.zeros((*c["F"].shape, 4))
    uv0 = np.zeros((*c["F"].shape, 2))
    gpu()
    [setattr(D[o], "hide_render", True) for o in objs]
    ao, _ = bake_obj(c, None, name, 0, 96, vert=True)
    [setattr(D[o], "hide_render", False) for o in objs]
    for k, mn in enumerate(c["slots"]):
        m = c["M"] == k
        p = P[mn]
        col[m, :, :3] = to_srgb(np.array(p["a"]))
        uv0[m] = [p["rough"], p.get("metal", 0.0)]
    col[..., 3] = np.clip(0.12 + 0.95 * ao[c["F"]], 0, 1)
    c["M"] = np.zeros(len(c["F"]), int)
    if local:
        M = np.linalg.inv(np.array(o0.matrix_world))
        c["V"] = c["V"] @ M[:3, :3].T + M[:3, 3]
        c["N"] = nrm(c["N"] @ np.array(o0.matrix_world)[:3, :3])
        org = None
    else:
        q = c["V"]
        org = np.array([*((q.min(0) + q.max(0)) / 2)[:2], q[:, 2].min()]).round(2)
        c["V"] = q - org
    uv0[..., 1] = 1 - uv0[..., 1]  # jtm flips V
    v = weld(c, uv0, np.tile([1.0, 1.0], (*c["F"].shape[:2], 1)), col)
    h = jtm.save(
        paths.TEMPLE + f"SM_{name}.jtm",
        ["props"],
        [jtm.mesh(*v)],
        reduce=list(reduce),
        screens=list(screens),
        nanite=dict(on=True),
        collision="box" if local else "none",
        **({} if local else dict(origin=[float(org[0] * 100), float(-org[1] * 100), float(org[2] * 100)])),
    )
    log(name, h["lods"])


if part == "props":
    vm = json.load(open(paths.TEMPLE + "vehicles.json"))
    done = set()
    for o in bpy.data.collections["05 Bicycles & motorbikes"].objects:
        if o.data.name in done:
            continue
        done.add(o.data.name)
        propmesh(vm[o.data.name], [o.name])
    propmesh("Sandals", ["Sandals at the hall steps"], False)
    propmesh("Lamp_Post", ["Lamp post & wire"], False, reduce=(0.6,))
if part == "wood":

    def bk(name, objs, mapping, origin, reduce, screens, collision="none", caps=[], bake=True, flex=True):
        c = combine([D[o] for o in objs])
        fn = geo(c)
        V = c["V"]
        ao = np.ones(len(V))
        if bake:
            gpu()
            [setattr(D[o], "hide_render", True) for o in objs]
            ao, _ = bake_obj(c, None, name, 0, 64, vert=True)
            [setattr(D[o], "hide_render", False) for o in objs]
        c["V"] = V - origin
        uv0 = boxuv(c["V"], c["F"], fn) * [1.0, 0.5]
        if mapping == "cyl":
            p = c["V"][c["F"]]
            th = np.arctan2(p[..., 1], p[..., 0])
            d = th - th[:, :1]
            th = th[:, :1] + (d + np.pi) % (2 * np.pi) - np.pi
            uv0 = np.stack([th / (2 * np.pi) * 8, p[..., 2] * 0.5], -1)
        z = np.clip(c["V"][:, 2], 0, None)
        fl = np.clip((z / max(z.max(), 1)) ** 1.6 * 0.5, 0, 1) * (1 if flex else 0)
        col = np.stack(
            [c["rnd"][c["F"]], np.zeros(c["F"].shape), fl[c["F"]], np.clip(0.1 + 0.95 * ao[c["F"]], 0, 1)], -1
        )
        v = weld(c, uv0, np.tile([1.0, 1.0], (*c["F"].shape[:2], 1)), col)
        h = jtm.save(
            paths.TEMPLE + f"SM_{name}.jtm",
            c["slots"],
            [jtm.mesh(*v)],
            reduce=list(reduce),
            screens=list(screens),
            nanite=dict(on=True),
            collision=collision,
            capsules=caps,
            origin=[float(origin[0] * 100), float(-origin[1] * 100), float(origin[2] * 100)],
        )
        log(name, h["lods"], h["slots"])

    o = D["Banyan fluted trunk"]
    bk(
        "Banyan_Trunk",
        [o.name],
        "cyl",
        np.array(o.location),
        (0.45, 0.15, 0.05),
        (1, 0.6, 0.3, 0.12),
        caps=[[0, 0, 300, 150, 600]],
        flex=False,
    )
    o = D["Surface roots"]
    bk("Surface_Roots", [o.name], "box", np.array(o.location), (0.4, 0.15), (1, 0.3, 0.12), flex=False)
    o = D["Bent tree"]
    bk("Bent_Tree", [o.name], "box", np.array(o.location), (0.5,), (1, 0.3), caps=[[0, 0, 150, 22, 300]])
    L = json.load(open(paths.TEMPLE + "layout.json"))
    for a, o in (("PalmA", "Palm 1"), ("PalmB", "Palm 2"), ("Areca", "Areca palm")):
        t = D[o + " trunk"]
        l = D[o + " leaves"]
        Mi = np.linalg.inv(np.array(t.matrix_world))
        c = combine([t, l])
        c["V"] = c["V"] @ Mi[:3, :3].T + Mi[:3, 3]
        c["N"] = nrm(c["N"] @ np.array(t.matrix_world)[:3, :3])
        fn = geo(c)
        uv0 = boxuv(c["V"], c["F"], fn) * [1.0, 0.5]
        z = c["V"][:, 2]
        H = np.percentile(z, 60)
        r = np.linalg.norm(c["V"][:, :2] - np.median(c["V"][z > H][:, :2], 0), axis=1)
        fl = np.clip((np.maximum(z, 0) / z.max()) ** 1.6 * 0.45 + 0.35 * np.clip(r / 3.0, 0, 1) * (z > H * 0.7), 0, 1)
        ao = np.clip(0.45 + 0.55 * np.clip((r - 0.2) / 1.6, 0, 1), 0, 1)
        ao = np.where(z < H * 0.8, 0.9, ao)
        fr = c["slots"].index("leaf_palm")
        lf = c["M"] == fr
        N = c["N"].copy()
        N[lf] = nrm(N[lf] * 0.6 + [0, 0, 0.55])
        c["N"] = N
        col = np.stack([c["rnd"][c["F"]], np.zeros(c["F"].shape), fl[c["F"]], ao[c["F"]]], -1)
        v = weld(c, uv0, np.tile([1.0, 1.0], (*c["F"].shape[:2], 1)), col)
        h = jtm.save(
            paths.TEMPLE + f"SM_{a}.jtm",
            c["slots"],
            [jtm.mesh(*v)],
            reduce=[0.55, 0.25],
            screens=[1, 0.35, 0.14],
            nanite=dict(on=True, foliage=True),
            collision="none",
            capsules=[[0, 0, 150, 18, 300]],
        )
        log(a, h["lods"], h["slots"])
log("ALL DONE", part)
