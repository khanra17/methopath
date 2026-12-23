import bpy, numpy as np, math
from lib import *
from mats import M
from terrain import *


def scatter_group():
    g = bpy.data.node_groups.get("ScatterPoints")
    if g:
        return g
    g = bpy.data.node_groups.new("ScatterPoints", "GeometryNodeTree")
    I = g.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Collection", in_out="INPUT", socket_type="NodeSocketCollection")
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = g.nodes
    a = N.new("NodeGroupInput")
    z = N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo")
    ip = N.new("GeometryNodeInstanceOnPoints")
    at = []
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    ip.inputs["Pick Instance"].default_value = True
    for nm, t in (("idx", "INT"), ("rot", "FLOAT_VECTOR"), ("scl", "FLOAT")):
        n = N.new("GeometryNodeInputNamedAttribute")
        n.data_type = t
        n.inputs[0].default_value = nm
        at.append(n)
    L = g.links.new
    L(a.outputs[0], ip.inputs["Points"])
    L(a.outputs[1], ci.inputs[0])
    L(ci.outputs[0], ip.inputs["Instance"])
    L(at[0].outputs[0], ip.inputs["Instance Index"])
    L(at[1].outputs[0], ip.inputs["Rotation"])
    L(at[2].outputs[0], ip.inputs["Scale"])
    L(ip.outputs[0], z.inputs[0])
    for i, n in enumerate((a, ci, *at, ip, z)):
        n.location = (i * 200, 0)
    return g


