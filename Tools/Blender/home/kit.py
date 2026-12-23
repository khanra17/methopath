"""House kit for the home lanes: walls with real openings, windows, doors, sunshades, tile / tin / flat roofs, walls, poles."""

import bpy, numpy as np, math
from lib import MB as MB0, rotz, bez
from mats import M

R0 = np.random.default_rng(77)


def planar_uv(P, N):
    """metres along the horizontal (u) and up the slope (v) of any flat face; P,N (n,3)"""
    h = np.cross([0, 0, 1.0], N)
    l = np.linalg.norm(h, axis=1)
    fl = l < 0.17
    h = np.where(fl[:, None], [1.0, 0, 0], h / np.maximum(l, 1e-6)[:, None])
    w = np.where(fl[:, None], [0, 1.0, 0], np.cross(N, h))
    return np.c_[(P * h).sum(1), (P * w).sum(1)]


class MB(MB0):
    def __init__(s):
        super().__init__()
        s.r = []
        s.q = 0.5

    def add(s, V, F, m, smooth=False, rnd=None):
        super().add(V, F, m if not isinstance(m, str) else M[m], smooth)
        s.r.append(np.broadcast_to(np.asarray(s.q if rnd is None else rnd, float), (len(V),)).copy())

    def mi(s, m):
        return super().mi(M[m] if isinstance(m, str) else m)

    def obj(s, name, col, loc=(0, 0, 0), rz=0, bevel=0, seg=1, merge=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(s.v).tolist(), [], s.f)
        [me.materials.append(m) for m in s.mats]
        me.polygons.foreach_set("material_index", np.array(s.m, "i4"))
        me.polygons.foreach_set("use_smooth", np.array(s.sm, bool))
        me.update()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o.location = loc
        o.rotation_euler = (0, 0, rz)
        if bevel:
            q = o.modifiers.new("Bevel", "BEVEL")
            q.width = bevel
            q.segments = seg
            q.limit_method = "ANGLE"
            q.angle_limit = math.radians(50)
            q.harden_normals = True
        a = me.attributes.new("rnd", "FLOAT", "POINT")
        a.data.foreach_set("value", np.concatenate(s.r).astype("f4"))
        n = len(me.loops)
        vi = np.empty(n, "i4")
        me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        fn = np.empty(len(me.polygons) * 3, "f4")
        me.polygons.foreach_get("normal", fn)
        lt = np.empty(len(me.polygons), "i4")
        me.polygons.foreach_get("loop_total", lt)
        FN = np.repeat(fn.reshape(-1, 3), lt, axis=0)
        u = me.uv_layers.new(name="UVMap")
        u.data.foreach_set("uv", planar_uv(co[vi], FN).astype("f4").ravel())
        return o

    def hexa(s, V, m, rnd=None):
        """convex box from 8 corners (4 + 4), faces always turned outwards"""
        V = np.asarray(V, float)
        c = V.mean(0)
        F = []
        for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            p = V[list(f)]
            n = np.cross(p[2] - p[0], p[3] - p[1])
            F.append(f if n @ (p.mean(0) - c) > 0 else f[::-1])
        s.add(V, F, m, False, rnd)


# ------------------------------------------------------------------ roofs
def basis(U, V):
    u = U / np.linalg.norm(U)
    v = V / np.linalg.norm(V)
    n = np.cross(u, v)
    return u, v, (n if n[2] > 0 else -n)


up = lambda U, V: np.cross(U, V)[2] > 0


def tiles(b, P0, U, V, m="tile_red", tw=0.215, row=0.30, seed=0, moss=0.0):
    """rows of overlapping clay tiles; P0 eave corner, U along the eave, V up the slope (full lengths)"""
    P0, U, V = [np.array(x, float) for x in (P0, U, V)]
    Lu, Lv = np.linalg.norm(U), np.linalg.norm(V)
    u, v, n = basis(U, V)
    nc, nr = max(1, round(Lu / tw)), max(1, round(Lv / row))
    tw, row = Lu / nc, Lv / nr
    r = np.random.default_rng(seed + int(Lu * 100))
    J, I = np.meshgrid(np.arange(nr), np.arange(nc), indexing="ij")
    J, I = J.ravel(), I.ravel()
    k = len(J)
    px = np.array([0, 0.16, 0.34, 0.66, 1.01])
    pz = np.array([0.004, 0.030, 0.006, 0.0, 0.012])
    jv = r.normal(0, 0.010, k)
    jt = r.normal(0, 0.006, k)
    lift = 0.030 + r.normal(0, 0.004, k)
    v0 = (J * row - 0.0 + jv)[:, None]
    v1 = ((J + 1) * row + 0.05 + jv)[:, None]
    uu = (I[:, None] + px[None]) * tw + jt[:, None]
    Q = lambda a, c, h: P0 + a[..., None] * u + c[..., None] * v + h[..., None] * n
    lo = Q(uu, np.broadcast_to(v0, uu.shape), pz + lift[:, None] + 0.012)
    hi = Q(uu, np.broadcast_to(v1, uu.shape), pz - 0.004 + 0 * uu)
    lip = Q(uu, np.broadcast_to(v0 + 0.004, uu.shape), pz + lift[:, None] - 0.016)
    X = np.concatenate([lo, hi, lip], 1).reshape(-1, 3)
    t = np.array([(i, i + 1, 6 + i, 5 + i) for i in range(4)] + [(10 + i, 11 + i, i + 1, i) for i in range(4)])
    F = (t[None] + (np.arange(k) * 15)[:, None, None]).reshape(-1, 4)
    F = F if up(U, V) else F[:, ::-1]
    rn = np.repeat(np.clip(r.beta(1.6, 1.6, k) + moss * (r.random(k) < 0.3) * 0.5, 0, 1), 15)
    b.add(X, F.tolist(), m, False, rn)


