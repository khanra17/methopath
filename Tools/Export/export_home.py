"""Exports the home lanes. Every house is its own mesh with its own detail levels; each neighbourhood shares one baked shade texture:
blender -b Art/Home_Locality.blend -P Tools/Export/export_home.py -- <parts: layout ground lanes plants poles L01 ... L10>
"""

import bpy, json, os, subprocess, sys, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths, jtm
from blender_export import *

P = json.load(open(paths.MATERIALS))
HM = json.load(open(paths.HOME_MATERIALS))
PYTHON = os.environ["PYTHON"]  # set by Tools/env.sh


def info(m):
    if m in HM:
        return HM[m]
    p = P[m]
    return dict(
        c=p["a"],
        slot="metal" if p.get("metal", 0) > 0.4 else "gloss" if p["rough"] < 0.6 else "paint",
        stain=p.get("stain", 0.1),
        streak=p.get("streak", 0.0),
    )


def gather(objs):
    c = combine(objs)
    uv = []
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, "i4")
        me.loop_triangles.foreach_get("loops", t)
        u = np.empty(len(me.loops) * 2, "f4")
        me.uv_layers["UVMap"].data.foreach_get("uv", u)
        uv.append(u.reshape(-1, 2)[t].reshape(-1, 3, 2))
        e.to_mesh_clear()
    c["uv0"] = np.concatenate(uv)
    return c


def pack_colour(c):
    """slot index, vertex colour (base colour + weathering) and slot names for the Unreal materials"""
    slots = []
    ms = np.zeros(len(c["F"]), int)
    col = np.ones((*c["F"].shape, 4))
    rn = c["rnd"][c["F"]]
    for k, mn in enumerate(c["slots"]):
        m = c["M"] == k
        if not m.any():
            continue
        i = info(mn)
        sl = mn if i["slot"].startswith("pat_") or i["slot"] == "water" else "h_" + i["slot"]
        if sl not in slots:
            slots.append(sl)
        a = np.array(i["c"])[None, None]
        v = i.get("var")
        r = rn[m][..., None]
        a = np.broadcast_to(a if v is None else a * np.clip(1 - v * 1.5 + r * v * 2.1, 0.05, 2), (m.sum(), 3, 3))
        ms[m] = slots.index(sl)
        col[m, :, :3] = np.clip(to_srgb(a), 0, 1)
        col[m, :, 3] = (round(min(1, i["stain"]) * 15) * 16 + round(min(1, i["streak"] * 1.7) * 15)) / 255.0
    return slots, ms, col


def geo_area(c):
    t = c["V"][c["F"]]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    l = np.linalg.norm(n, axis=1)
    return n / np.maximum(l, 1e-12)[:, None], l / 2


def emit(name, c, m, slots, ms, col, uv1, bake, reduce, screens, collision="complex", extra={}):
    used = np.unique(ms[m])
    lut = np.full(len(slots), -1)
    lut[used] = np.arange(len(used))
    q = c["V"][c["F"][m]].reshape(-1, 3)
    org = np.array([*((q.min(0) + q.max(0)) / 2)[:2], q[:, 2].min()]).round(2)
    s = dict(V=c["V"] - org, F=c["F"][m], M=lut[ms[m]], N=c["N"][m])
    v = weld(s, c["uv0"][m], uv1[m], col[m])
    h = jtm.save(
        paths.HOME + f"SM_{name}.jtm",
        [slots[i] for i in used],
        [jtm.mesh(*v)],
        origin=[float(org[0] * 100), float(-org[1] * 100), float(org[2] * 100)],
        bake=bake,
        reduce=reduce,
        screens=screens,
        nanite=dict(on=True),
        collision=collision,
        **extra,
    )
    return h


def clean(n):
    return "".join(ch if ch.isalnum() else "_" for ch in n)


