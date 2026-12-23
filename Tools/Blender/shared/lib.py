import bpy, bmesh, numpy as np, math

rng = np.random.default_rng(1)


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


class MB:
    """mesh builder: collects quads/tris/ngons with materials, makes one object"""

    def __init__(s):
        s.v = []
        s.f = []
        s.m = []
        s.sm = []
        s.n = 0
        s.mats = []
        s.M = np.eye(3)
        s.T = np.zeros(3)

    def frame(s, M=None, T=None):
        s.M = np.eye(3) if M is None else np.array(M, float)
        s.T = np.zeros(3) if T is None else np.array(T, float)
        return s

    def mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def add(s, V, F, m, smooth=False):
        V = np.asarray(V, float) @ s.M.T + s.T
        k = s.mi(m)
        flip = np.linalg.det(s.M) < 0
        s.v.append(V)
        for f in F:
            f = [int(i) + s.n for i in f]
            s.f.append(f[::-1] if flip else f)
            s.m.append(k)
            s.sm.append(smooth)
        s.n += len(V)

    def box(s, c, d, m, rz=0, taper=1.0):
        x, y, z = np.array(d) / 2.0
        t = taper
        V = np.array(
            [
                [-x, -y, -z],
                [x, -y, -z],
                [x, y, -z],
                [-x, y, -z],
                [-x * t, -y * t, z],
                [x * t, -y * t, z],
                [x * t, y * t, z],
                [-x * t, y * t, z],
            ]
        )
        if rz:
            V = V @ rotz(rz).T
        s.add(V + np.array(c), [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    def b2(s, lo, hi, m):
        lo, hi = np.minimum(lo, hi) * 1.0, np.maximum(lo, hi) * 1.0
        s.box((lo + hi) / 2, hi - lo, m)

    def prism(s, P, z0, z1, m, m_top=None):
        P = np.array(P, float)
        a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if a < 0:
            P = P[::-1]
        n = len(P)
        V = np.r_[np.c_[P, np.full(n, z0)], np.c_[P, np.full(n, z1)]]
        s.add(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)
        s.add(V, [list(range(n))[::-1]], m)
        s.add(V, [list(range(n, 2 * n))], m_top or m)

    def tube(s, P, r, m, k=8, caps=True, closed=False, flat=1.0, up=None, smooth=True):
        P = np.asarray(P, float)
        n = len(P)
        r = np.broadcast_to(np.asarray(r, float), (n,))
        T = nrm(np.gradient(P, axis=0)) if not closed else nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        a = (
            np.array(up, float)
            if up is not None
            else (np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0]))
        )
        N = nrm(np.cross(np.cross(T[0], a), T[0]))
        th = np.arange(k) / k * 2 * np.pi + math.pi / k
        V = []
        for j in range(n):
            N = nrm(N - T[j] * (N @ T[j]))
            B = np.cross(T[j], N)
            V.append(P[j] + np.cos(th)[:, None] * N * r[j] + np.sin(th)[:, None] * B * r[j] * flat)
        F = []
        e = n if closed else n - 1
        for j in range(e):
            a0 = j * k
            b0 = ((j + 1) % n) * k
            F += [(a0 + i, a0 + (i + 1) % k, b0 + (i + 1) % k, b0 + i) for i in range(k)]
        if caps and not closed:
            F += [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]
        s.add(np.concatenate(V), F, m, smooth)

    def lathe(s, prof, m, k=20, c=(0, 0, 0), smooth=True, axis="z", caps=True):
        prof = np.array(prof, float)
        th = np.arange(k) / k * 2 * np.pi
        V = []
        for r, z in prof:
            V.append(np.c_[r * np.cos(th), r * np.sin(th), np.full(k, z)])
        V = np.concatenate(V)
        n = len(prof)
        F = [
            (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
            for j in range(n - 1)
            for i in range(k)
        ]
        if axis == "y":
            V = V[:, [0, 2, 1]] * np.array([1, 1, -1])
        if axis == "x":
            V = V[:, [2, 1, 0]] * np.array([1, 1, -1])
        if caps:
            F += [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]
        s.add(V + np.array(c), F, m, smooth)

    def torus(s, c, R, r, m, k=40, q=8, axis="y", flat=1.0):
        t = np.arange(k) / k * 2 * np.pi
        P = np.c_[R * np.cos(t), np.zeros(k), R * np.sin(t)]
        if axis == "z":
            P = P[:, [0, 2, 1]]
        if axis == "x":
            P = P[:, [1, 0, 2]]
        s.tube(P + np.array(c), r, m, q, closed=True, flat=flat)

    def ell(s, c, r, m, k=16, q=10, M=None, p=1.0):
        u = np.linspace(0, math.pi, q + 1)
        th = np.arange(k) / k * 2 * np.pi
        sg = lambda x: np.sign(x) * np.abs(x) ** p
        V = np.concatenate(
            [
                np.c_[sg(np.sin(a)) * sg(np.cos(th)), sg(np.sin(a)) * sg(np.sin(th)), np.full(k, -sg(np.cos(a)))]
                for a in u
            ]
        ) * np.array(r)
        if M is not None:
            V = V @ np.array(M).T
        F = [
            (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
            for j in range(q)
            for i in range(k)
        ]
        s.add(V + np.array(c), F, m, True)

    def grid(s, V, nu, nv, m, smooth=True, flip=False):
        """V (nu*nv,3) row-major"""
        F = [
            (i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1)
            for i in range(nu - 1)
            for j in range(nv - 1)
        ]
        if flip:
            F = [f[::-1] for f in F]
        s.add(V, F, m, smooth)

    def obj(s, name, col, loc=(0, 0, 0), rz=0, bevel=0, seg=2, merge=False):
        me = bpy.data.meshes.new(name)
        V = np.concatenate(s.v)
        me.from_pydata(V.tolist(), [], s.f)
        for m in s.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", np.array(s.m, "i4"))
        me.polygons.foreach_set("use_smooth", np.array(s.sm, bool))
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o.location = loc
        o.rotation_euler = (0, 0, rz)
        if merge:
            w = o.modifiers.new("Weld", "WELD")
            w.merge_threshold = 0.0005
        if bevel:
            b = o.modifiers.new("Bevel", "BEVEL")
            b.width = bevel
            b.segments = seg
            b.limit_method = "ANGLE"
            b.angle_limit = math.radians(40)
            b.harden_normals = True
        return o


def raw_mesh(name, V, F, mat, attr=None, smooth=True):
    me = bpy.data.meshes.new(name)
    n = len(V)
    k = F.shape[1]
    nf = len(F)
    me.vertices.add(n)
    me.vertices.foreach_set("co", V.astype("f4").ravel())
    me.loops.add(nf * k)
    me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(nf, dtype="i4") * k)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(nf, bool))
    if attr is not None:
        for an, av in attr.items():
            a = me.attributes.new(an, "FLOAT", "POINT")
            a.data.foreach_set("value", np.asarray(av, "f4"))
    me.update(calc_edges=True)
    me.materials.append(mat)
    return me


def objm(name, me, col, loc=(0, 0, 0), rz=0, sc=1.0):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = (0, 0, rz)
    o.scale = (sc,) * 3 if np.isscalar(sc) else tuple(sc)
    return o


def arc(c, R, a0, a1, n, plane="xz"):
    t = np.radians(np.linspace(a0, a1, n))
    z = np.zeros(n)
    x = R * np.cos(t)
    y = R * np.sin(t)
    P = {"xz": np.c_[x, z, y], "xy": np.c_[x, y, z], "yz": np.c_[z, x, y]}[plane]
    return P + np.array(c)


def bez(P, n=16):
    """smooth catmull-rom through points"""
    P = np.array(P, float)
    if len(P) == 2:
        return np.linspace(P[0], P[1], 2)
    Q = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]
    out = []
    k = max(2, n // (len(P) - 1))
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, k, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(
            0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (-a + 3 * b - 3 * c + d) * t**3)
        )
    return np.concatenate(out + [P[-1:]])