def tin(b, P0, U, V, m="tin_rust", pitch=0.09, amp=0.013, seed=0):
    P0, U, V = [np.array(x, float) for x in (P0, U, V)]
    Lu = np.linalg.norm(U)
    u, v, n = basis(U, V)
    k = max(4, round(Lu / pitch * 2))
    r = np.random.default_rng(seed)
    t = np.arange(k + 1) / k
    h = amp * np.where(np.arange(k + 1) % 2, 1, -1) + 0.006 * np.sin(np.floor(t * Lu / 0.75) * 2.1)
    sh = np.floor(t * Lu / 0.75).astype(int)
    off = r.normal(0, 0.05, 99)[sh % 99]
    X = np.stack(
        [
            P0 + t[:, None] * U + h[:, None] * n + (off * 0.0)[:, None] * v,
            P0 + t[:, None] * U + V + h[:, None] * n + off[:, None] * v,
        ],
        1,
    ).reshape(-1, 3)
    b.add(
        X,
        [
            (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if up(U, V) else (2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i)
            for i in range(k)
        ],
        m,
        False,
        np.repeat(r.random(99)[sh % 99], 2),
    )


def cover(b, kind, P0, U, V, seed=0, under="wood_old"):
    P0, U, V = [np.array(x, float) for x in (P0, U, V)]
    u, v, n = basis(U, V)
    Lu, Lv = np.linalg.norm(U), np.linalg.norm(V)
    k, _, m = kind.partition(":")
    if k == "tile":
        tiles(b, P0, U, V, m or "tile_red", seed=seed)
        th = 0.02
    elif k == "tin":
        tin(b, P0, U, V, m or "tin_rust", seed=seed)
        th = 0.02
    else:  # thatch: thick shaggy slab
        nu, nv = max(3, int(Lu / 0.35)), max(3, int(Lv / 0.35))
        r = np.random.default_rng(seed)
        G = np.array(
            [
                P0 + U * i / nu + V * j / nv + n * (0.16 + r.normal() * 0.03)
                for i in range(nu + 1)
                for j in range(nv + 1)
            ]
        )
        b.grid(G, nu + 1, nv + 1, M[m or "thatch"], smooth=True, flip=not up(U, V))
        th = 0.0
        for a, c in ((P0, U), (P0 + V, U), (P0, V), (P0 + U, V)):
            X = np.array([a - n * 0.02, a + c - n * 0.02, a + c + n * 0.17, a + n * 0.17])
            ok = np.cross(X[1] - X[0], X[3] - X[0]) @ (X.mean(0) - (P0 + U / 2 + V / 2)) > 0
            b.add(X, [(0, 1, 2, 3) if ok else (3, 2, 1, 0)], m or "thatch")
    for i in range(max(2, int(Lu / 1.0)) + 1):
        p = P0 + U * (i / max(2, int(Lu / 1.0)))
        q = p + V
        w = u * 0.03
        b.hexa(
            [
                p - w - n * 0.10,
                p + w - n * 0.10,
                p + w - n * th,
                p - w - n * th,
                q - w - n * 0.10,
                q + w - n * 0.10,
                q + w - n * th,
                q - w - n * th,
            ],
            under,
        )
    for j in range(max(2, int(Lv / 0.8)) + 1):
        p = P0 + V * (j / max(2, int(Lv / 0.8))) * 0.98
        q = p + U
        w = v * 0.02
        b.hexa(
            [
                p - w - n * 0.05,
                p + w - n * 0.05,
                p + w - n * 0.0,
                p - w - n * 0.0,
                q - w - n * 0.05,
                q + w - n * 0.05,
                q + w - n * 0.0,
                q - w - n * 0.0,
            ],
            under,
        )


# ------------------------------------------------------------------ openings
def side(w, d, k, x0=0.0, y0=0.0):
    return {
        "S": lambda s, o, z: (x0 + s, y0 - d / 2 - o, z),
        "N": lambda s, o, z: (x0 - s, y0 + d / 2 + o, z),
        "E": lambda s, o, z: (x0 + w / 2 + o, y0 + s, z),
        "W": lambda s, o, z: (x0 - w / 2 - o, y0 - s, z),
    }[k]


def fb(b, F, s0, s1, o0, o1, z0, z1, m, dz=0.0):
    """box on a facade; dz lowers the outer edge (sloping shades)"""
    V = np.array(
        [
            F(s, o, z - (dz if o == max(o0, o1) else 0))
            for z in (z0, z1)
            for s, o in ((s0, o0), (s1, o0), (s1, o1), (s0, o1))
        ]
    )
    b.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], m)