def neighbourhood(cn, size=2048, samples=40):
    co = bpy.data.collections[cn]
    objs = [o for o in co.objects if o.type == "MESH"]
    key = "H_" + cn[:3]
    c = gather(objs)
    FN, AR = geo_area(c)
    ok = AR > 1e-9
    for k in ("F", "M", "part", "N", "uv0"):
        c[k] = c[k][ok]
    FN, AR = FN[ok], AR[ok]
    tmp = paths.HOME + f"_{cn[:3]}"
    np.savez(tmp + "_in.npz", V=c["V"], F=c["F"], part=c["part"], FN=FN, AR=AR)
    # packing needs scipy, which Blender's own Python does not have
    subprocess.run(
        [PYTHON, paths.TOOLS + "/Export/chart_uv.py", tmp + "_in.npz", tmp + "_uv.npz", str(size)], check=True
    )
    uv1 = np.load(tmp + "_uv.npz")["uv1"]
    log(cn, "tris", len(c["F"]), "objects", len(objs))
    gpu()
    [setattr(o, "hide_render", True) for o in objs]
    ao, sun = bake_obj(c, uv1, key, size, samples)
    [setattr(o, "hide_render", False) for o in objs]
    png("T_Bake_" + key, np.dstack([ao, sun, np.zeros_like(ao)]))
    slots, ms, col = pack_colour(c)
    tot = []
    for i, o in enumerate(objs):
        m = c["part"] == i
        big = m.sum() > 6000
        h = emit(
            "H_" + clean(o.name),
            c,
            m,
            slots,
            ms,
            col,
            uv1,
            key,
            [0.45, 0.18, 0.06] if big else [0.5, 0.2],
            [1, 0.55, 0.28, 0.12] if big else [1, 0.4, 0.15],
        )
        tot.append(h["lods"][0][1])
    [os.remove(tmp + x) for x in ("_in.npz", "_uv.npz")]
    log(cn, "meshes", len(objs), "tris", sum(tot), "slots", slots)


def palms():
    q = sorted(
        {o.data.name for o in D if o.type == "MESH" and o.name.startswith("Coconut palm") and o.name.endswith(" trunk")}
    )
    a = D["Areca palm 1 trunk"].data.name
    assert len(q) == 2, q
    return dict(PalmC=q[0], PalmD=q[1], Areca=a)


def palm(a, data):
    t = next(o for o in D if o.type == "MESH" and o.data.name == data and o.name.endswith(" trunk"))
    l = t.children[0]
    T = np.array(t.matrix_world)
    Mi = np.linalg.inv(T)
    c = combine([t, l])
    c["V"] = c["V"] @ Mi[:3, :3].T + Mi[:3, 3]
    c["N"] = nrm(c["N"] @ T[:3, :3])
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
        paths.HOME + f"SM_{a}.jtm",
        c["slots"],
        [jtm.mesh(*v)],
        reduce=[0.45, 0.18, 0.07],
        screens=[1, 0.4, 0.18, 0.08],
        nanite=dict(on=True, foliage=True),
        collision="none",
        capsules=[[0, 0, 150, 18, 300]],
    )
    log(a, h["lods"], h["slots"])