def scatter(name, col, src, P, rot, scl, idx):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, "f4").ravel())
    a = me.attributes.new("idx", "INT", "POINT")
    a.data.foreach_set("value", np.asarray(idx, "i4"))
    a = me.attributes.new("rot", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.asarray(rot, "f4").ravel())
    a = me.attributes.new("scl", "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(scl, "f4"))
    me.update()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    m = o.modifiers.new("Scatter", "NODES")
    g = scatter_group()
    m.node_group = g
    sid = [s.identifier for s in g.interface.items_tree if s.name == "Collection"][0]
    getattr(m.properties.inputs, sid).value = src
    return o


def sandal(b, m, o, a, z, r):
    k = 20
    t = np.arange(k) / k * 2 * np.pi
    x = 0.128 * np.cos(t)
    y = (0.043 + 0.010 * np.cos(t)) * np.sin(t)
    b.frame(rotz(a), (*o, z))
    b.prism(np.c_[x, y], 0.0, 0.018, m)
    b.tube(
        bez(
            [(0.02, -0.045, 0.012), (0.045, -0.03, 0.05), (0.055, 0, 0.058), (0.045, 0.03, 0.05), (0.02, 0.045, 0.012)],
            12,
        ),
        0.010,
        m,
        6,
        flat=1.8,
    )
    b.tube(bez([(0.055, 0, 0.055), (0.085, 0, 0.02)], 4), 0.006, m, 5)
    b.frame()


def build(root):
    c = coll("07 Details", root)
    lib = coll("_Library (instanced sources)", root)
    r = np.random.default_rng(12)
    # a few pairs of sandals left beside the hall steps
    b = MB()
    for k, (x, y, a) in enumerate(((-3.15, -9.45, 0.7), (-2.85, -9.78, 0.9), (-3.42, -9.05, 0.4))):
        p = n_world(np.array([[x - 0.55, y - 0.35]]))[0]
        d = np.array([-math.sin(a), math.cos(a)]) * 0.065
        for q in (-1, 1):
            w = p + d * q + r.normal(size=2) * 0.012
            sandal(b, M[f"shoe{k}"], w, a + r.normal() * 0.12, zg(*w) + 0.03, r)
    b.obj("Sandals at the hall steps", c)
    # source meshes
    sL = coll("src_dry_leaves", lib)
    for i in range(5):
        n = 7
        V = []
        w = [0, 0.24, 0.33, 0.34, 0.27, 0.14, 0]
        cu = r.uniform(0.05, 0.3)
        tw = r.uniform(-0.25, 0.25)
        for j in range(n):
            u = j / (n - 1)
            for q in (-1, -0.5, 0, 0.5, 1):
                y = q * w[j] * 0.62
                V.append(
                    (u - 0.5, y, cu * (q * q) * w[j] * 1.4 + cu * 0.6 * (2 * u - 1) ** 2 + tw * y * (u - 0.5) + 0.012)
                )
        F = np.array(
            [
                (j * 5 + i_, (j + 1) * 5 + i_, (j + 1) * 5 + i_ + 1, j * 5 + i_ + 1)
                for j in range(n - 1)
                for i_ in range(4)
            ]
        )
        objm(
            f"dry_leaf_{i}",
            raw_mesh(f"dry_leaf_{i}", np.array(V) * 0.15, F, M["leaf_dry"], dict(rnd=np.full(len(V), (i + 0.5) / 5))),
            sL,
        )
    sP = coll("src_pebbles", lib)
    for i in range(3):
        b = MB()
        b.ell((0, 0, 0.2), (0.5, 0.38, 0.3), M["clay" if i == 0 else "cement"], 8, 5)
        b.v[0] = b.v[0] + r.normal(size=b.v[0].shape) * 0.045
        b.obj(f"pebble_{i}", sP)
    sG = coll("src_grass", lib)
    for i in range(4):
        V = []
        F = []
        R = []
        n = 0
        for q in range(30):
            a = r.random() * 6.28
            h = r.uniform(0.04, 0.13) * (1.25 if i == 3 else 1)
            p = r.normal(size=2) * 0.06
            l = r.uniform(0.3, 1.1) * h
            w = 0.0032
            d = np.array([math.cos(a), math.sin(a)])
            s = np.array([-d[1], d[0]]) * w
            for u, ww in ((0, 1), (0.5, 0.8)):
                V += [(*(p + d * l * u * u - s * ww), h * u), (*(p + d * l * u * u + s * ww), h * u)]
            V.append((*(p + d * l), h * (1 - 0.25 * l / h)))
            F += [(n, n + 1, n + 3), (n, n + 3, n + 2), (n + 2, n + 3, n + 4)]
            R += [r.random()] * 5
            n += 5
        objm(f"grass_{i}", raw_mesh(f"grass_{i}", np.array(V), np.array(F), M["grassm"], dict(rnd=R), False), sG)
    # dry leaf litter: denser under the canopies and against edges
    n = 2600
    P = np.r_[
        np.c_[r.normal(-1.5, 4.2, n // 2), r.normal(-0.3, 4.6, n // 2)],
        np.c_[r.normal(3, 5.5, n // 4), r.normal(3, 5.5, n // 4)],
        np.c_[r.uniform(-15, 18, n // 4), r.uniform(-20, 20, n // 4)],
    ]
    q = uv(P)
    keep = (octd(q) > 0.1) & (np.hypot(*(P - BAN).T) > 1.7) & (np.linalg.norm(P, axis=1) > 0.35)
    P = P[keep]
    P = P[hall_d(P) > 0.15]
    n = len(P)
    z = zg(P[:, 0], P[:, 1])
    z = np.where(np.abs(seg_sd(P, PATH1)[0]) < 1.25, z + 0.03, z)
    sc = r.uniform(0.3, 0.78, n) * np.where(r.random(n) < 0.08, 1.4, 1)
    scatter(
        "Dry leaf litter",
        c,
        sL,
        np.c_[P, z],
        np.c_[r.normal(0, 0.22, n) + (r.random(n) < 0.3) * 3.14, r.normal(0, 0.22, n), r.random(n) * 6.28],
        sc,
        r.integers(0, 5, n),
    )
    n = 5200
    P = np.r_[r.normal(0, 5, (n * 2 // 3, 2)), r.uniform(-16, 16, (n // 3, 2))]
    q = uv(P)
    P = P[
        (octd(q) > 0.05) & (np.linalg.norm(P, axis=1) > 0.3) & (hall_d(P) > 0.1) & (np.abs(seg_sd(P, PATH1)[0]) > 1.3)
    ]
    n = len(P)
    scatter(
        "Pebbles",
        c,
        sP,
        np.c_[P, zg(P[:, 0], P[:, 1])],
        np.c_[r.normal(0, 0.3, n), r.normal(0, 0.3, n), r.random(n) * 6.28],
        r.lognormal(-3.9, 0.45, n),
        r.integers(0, 3, n),
    )
    # grass
    n = 150000
    P = np.c_[r.uniform(-17, 18, n), r.uniform(-19, 20, n)]
    g = attrs(P[:, 0], P[:, 1])["grass"]
    cl = 0.5 + 0.5 * np.sin(P[:, 0] * 2.3 + 1.3 * np.sin(P[:, 1] * 1.7)) * np.sin(
        P[:, 1] * 2.1 + 1.1 * np.sin(P[:, 0] * 1.4)
    )
    q = uv(P)
    sd, _ = seg_sd(P, ROAD)
    k = (
        (r.random(n) < g * (0.10 + 0.5 * cl))
        & (octd(q) > 0.12)
        & (np.abs(sd) > 1.4)
        & (np.linalg.norm(P, axis=1) > 2)
        & (hall_d(P) > 0.1)
        & (np.abs(seg_sd(P, PATH1)[0]) > 1.34)
    )
    rel = (P - N0_) @ np.array([[math.cos(0.288), -math.sin(0.288)], [math.sin(0.288), math.cos(0.288)]])
    k &= ~((rel[:, 0] > -1) & (rel[:, 0] < 8) & (rel[:, 1] > -1.6) & (rel[:, 1] < 12))
    k &= ~((np.abs(P[:, 0] + 7.05) < 2.3) & (np.abs(P[:, 1] - 19.9) < 2.2))
    P = P[k]
    n = len(P)
    print("grass tufts", n)
    scatter(
        "Grass tufts",
        c,
        sG,
        np.c_[P, zg(P[:, 0], P[:, 1])],
        np.c_[r.normal(0, 0.1, n), r.normal(0, 0.1, n), r.random(n) * 6.28],
        r.uniform(0.6, 1.5, n),
        r.integers(0, 4, n),
    )
    n = 26000
    a = r.random(n) * 6.28
    d = r.uniform(24, 60, n)
    P = np.c_[d * np.cos(a), d * np.sin(a)]
    sd, _ = seg_sd(P, ROAD)
    P = P[(np.abs(sd) > 1.6) & ~((P[:, 1] < -24) & (P[:, 0] < -8) & (P[:, 0] > -30))]
    n = len(P)
    scatter(
        "Outer undergrowth",
        c,
        sG,
        np.c_[P, zg(P[:, 0], P[:, 1])],
        np.c_[np.zeros((n, 2)), r.random(n) * 6.28],
        r.uniform(2.5, 6, n),
        r.integers(0, 4, n),
    )
    # lamp post near the temple, thin wire
    b = MB()
    p = np.array([5.6, -16.6])
    z = zg(*p)
    b.tube([(*p, z), (*p, z + 4.7)], 0.035, M["iron"], 8)
    b.tube(
        bez([(*p, z + 4.6), (p[0] - 0.2, p[1] + 0.3, z + 4.85), (p[0] - 0.35, p[1] + 0.6, z + 4.8)], 8),
        0.02,
        M["iron"],
        6,
    )
    b.ell((p[0] - 0.4, p[1] + 0.7, z + 4.76), (0.12, 0.2, 0.05), M["white_pl"], 12, 8)
    q0 = np.array([9.0, 17.5, 6.4])
    q1 = np.array([20, 20.0, 7.5])
    t = np.linspace(0, 1, 20)[:, None]
    w = q0 * (1 - t) + q1 * t
    w[:, 2] -= 0.7 * 4 * (t * (1 - t))[:, 0]
    b.tube(w, 0.012, M["blk"], 4)
    b.obj("Lamp post & wire", c)
    # thin smoke over the incense tray
    V = np.array([-math.sin(TH), math.cos(TH)])
    b = MB()
    q = PLC - 6.95 * U + 2.4 * V
    b.box((0, 0, 0.7), (1.2, 2.0, 1.4), M["smoke"])
    b.obj("Incense smoke", c, (*q, zg(*q) + 0.9), TH)


N0_ = np.array([0.12, 14.2])