def shade(b, F, c, w, z, m="cement", style="flat", dep=0.45, trim=None):
    if style == "peak":
        for a0, a1, za, zb in ((c - w / 2 - 0.22, c, z, z + 0.20), (c, c + w / 2 + 0.22, z + 0.20, z)):
            V = np.array(
                [
                    F(s, o, zz + t)
                    for s, zz in ((a0, za), (a1, zb))
                    for o, t in ((-0.02, 0), (dep, -0.05), (dep, 0.02), (-0.02, 0.07))
                ]
            )
            b.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m)
    elif style == "arc":
        q = np.linspace(-1, 1, 13)
        V = np.array(
            [
                F(c + t * (w / 2 + 0.2), o, z + 0.28 * (1 - t * t) + e)
                for t in q
                for o, e in ((-0.02, 0), (dep, 0), (dep, 0.07), (-0.02, 0.07))
            ]
        )
        b.add(
            V,
            [
                (i * 4 + k, i * 4 + 4 + k, i * 4 + 4 + (k + 1) % 4, i * 4 + (k + 1) % 4)
                for i in range(12)
                for k in range(4)
            ],
            m,
        )
    elif style == "tile":
        cover(
            b,
            "tile:tile_new",
            F(c - w / 2 - 0.25, dep + 0.1, z - 0.05),
            np.array(F(c + w / 2 + 0.25, dep + 0.1, z - 0.05)) - np.array(F(c - w / 2 - 0.25, dep + 0.1, z - 0.05)),
            np.array(F(c - w / 2 - 0.25, -0.02, z + 0.32)) - np.array(F(c - w / 2 - 0.25, dep + 0.1, z - 0.05)),
        )
    else:
        fb(b, F, c - w / 2 - 0.2, c + w / 2 + 0.2, -0.02, dep, z, z + 0.075, m, 0.03)
        trim and fb(b, F, c - w / 2 - 0.21, c + w / 2 + 0.21, dep - 0.02, dep + 0.012, z - 0.04, z + 0.05, trim)