for part in parts:
    if part == "layout":
        L = dict(trees=[], objects=[], plants=[], scatter={}, cams=[])
        PN = {k: v for v, k in palms().items()}
        log("palms", PN)
        for o in D:
            if o.type == "CAMERA":
                L["cams"].append([o.name, matrix(o), o.data.lens])
            if o.type != "MESH":
                continue
            n = o.data.name.split(".")[0]
            if n.startswith("wood_"):
                L["trees"].append([o.name.replace(" trunk", ""), n[5:], matrix(o)])
            elif n == "tmp" and "palm" in o.name:
                L["objects"].append([o.name.replace(" trunk", ""), PN[o.data.name], matrix(o)])
            elif o.name == "Square banyan trunk":
                L["objects"].append([o.name, "Banyan_Trunk", matrix(o)])
            elif o.name.split(" ")[0][:-1] in ("Banana", "Papaya", "Taro", "Bamboo", "Weed") and " plant " in o.name:
                L["plants"].append([o.name.split(" ")[0], matrix(o)])
        for o in ("Dry leaf litter", "Pebbles", "Grass tufts"):
            co, rot, scl, idx = scatter_points(D[o])
            L["scatter"][o] = dict(
                co=co.round(3).tolist(), rot=rot.round(3).tolist(), scl=scl.round(3).tolist(), idx=idx.tolist()
            )
        json.dump(L, open(paths.HOME + "layout.json", "w"))
        log({k: len(v) for k, v in L.items()})
    elif part == "ground":
        import locality as T

        X0, X1, Y0, Y1 = -84.0, 100.0, -66.0, 118.0

        def ax(a, b, st, lo, hi, mx):
            x = list(np.arange(a, b + 1e-6, st))
            s = st * 1.3
            while x[-1] < hi:
                x.append(x[-1] + s)
                s = min(s * 1.3, mx)
            s = st * 1.3
            while x[0] > lo:
                x.insert(0, x[0] - s)
                s = min(s * 1.3, mx)
            return np.array(x)

        def grid(st, mx):
            x, y = ax(-76, 92, st, -240, 230, mx), ax(-58, 116, st, -200, 250, mx)
            X, Y = np.meshgrid(x, y, indexing="ij")
            Z = T.zh(X, Y)
            e = 0.15
            N = nrm(
                np.stack(
                    [
                        -(T.zh(X + e, Y) - T.zh(X - e, Y)) / (2 * e),
                        -(T.zh(X, Y + e) - T.zh(X, Y - e)) / (2 * e),
                        np.ones_like(X),
                    ],
                    -1,
                )
            )
            i = np.arange(X.size).reshape(X.shape)
            a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
            return np.c_[X.ravel(), Y.ravel(), Z.ravel()], N.reshape(-1, 3), np.r_[np.c_[a, b, c], np.c_[a, c, d]]

        ms = []
        for a in ((0.45, 10), (0.9, 14), (1.8, 20)):
            V, N, F = grid(*a)
            ms.append(
                jtm.mesh(
                    V,
                    N,
                    V[:, :2],
                    np.c_[(V[:, 0] - X0) / (X1 - X0), (V[:, 1] - Y0) / (Y1 - Y0)],
                    np.array([1.0, 1, 1, 1]),
                    F,
                    0,
                )
            )
            log("grid", len(F))
        jtm.save(
            paths.HOME + "SM_H_Ground.jtm",
            ["ground_home"],
            ms[1:],
            ms[0],
            screens=[1, 0.5],
            nanite=dict(on=True),
            collision="complex",
            bake="H_Ground",
            origin=[0, 0, 0],
        )
        S = 2048
        x = (np.arange(S) + 0.5) / S * (X1 - X0) + X0
        y = (np.arange(S) + 0.5) / S * (Y1 - Y0) + Y0
        X, Y = np.meshgrid(x, y)
        at = T.masks(np.c_[X.ravel(), Y.ravel()])
        png(
            "T_GroundMask_Home",
            np.stack([at[k].reshape(S, S) for k in ("grass", "tone", "cement", "redsoil")], -1)[::-1],
        )
        gpu()
        st = 0.4
        x = np.arange(X0, X1 + 0.01, st)
        y = np.arange(Y0, Y1 + 0.01, st)
        X, Y = np.meshgrid(x, y, indexing="ij")
        V = np.c_[X.ravel(), Y.ravel(), (T.zh(X, Y) + 0.015).ravel()]
        i = np.arange(X.size).reshape(X.shape)
        a0, b, c_, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        F = np.r_[np.c_[a0, b, c_], np.c_[a0, c_, d]]
        N = np.tile([0, 0, 1.0], (len(F), 3, 1))
        hid = (
            [o for o in bpy.data.collections["L00 Ground, lanes and water"].objects]
            + [D[k] for k in ("Grass tufts", "Dry leaf litter", "Pebbles")]
            + [o for o in bpy.data.collections["G5 Garden plants"].objects if o.name.startswith("Weed")]
        )
        [setattr(o, "hide_render", True) for o in hid]
        uv = (np.c_[(V[:, 0] - X0) / (X1 - X0), (V[:, 1] - Y0) / (Y1 - Y0)])[F]
        ao, sun = bake_obj(dict(V=V, F=F, N=N), uv, "HGround", 2048, 40)
        png("T_Bake_H_Ground", np.dstack([ao, sun, np.zeros_like(ao)]))
        [setattr(o, "hide_render", False) for o in hid]
    elif part == "lanes":  # lanes and water share the ground's shade texture (same top-down mapping)
        X0, X1, Y0, Y1 = -84.0, 100.0, -66.0, 118.0
        top = lambda c: np.clip(
            np.stack([(c["V"][c["F"]][..., 0] - X0) / (X1 - X0), (c["V"][c["F"]][..., 1] - Y0) / (Y1 - Y0)], -1),
            0.001,
            0.999,
        )
        for o in bpy.data.collections["L00 Ground, lanes and water"].objects:
            if o.name == "Ground":
                continue
            c = gather([o])
            slots, ms, col = pack_colour(c)
            w = HM[o.material_slots[0].material.name]["slot"] == "water"
            h = emit(
                "H_" + clean(o.name),
                c,
                np.ones(len(c["F"]), bool),
                slots,
                ms,
                col,
                top(c),
                "H_Ground",
                [] if w else [0.5],
                [1] if w else [1, 0.4],
                "none" if w else "complex",
            )
            log(o.name, h["lods"], slots)
    elif part == "poles":
        o = [x for x in bpy.data.collections["L11 Poles and wires"].objects]
        for x in o:
            c = gather([x])
            slots, ms, col = pack_colour(c)
            h = emit(
                "H_" + clean(x.name),
                c,
                np.ones(len(c["F"]), bool),
                slots,
                ms,
                col,
                np.full((*c["F"].shape, 2), 0.5),
                "H_White",
                [0.4],
                [1, 0.3],
            )
            log(x.name, h["lods"], slots)
        png("T_Bake_H_White", np.ones((16, 16, 3), "f4") * [1, 1, 0])
    elif part == "plants":
        PN = palms()
        [palm(k, PN[k]) for k in ("PalmC", "PalmD")]
        for o in bpy.data.collections["_Library (plants)"].objects:
            c = combine([o], mods=False)
            V = c["V"] - 0
            lf = np.isin(c["M"], [i for i, s in enumerate(c["slots"]) if s.startswith("leaf")])
            N = c["N"].copy()
            H = max(V[:, 2].max(), 0.01)
            r = np.linalg.norm(V[:, :2], axis=1)
            N[lf] = nrm(N[lf] * 0.55 + [0, 0, 0.6])
            fl = np.clip((np.maximum(V[:, 2], 0) / H) ** 1.4 * 0.5 + 0.25 * np.clip(r / max(r.max(), 0.01), 0, 1), 0, 1)
            ao = np.clip(0.42 + 0.58 * np.clip(V[:, 2] / H * 0.8 + r / max(r.max(), 0.01) * 0.4, 0, 1), 0, 1)
            fn = geo(c)
            uv0 = boxuv(V, c["F"], fn)
            col = np.stack([c["rnd"][c["F"]], np.zeros(c["F"].shape), fl[c["F"]], ao[c["F"]]], -1)
            s = dict(V=V, F=c["F"], M=c["M"], N=N)
            v = weld(s, uv0, np.tile([1.0, 1.0], (*c["F"].shape[:2], 1)), col)
            k = o.name[:-1]
            h = jtm.save(
                paths.HOME + f"SM_{o.name}.jtm",
                c["slots"],
                [jtm.mesh(*v)],
                reduce=dict(Bamboo=[0.35, 0.12, 0.04], Weed=[0.5, 0.25]).get(k, [0.5, 0.22]),
                screens=dict(Bamboo=[1, 0.5, 0.25, 0.1], Weed=[1, 0.12, 0.05]).get(k, [1, 0.3, 0.1]),
                nanite=dict(on=k != "Weed", foliage=True),
                collision="none",
                bake="H_White",
            )
            log(o.name, h["lods"], h["slots"])
    else:
        neighbourhood([c.name for c in bpy.data.collections if c.name.startswith(part)][0])
log("ALL DONE", *parts)