def opening(b, F, o, wall):
    """o: dict(k,c,w,z,h,fr=frame colour,in=inner colour,st=style,sh=shade style,...) ; reveals + joinery inside a .14 m deep recess"""
    c, w, z, h = o["c"], o["w"], o["z"], o["h"]
    s0, s1, z1 = c - w / 2, c + w / 2, z + h
    D = 0.14
    fr = o.get("fr", "wood_brown")
    st = o.get("st", "bars")
    inn = o.get("in", "void")
    arch = o.get("arch", 0)
    for a in (s0, s1):
        b.add(
            np.array([F(a, 0, z), F(a, -D, z), F(a, -D, z1), F(a, 0, z1)]),
            [(0, 1, 2, 3) if a == s0 else (3, 2, 1, 0)],
            wall,
        )
    for q in (z, z1):
        b.add(
            np.array([F(s0, 0, q), F(s0, -D, q), F(s1, -D, q), F(s1, 0, q)]),
            [(0, 1, 2, 3) if q == z1 else (3, 2, 1, 0)],
            wall,
        )
    b.add(np.array([F(s0, -D, z), F(s1, -D, z), F(s1, -D, z1), F(s0, -D, z1)]), [(0, 1, 2, 3)], inn)
    if arch:  # rounded head: corners filled with wall
        t = np.linspace(0, math.pi, 13)
        ah = arch
        for q in range(12):
            a0, a1 = t[q], t[q + 1]
            x0_, x1_ = c - w / 2 * math.cos(a0), c - w / 2 * math.cos(a1)
            y0_, y1_ = z1 - ah + ah * math.sin(a0), z1 - ah + ah * math.sin(a1)
            b.add(
                np.array(
                    [
                        F(x0_, 0.001, y0_),
                        F(x1_, 0.001, y1_),
                        F(x1_, 0.001, z1 + 0.001),
                        F(x0_, 0.001, z1 + 0.001),
                        F(x0_, -D + 0.02, y0_),
                        F(x1_, -D + 0.02, y1_),
                    ]
                ),
                [(0, 1, 2, 3), (0, 4, 5, 1)],
                wall,
            )
        if o.get("ring"):
            P = [F(c - (w / 2 + 0.05) * math.cos(a), 0.02, z1 - ah + (ah + 0.05) * math.sin(a)) for a in t]
            b.tube([F(s0 - 0.05, 0.02, z)] + P + [F(s1 + 0.05, 0.02, z)], 0.05, M[o["ring"]], 4, smooth=False)
    if o["k"] == "win":
        e = 0.05
        for a, c_ in ((s0, s0 + e), (s1 - e, s1)):
            fb(b, F, a, c_, -0.11, -0.03, z, z1, fr)
        for a, c_ in ((z, z + e), (z1 - e, z1)):
            fb(b, F, s0, s1, -0.11, -0.03, a, c_, fr)
        nm = max(1, round(w / 0.55)) if st != "louver" else 1
        for i in range(1, nm):
            x = s0 + w * i / nm
            fb(b, F, x - 0.025, x + 0.025, -0.11, -0.035, z, z1, fr)
        g = o.get("bar", "iron")
        if st == "bars":
            [fb(b, F, x - 0.008, x + 0.008, -0.065, -0.049, z, z1, g) for x in np.arange(s0 + 0.1, s1 - 0.04, 0.115)]
            fb(b, F, s0, s1, -0.066, -0.05, z + h * 0.5 - 0.008, z + h * 0.5 + 0.008, g)
        elif st == "slats":
            [fb(b, F, s0, s1, -0.065, -0.045, q - 0.012, q + 0.012, g) for q in np.arange(z + 0.12, z1 - 0.04, 0.13)]
        elif st == "grid":
            for q in np.arange(z + 0.1, z1 - 0.03, 0.13):
                fb(b, F, s0, s1, -0.062, -0.05, q - 0.007, q + 0.007, g)
            for i, q in enumerate(np.arange(z + 0.035, z1 - 0.05, 0.13)):
                [
                    fb(b, F, x - 0.006, x + 0.006, -0.062, -0.05, q, min(q + 0.13, z1), g)
                    for x in np.arange(s0 + 0.09 + (0.09 if i % 2 else 0), s1 - 0.03, 0.18)
                ]
        elif st == "louver":
            for x0_, x1_ in ((s0 + 0.03, c - 0.01), (c + 0.01, s1 - 0.03)):
                [
                    fb(b, F, x0_ + 0.04, x1_ - 0.04, -0.09, -0.04, q, q + 0.030, o.get("leaf", fr), 0.018)
                    for q in np.arange(z + 0.08, z1 - 0.08, 0.048)
                ]
                [
                    fb(b, F, a, a + 0.045, -0.09, -0.03, z + 0.03, z1 - 0.03, o.get("leaf", fr))
                    for a in (x0_, x1_ - 0.045)
                ]
        elif st == "shut":  # closed or half-open plank shutters
            lf = o.get("leaf", fr)
            nm = 2
            for i in range(nm):
                x0_, x1_ = s0 + w * i / nm + 0.012, s0 + w * (i + 1) / nm - 0.012
                fb(b, F, x0_, x1_, -0.08, -0.045, z + 0.03, z1 - 0.03, lf)
                [fb(b, F, x0_, x1_, -0.05, -0.028, q, q + 0.06, lf) for q in (z + 0.1, z + h * 0.5, z1 - 0.16)]
        elif st == "glass":
            b.add(
                np.array([F(s0, -0.08, z), F(s1, -0.08, z), F(s1, -0.08, z1), F(s0, -0.08, z1)]),
                [(0, 1, 2, 3)],
                "glass_dark",
            )
            [fb(b, F, s0, s1, -0.09, -0.055, q - 0.012, q + 0.012, fr) for q in np.arange(z + 0.38, z1 - 0.1, 0.38)]
        if o.get("sill", 1):
            fb(b, F, s0 - 0.06, s1 + 0.06, -0.03, 0.07, z - 0.06, z, o.get("sillm", "cement"))
    else:
        lf = o.get("leaf", fr)
        e = 0.06
        for a, c_ in ((s0, s0 + e), (s1 - e, s1)):
            fb(b, F, a, c_, -0.12, 0.015, z, z1, fr)
        fb(b, F, s0, s1, -0.12, 0.015, z1 - e, z1, fr)
        if st == "roller":
            [
                fb(b, F, s0 + e, s1 - e, -0.09, -0.07 - 0.012 * (i % 2), q, q + 0.07, lf)
                for i, q in enumerate(np.arange(z, z1 - e, 0.07))
            ]
        elif st == "open":
            pass
        elif st == "ornate":
            for sg in (-1, 1):
                a, c_ = (c - w / 2 + e, c - 0.01) if sg < 0 else (c + 0.01, c + w / 2 - e)
                cx = (a + c_) / 2
                fb(b, F, a, c_, -0.08, -0.045, z + 0.03, z1 - e, lf)
                for x0_, x1_, q0, q1 in (
                    (a + 0.05, c_ - 0.05, z + 0.10, z + 0.13),
                    (a + 0.05, c_ - 0.05, z1 - 0.2, z1 - 0.17),
                    (a + 0.05, a + 0.08, z + 0.1, z1 - 0.17),
                    (c_ - 0.08, c_ - 0.05, z + 0.1, z1 - 0.17),
                ):
                    fb(b, F, x0_, x1_, -0.05, -0.03, q0, q1, o.get("orn", "brass"))
                for q in (z + h * 0.3, z + h * 0.62):
                    b.add(
                        np.array(
                            [
                                F(cx, -0.028, q - 0.2),
                                F(cx + 0.14, -0.028, q),
                                F(cx, -0.028, q + 0.2),
                                F(cx - 0.14, -0.028, q),
                            ]
                        ),
                        [(0, 1, 2, 3)],
                        o.get("orn2", "panel_orange"),
                    )
                    b.add(
                        np.array(
                            [
                                F(cx, -0.022, q - 0.1),
                                F(cx + 0.07, -0.022, q),
                                F(cx, -0.022, q + 0.1),
                                F(cx - 0.07, -0.022, q),
                            ]
                        ),
                        [(0, 1, 2, 3)],
                        o.get("orn", "brass"),
                    )
        elif st == "tin":
            [
                fb(b, F, x, min(x + 0.09, s1 - e), -0.08, -0.06 + 0.012 * (i % 2), z + 0.02, z1 - e, lf)
                for i, x in enumerate(np.arange(s0 + e, s1 - e, 0.09))
            ]
            [fb(b, F, s0 + e, s1 - e, -0.05, -0.035, q, q + 0.04, "iron") for q in (z + 0.4, z + h * 0.75)]
        else:
            n = 1 if w < 1.0 else 2
            for i in range(n):
                x0_, x1_ = s0 + e + (w - 2 * e) * i / n + 0.006, s0 + e + (w - 2 * e) * (i + 1) / n - 0.006
                fb(b, F, x0_, x1_, -0.09, -0.05, z + 0.02, z1 - e, lf)
                if st == "panel":
                    [
                        fb(b, F, x0_ + 0.08, x1_ - 0.08, -0.055, -0.032, z + h * a, z + h * c_, lf)
                        for a, c_ in ((0.06, 0.30), (0.36, 0.60), (0.66, 0.90))
                    ]
                else:
                    [
                        fb(b, F, x0_ + 0.02, x1_ - 0.02, -0.055, -0.03, q, q + 0.09, lf)
                        for q in (z + 0.2, z + h * 0.5, z + h * 0.82)
                    ]
        if z > 0.12 and o.get("steps", 1):
            n = max(1, round(z / 0.17))
            [
                fb(
                    b,
                    F,
                    s0 - 0.12,
                    s1 + 0.12,
                    -0.02,
                    0.28 * (n - i),
                    -0.1,
                    z * (i + 1) / n - 0.0 * z,
                    o.get("stepm", "cement"),
                )
                for i in range(n)
            ]
    if o.get("sh", "flat"):
        shade(
            b,
            F,
            c,
            w,
            z1 + o.get("shz", 0.10),
            o.get("shm", "cement"),
            o.get("sh", "flat"),
            o.get("shd", 0.45),
            o.get("sht"),
        )


def facade(b, F, L, H, ops, mat, z0=0.0):
    """wall skin with holes. mat: material or [(top height, material), ...]"""
    ms = mat if isinstance(mat, list) else [(1e9, mat)]
    S = {-L / 2, L / 2}
    Z = {z0, H}
    for o in ops:
        S |= {o["c"] - o["w"] / 2, o["c"] + o["w"] / 2}
        Z |= {o["z"], o["z"] + o["h"]}
    Z |= {q for q, _ in ms if z0 < q < H}
    for a in np.arange(-L / 2 + 2.5, L / 2 - 1, 2.5):
        S.add(a)
    S = sorted(S)
    Z = sorted(z for z in Z if z0 - 1e-6 <= z <= H + 1e-6)
    pick = lambda z: next(m for q, m in ms if z < q)
    for s0, s1 in zip(S[:-1], S[1:]):
        if s1 - s0 < 1e-4:
            continue
        for a, c in zip(Z[:-1], Z[1:]):
            if c - a < 1e-4:
                continue
            sm, zm = (s0 + s1) / 2, (a + c) / 2
            if any(abs(sm - o["c"]) < o["w"] / 2 and o["z"] < zm < o["z"] + o["h"] for o in ops):
                continue
            b.add(np.array([F(s0, 0, a), F(s1, 0, a), F(s1, 0, c), F(s0, 0, c)]), [(0, 1, 2, 3)], pick(zm))
    for o in ops:
        opening(b, F, o, pick(o["z"] + o["h"] / 2))


W_ = lambda c, w=1.0, z=1.0, h=1.2, **k: dict(k="win", c=c, w=w, z=z, h=h, **k)
D_ = lambda c, w=0.95, z=0.3, h=2.05, **k: dict(k="door", c=c, w=w, z=z, h=h, **k)


def tank(b, x, y, z, m="tank_black", r=0.5, h=1.05):
    b.lathe(
        [
            (r * 0.96, z),
            (r, z + 0.1),
            (r * 0.96, z + h * 0.33),
            (r, z + h * 0.36),
            (r * 0.96, z + h * 0.6),
            (r, z + h * 0.63),
            (r, z + h * 0.82),
            (r * 0.75, z + h * 0.95),
            (r * 0.36, z + h),
            (r * 0.36, z + h + 0.08),
            (0.01, z + h + 0.09),
        ],
        M[m],
        18,
        (x, y, 0),
    )


def pipe(b, F, s, z1, m="pvc", r=0.045, o=0.07, z0=0.05):
    b.tube([F(s, o, z1), F(s, o, z0 + 0.12), F(s, o + 0.12, z0)], r, M[m], 7)
    [fb(b, F, s - 0.07, s + 0.07, 0.0, 0.03, q, q + 0.03, "iron") for q in np.arange(z0 + 0.5, z1, 1.5)]


def balusters(b, p, q, z, h, m, m2=None, rail="cement"):
    p, q = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(q - p)
    d = (q - p) / L
    an = math.atan2(d[1], d[0])
    n = max(2, int(L / 0.2))
    c = (p + q) / 2
    b.box((*c, z + h - 0.05), (L + 0.1, 0.16, 0.10), M[rail], an)
    b.box((*c, z + 0.05), (L + 0.1, 0.16, 0.10), M[rail], an)
    for i in range(n):
        x = p + (q - p) * (i + 0.5) / n
        b.lathe(
            [
                (0.045, z + 0.1),
                (0.05, z + 0.16),
                (0.025, z + 0.24),
                (0.055, z + h * 0.5),
                (0.025, z + h - 0.24),
                (0.05, z + h - 0.16),
                (0.045, z + h - 0.1),
            ],
            M[m if i % 2 or not m2 else m2],
            7,
            (*x, 0),
            caps=False,
        )


def house(
    col,
    name,
    cx,
    cy,
    w,
    d,
    rot=0.0,
    st=1,
    fh=3.1,
    wall="plaster_grey",
    ops=None,
    roof="flat",
    plinth=0.35,
    pm="cement",
    par=0.55,
    parm=None,
    cop="cement",
    over=0.28,
    slab="cement",
    pitch=1.5,
    axis="x",
    rm="tile:tile_red",
    base=None,
    extra=None,
    tanks=(),
    room=None,
    rooms_ops=None,
    gablem=None,
    z=None,
    bevel=0.010,
    corn=None,
    pipes=(),
    band=None,
):
    """one building. ops: {'S':[...],'N':[...],'E':[...],'W':[...]} positions are metres from the middle of that side; heights from the ground"""
    from locality import zh

    b = MB()
    ops = ops or {}
    zz = zh(cx, cy) if z is None else z
    rz = math.radians(rot)
    b.frame(rotz(rz), (cx, cy, zz))
    H = st * fh + plinth
    wl = wall if isinstance(wall, list) else [(1e9, wall)]
    if base:
        wl = [(base[0], base[1])] + wl
    for k, L in (("S", w), ("N", w), ("E", d), ("W", d)):
        F = side(w, d, k)
        facade(b, F, L, H, [dict(o) for o in ops.get(k, [])], wl, -0.5)
        if plinth > 0.05:
            fb(b, F, -L / 2 - 0.06, L / 2 + 0.06, -0.02, 0.06, -0.5, plinth * 0.72, pm)
        if band:
            [fb(b, F, -L / 2 - 0.03, L / 2 + 0.03, -0.02, 0.035, q0, q1, bm) for q0, q1, bm in band]
    for k, s in pipes:
        pipe(b, side(w, d, k), s, H - 0.1)
    if roof == "flat":
        b.b2((-w / 2 - over, -d / 2 - over, H - 0.02), (w / 2 + over, d / 2 + over, H + 0.13), M[slab])
        pm_ = parm or (wl[-1][1])
        if corn:
            b.b2(
                (-w / 2 - over - 0.03, -d / 2 - over - 0.03, H + 0.03),
                (w / 2 + over + 0.03, d / 2 + over + 0.03, H + 0.10),
                M[corn],
            )
        if par > 0:
            t = 0.13
            q = H + 0.13
            for a, c in (
                ((-w / 2, -d / 2), (w / 2, -d / 2 + t)),
                ((-w / 2, d / 2 - t), (w / 2, d / 2)),
                ((-w / 2, -d / 2 + t), (-w / 2 + t, d / 2 - t)),
                ((w / 2 - t, -d / 2 + t), (w / 2, d / 2 - t)),
            ):
                b.b2((*a, q), (*c, q + par), M[pm_])
                b.b2((a[0] - 0.04, a[1] - 0.04, q + par), (c[0] + 0.04, c[1] + 0.04, q + par + 0.06), M[cop])
        b.b2((-w / 2 + 0.1, -d / 2 + 0.1, H + 0.1), (w / 2 - 0.1, d / 2 - 0.1, H + 0.15), M["roof_top"])
    elif roof in ("gable", "shed"):
        kd = rm
        e = 0.35
        if roof == "gable":
            if axis == "x":
                V = [(sx * w / 2, sy * d / 2, H) for sx in (-1, 1) for sy in (-1, 1)] + [
                    (-w / 2, 0, H + pitch),
                    (w / 2, 0, H + pitch),
                ]
                gm = gablem or wl[-1][1]
                b.add(np.array(V), [(0, 4, 1), (2, 3, 5)], gm)
                sl = pitch / (d / 2)
                for sg in (-1, 1):
                    U = np.array([sg * (w + 2 * e), 0, 0])
                    P = np.array([-U[0] / 2, sg * (d / 2 + e), H - e * sl])
                    cover(
                        b,
                        kd,
                        P,
                        U,
                        np.array([0, -sg * (d / 2 + e), pitch + e * sl]),
                        seed=int(abs(cx * 7 + cy * 3) + sg),
                    )
                b.tube(
                    [(-w / 2 - e, 0, H + pitch + 0.03), (w / 2 + e, 0, H + pitch + 0.03)],
                    0.09,
                    M[kd.split(":")[1] if ":" in kd else "tile_red"],
                    7,
                )
            else:
                V = [(sx * w / 2, sy * d / 2, H) for sx in (-1, 1) for sy in (-1, 1)] + [
                    (0, -d / 2, H + pitch),
                    (0, d / 2, H + pitch),
                ]
                gm = gablem or wl[-1][1]
                b.add(np.array(V), [(0, 2, 4), (1, 5, 3)], gm)
                sl = pitch / (w / 2)
                for sg in (-1, 1):
                    U = np.array([0, -sg * (d + 2 * e), 0])
                    P = np.array([sg * (w / 2 + e), -U[1] / 2, H - e * sl])
                    cover(
                        b,
                        kd,
                        P,
                        U,
                        np.array([-sg * (w / 2 + e), 0, pitch + e * sl]),
                        seed=int(abs(cx * 7 + cy * 3) + sg),
                    )
                b.tube(
                    [(0, -d / 2 - e, H + pitch + 0.03), (0, d / 2 + e, H + pitch + 0.03)],
                    0.09,
                    M[kd.split(":")[1] if ":" in kd else "tile_red"],
                    7,
                )
        else:  # shed: high side given by axis letter
            hi = axis
            q = {
                "N": ((-w / 2 - e, -d / 2 - e), (w + 2 * e, 0), (0, d + 2 * e)),
                "S": ((w / 2 + e, d / 2 + e), (-w - 2 * e, 0), (0, -d - 2 * e)),
                "E": ((-w / 2 - e, d / 2 + e), (0, -d - 2 * e), (w + 2 * e, 0)),
                "W": ((w / 2 + e, -d / 2 - e), (0, d + 2 * e), (-w - 2 * e, 0)),
            }[hi]
            cover(b, kd, (*q[0], H - 0.05), (*q[1], 0), (*q[2], pitch), seed=int(abs(cx * 7 + cy * 3)))
            nz = (
                lambda x, y: {"N": (y + d / 2) / d, "S": (d / 2 - y) / d, "E": (x + w / 2) / w, "W": (w / 2 - x) / w}[
                    hi
                ]
                * pitch
                * 0.92
            )
            for (xa, ya), (xb, yb) in (
                ((-w / 2, -d / 2), (w / 2, -d / 2)),
                ((w / 2, -d / 2), (w / 2, d / 2)),
                ((w / 2, d / 2), (-w / 2, d / 2)),
                ((-w / 2, d / 2), (-w / 2, -d / 2)),
            ):
                b.add(
                    np.array(
                        [(xa, ya, H - 0.001), (xb, yb, H - 0.001), (xb, yb, H + nz(xb, yb)), (xa, ya, H + nz(xa, ya))]
                    ),
                    [(0, 1, 2, 3)],
                    gablem or wl[-1][1],
                )
    if room:  # room on the roof: (x0,y0,w,d,h,material)
        x, y, rw, rd, rh, rmt = room
        zr = H + 0.13
        ro = rooms_ops or {}
        for k, L in (("S", rw), ("N", rw), ("E", rd), ("W", rd)):
            FF = side(rw, rd, k, x, y)
            facade(
                b,
                lambda s, o, z, FF=FF: FF(s, o, z + zr),
                L,
                rh,
                [dict(o) for o in ro.get(k, [])],
                rmt if isinstance(rmt, list) else [(1e9, rmt)],
                -0.1,
            )
        b.b2(
            (x - rw / 2 - 0.25, y - rd / 2 - 0.25, zr + rh),
            (x + rw / 2 + 0.25, y + rd / 2 + 0.25, zr + rh + 0.12),
            M[slab],
        )
    for x, y, tm in tanks:
        tank(
            b,
            x,
            y,
            H
            + 0.15
            + (
                0
                if not (room and abs(x - room[0]) < room[2] / 2 and abs(y - room[1]) < room[3] / 2)
                else room[4] + 0.12
            ),
            tm,
        )
    if extra:
        extra(b, w, d, H)
    b.q = 0.5
    return b.obj(name, col, bevel=bevel)


# ------------------------------------------------------------------ outdoor pieces
def wall_run(b, P, h, m, cap="cement", t=0.14, pier=None, pierm=None, capw=0.05, base=None, zf=None, step=1.6):
    from locality import zh

    P = np.array(P, float)
    for a, c in zip(P[:-1], P[1:]):
        L = np.linalg.norm(c - a)
        an = math.atan2(*(c - a)[::-1])
        n = max(1, round(L / step))
        for i in range(n):
            p = a + (c - a) * (i + 0.5) / n
            z = zh(*p)
            b.box((*p, z + h / 2 - 0.2), (L / n + 0.012, t, h + 0.4), M[m] if isinstance(m, str) else m, an)
            if cap:
                b.box((*p, z + h + 0.03), (L / n + 0.014, t + 2 * capw, 0.06), M[cap], an)
            if base:
                b.box((*p, z + base[0] / 2), (L / n + 0.014, t + 0.03, base[0]), M[base[1]], an)
        if pier:
            k = max(1, round(L / pier))
            for i in range(k + 1):
                q = a + (c - a) * i / k
                z = zh(*q)
                b.box((*q, z + (h + 0.12) / 2 - 0.2), (0.30, 0.30, h + 0.52), M[pierm or m], an)
                b.box((*q, z + h + 0.14), (0.38, 0.38, 0.07), M[cap or "cement"], an)


def fence(b, P, h, m="bamboo", step=0.16, rails=2, r=0.018, seed=0, lean=0.03):
    from locality import zh

    P = np.array(P, float)
    g = np.random.default_rng(seed)
    for a, c in zip(P[:-1], P[1:]):
        L = np.linalg.norm(c - a)
        for t in np.arange(0, 1, step / L):
            p = a + (c - a) * t
            z = zh(*p)
            hh = h * g.uniform(0.86, 1.12)
            b.q = g.random()
            b.tube([(*p, z - 0.1), (*(p + g.normal(0, lean, 2)), z + hh)], r * g.uniform(0.8, 1.2), M[m], 5)
        for k in range(rails):
            zq = h * (k + 0.6) / rails
            b.tube([(*a, zh(*a) + zq), (*c, zh(*c) + zq)], r * 1.2, M[m], 5)
    b.q = 0.5


def pole(b, x, y, h=7.6, lean=(0, 0), arm=1, an=0.0, lamp=0, m="pole_conc", stay=None):
    from locality import zh

    z = zh(x, y)
    q = np.array([[1, 0, lean[0]], [0, 1, lean[1]], [0, 0, 1.0]])
    b.frame(rotz(an) @ q, (x, y, z))
    b.box((0, 0, h / 2 - 0.3), (0.24, 0.20, h + 0.6), M[m], taper=0.62)
    b.box((0.0, -0.12, 1.75), (0.2, 0.012, 0.5), M["poster"])
    b.q = 0.9
    b.box((0.0, -0.123, 1.2), (0.19, 0.012, 0.3), M["poster2"])
    b.q = 0.5
    if arm:
        for k, zc in enumerate((h - 0.25, h - 0.65)[:arm]):
            b.box((0, 0, zc), (1.3 - 0.3 * k, 0.06, 0.06), M["iron"])
            [
                b.lathe(
                    [(0.03, zc + 0.03), (0.05, zc + 0.08), (0.03, zc + 0.12), (0.045, zc + 0.16), (0.01, zc + 0.19)],
                    M["white_pl"],
                    8,
                    (e * (1.3 - 0.3 * k), 0, 0),
                )
                for e in (-0.45, 0, 0.45)
            ]
    b.box((0.13, -0.05, h - 1.6), (0.12, 0.18, 0.3), M["steel"])
    g = np.random.default_rng(int(abs(x * 10)))
    [
        b.tube(
            bez(
                [
                    (0.0, -0.1, h - 1.0 - i * 0.12),
                    (0.18 + 0.1 * g.random(), -0.16, h - 1.35 - i * 0.1),
                    (0.05, -0.12, h - 1.9 - i * 0.1),
                ],
                8,
            ),
            0.010,
            M["blk"],
            4,
        )
        for i in range(4)
    ]
    if lamp:
        b.tube([(0, -0.1, h - 1.5), (0, -0.9, h - 1.1)], 0.022, M["iron"], 6)
        b.box((0, -1.05, h - 1.08), (0.14, 0.4, 0.07), M["white_pl"])
    b.frame()
    return np.array([x, y, z]) + rotz(an) @ q @ np.array([0, 0, h - 0.15])


def cable(b, p, q, sag=0.5, r=0.011, n=14, m="blk"):
    p, q = np.array(p, float), np.array(q, float)
    t = np.linspace(0, 1, n)[:, None]
    w = p * (1 - t) + q * t
    w[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]
    b.tube(w, r, M[m], 4, caps=False)


def bricks_pile(b, x, y, w, d, h, rot=0.0, seed=0, m="brick_new", mess=0.06):
    from locality import zh

    r = np.random.default_rng(seed)
    z = zh(x, y)
    b.frame(rotz(math.radians(rot)), (x, y, z))
    nx, ny, nz = max(1, int(w / 0.25)), max(1, int(d / 0.125)), max(1, int(h / 0.076))
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                if 0 < i < nx - 1 and 0 < j < ny - 1 and k < nz - 2:
                    continue
                if k > nz - 3 and r.random() < 0.28 + mess * 2:
                    continue
                b.q = r.random()
                b.box(
                    (
                        (i + 0.5) * 0.25 - w / 2 + r.normal() * mess * 0.15,
                        (j + 0.5) * 0.125 - d / 2 + r.normal() * mess * 0.12,
                        (k + 0.5) * 0.076,
                    ),
                    (0.238, 0.113, 0.07),
                    M[m],
                    r.normal() * mess,
                )
    for i in range(int(14 + w * 8)):
        a = r.random() * 6.28
        q = np.array([math.cos(a) * (w / 2 + r.random() * 0.5), math.sin(a) * (d / 2 + r.random() * 0.4)])
        b.q = r.random()
        b.box((*q, 0.04), (0.238, 0.113, 0.07), M[m], r.random() * 3)
    b.q = 0.5
    b.frame()


def straw_wall(b, P, h, t=0.9, m="jute", seed=0, top="thatch"):
    """long stacks of jute sticks / dung-cake bundles drying along the lane"""
    from locality import zh

    P = np.array(P, float)
    r = np.random.default_rng(seed)
    for a, c in zip(P[:-1], P[1:]):
        L = np.linalg.norm(c - a)
        d = (c - a) / L
        nrm_ = np.array([-d[1], d[0]])
        nu, nv = max(3, int(L / 0.22)), max(4, int(h / 0.11))
        z = zh(*((a + c) / 2))
        for sg in (-1, 1):
            G = []
            for i in range(nu + 1):
                for j in range(nv + 1):
                    v = j / nv
                    o = (
                        t / 2 * (1 - 0.12 * v)
                        + 0.05 * math.sin(j * 2.1 + i * 0.3) * (0.6 + 0.4 * r.random())
                        + r.normal() * 0.018
                    )
                    G.append((*(a + d * L * i / nu + nrm_ * sg * o), z - 0.05 + h * v + 0.05 * math.sin(i * 0.9) * v))
            b.grid(np.array(G), nu + 1, nv + 1, M[m], smooth=False, flip=sg > 0)
        for e_, s_ in ((a, -1), (c, 1)):
            V = np.array(
                [
                    (*(e_ + nrm_ * o), zz)
                    for o, zz in ((-t / 2, z - 0.05), (t / 2, z - 0.05), (t / 2 * 0.88, z + h), (-t / 2 * 0.88, z + h))
                ]
            )
            b.add(V, [(0, 1, 2, 3) if s_ > 0 else (3, 2, 1, 0)], m)
        G = [
            (
                *(a + d * L * (i / nu) + nrm_ * o),
                z + h + 0.16 * (1 - (abs(o) / (t / 2 + 0.1)) ** 2) + r.normal() * 0.025,
            )
            for i in range(nu + 1)
            for o in np.linspace(-t / 2 - 0.1, t / 2 + 0.1, 6)
        ]
        b.grid(np.array(G), nu + 1, 6, M[top], smooth=False, flip=False)


def cone_stack(b, x, y, r, h, cone, m="jute", cm="tin_rust", seed=0):
    """round granary / straw stack under a conical tin hat"""
    from locality import zh

    z = zh(x, y)
    k = 26
    t = np.arange(k) / k * 2 * np.pi
    g = np.random.default_rng(seed)
    V = []
    for j in range(9):
        v = j / 8
        V.append(
            np.c_[
                (r * (0.82 + 0.10 * v) + 0.05 * np.sin(j * 2.4) + g.normal(0, 0.02, k)) * np.cos(t),
                (r * (0.82 + 0.10 * v) + 0.05 * np.sin(j * 2.4)) * np.sin(t),
                np.full(k, h * v - 0.05),
            ]
        )
    b.add(
        np.concatenate(V) + [x, y, z],
        [
            (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
            for j in range(8)
            for i in range(k)
        ],
        m,
    )
    n = 16
    t = np.arange(n) / n * 2 * np.pi
    q = np.repeat(g.random(n), 4)
    A = np.array([[x + (r * 1.22) * math.cos(a), y + (r * 1.22) * math.sin(a), z + h - 0.12] for a in t])
    B = np.array([[x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z + h + cone] for a in t])
    V = []
    F = []
    for i in range(n):
        j = (i + 1) % n
        V += [A[i], A[j], B[j], B[i]]
        F.append(tuple(range(i * 4, i * 4 + 4)))
    b.add(np.array(V), F, cm, False, q)
    b.lathe([(0.14, h + cone - 0.02), (0.10, h + cone + 0.07), (0.01, h + cone + 0.10)], M[cm], 10, (x, y, z))
    b.tube(
        [(x + r * 1.22 * math.cos(a), y + r * 1.22 * math.sin(a), z + h - 0.12) for a in np.r_[t, t[:1]]],
        0.018,
        M["iron"],
        5,
    )
