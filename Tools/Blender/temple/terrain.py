import numpy as np, math
from mathutils import Matrix
from lib import *
from mats import M

TH = math.radians(17.5)
U = np.array([math.cos(TH), math.sin(TH)])
V = np.array([-math.sin(TH), math.cos(TH)])
PLC = 5.74 * U - 12.35 * V  # platform centre
BAN = np.array([-10.6, 3.3])
KERB = np.array([(-5.4, 5.25), (-2.8, 5.85), (-0.1, 6.5), (0.25, 4.4), (0.55, 2.2)])
TERR = np.array([(3.15, 2.3), (6.3, 3.35), (9.4, 4.5)])
EDGE = np.r_[[(-9.0, 4.6)], KERB, TERR, [(13, 5.8), (40, 14)]]
# open hall in front of the big temple (temple local frame: origin N0, turned T2)
N0 = np.array([0.12, 14.2])
T2 = math.radians(16.5)
HALL = np.array(
    [(-3.6, 5.2), (-3.6, -7.7), (-0.8, -10.5), (5.8, -10.5), (8.6, -7.7), (8.6, -0.4), (7.3, -0.4), (-0.5, 5.2)]
)


def n_local(P):
    c, s = math.cos(T2), math.sin(T2)
    return (np.asarray(P, float) - N0) @ np.array([[c, -s], [s, c]])


def n_world(P):
    c, s = math.cos(T2), math.sin(T2)
    return np.asarray(P, float) @ np.array([[c, s], [-s, c]]) + N0


def hall_d(P):
    """rough signed distance to the hall floor and the temple behind it (negative inside)"""
    q = n_local(P)
    x, y = q[:, 0] - 2.5, q[:, 1]
    d = np.maximum(np.maximum(np.abs(x) - 6.1, -10.5 - y), y - 5.2)
    d = np.maximum(d, (np.abs(x) - y - 13.8) / math.sqrt(2))
    return np.minimum(d, np.maximum(np.abs(q[:, 0] - 3.55) - 4.1, np.abs(q[:, 1] - 5.5) - 6))


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def seg_sd(P, poly):
    """signed distance to open polyline (positive = left/north side) + segment index"""
    best = np.full(len(P), 1e9)
    sg = np.ones(len(P))
    ix = np.zeros(len(P), int)
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        d = b - a
        t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
        q = a + t[:, None] * d
        r = np.linalg.norm(P - q, axis=1)
        c = d[0] * (P[:, 1] - a[1]) - d[1] * (P[:, 0] - a[0])
        m = r < best - 1e-9
        best[m] = r[m]
        sg[m] = np.sign(c[m])
        ix[m] = i
    return best * sg, ix


def octa(hw=5.9, hd=5.05, c=3.3):
    return np.array(
        [
            (-hw + c, hd),
            (hw - c, hd),
            (hw, hd - c),
            (hw, -hd + c),
            (hw - c, -hd),
            (-hw + c, -hd),
            (-hw, -hd + c),
            (-hw, hd - c),
        ]
    )


def uv(P):
    return (P - PLC) @ np.stack([U, V], 1)


def octd(q, hw=5.9, hd=5.05, c=3.3):
    x, y = np.abs(q[:, 0]), np.abs(q[:, 1])
    return np.maximum(np.maximum(x - hw, y - hd), (x + y - (hw + hd - c)) / math.sqrt(2))


def zg(x, y):
    P = np.c_[np.ravel(x).astype(float), np.ravel(y).astype(float)]
    sd, ix = seg_sd(P, EDGE)
    soft = (ix == 5) | (ix == 0) | (ix >= 3)
    z = np.where(soft, 0.15 * ss(-0.9, 1.3, sd), 0.15 * ss(-0.01, 0.14, sd))
    z = (
        z
        + 0.055 * ss(2.6, 3.4, P[:, 0]) * ss(-0.01, 0.14, sd) * (1 - ss(9, 12, P[:, 0])) * (1 - ss(5, 8, sd))
        + 0.15 * ss(7, 14, P[:, 1])
    )
    r = np.linalg.norm(P - BAN, axis=1)
    z = z + 0.5 * np.exp(-((np.maximum(r - 1.2, 0) / 1.5) ** 2))
    q = uv(P)
    d = octd(q)
    z = z + 0.36 * (1 - ss(0.1, 2.3, d)) * (1 - 0.75 * np.exp(-(((q[:, 0] + 0.35) / 1.0) ** 2)) * (q[:, 1] > 4.5))
    z = z + 0.18 * ss(9, 24, np.linalg.norm(P, axis=1)) * (P[:, 1] < 9)
    z = z + 0.018 * np.sin(P[:, 0] * 1.7 + P[:, 1] * 0.6) * np.cos(P[:, 1] * 1.3 - P[:, 0] * 0.4)
    pl = np.linalg.norm(P - np.array([4.7, 1.6]), axis=1)
    z = np.where(pl < 1.0, 0.24, z)
    return z.reshape(np.shape(x)) if np.shape(x) else float(z[0])


PATH1 = np.array([(0.02, 3.7), (0.35, 1.0), (0.75, -2.4), (0.75, -6.0), (0.35, -9.6), (0.45, -13.4)])
PATH2 = np.array([(0.35, -3.0), (-1.6, -5.2), (-4.2, -8.5), (-6.6, -11.8)])
CEM = np.array([(1.2, -2.2), (0.4, -0.3), (-0.25, 1.6), (-0.55, 3.6), (-0.75, 6.0)])
ROAD = np.array(
    [
        (-26, -38),
        (-21, -29),
        (-15.5, -20.5),
        (-11.6, -13.5),
        (-11.3, -6),
        (-13.3, 0.5),
        (-16.0, 7.5),
        (-17.4, 14),
        (-17.6, 22),
        (-16.5, 32),
        (-14, 44),
    ]
)
GR = np.array(
    [
        (-9.5, 8.5, 4.6),
        (-6.5, 12.5, 5.2),
        (-9, 15.5, 5.0),
        (-4.8, 8.2, 2.6),
        (-3.6, 16, 3.0),
        (12.2, 7.6, 2.2),
        (10, 11.5, 3.2),
        (5, 13, 0.1),
        (14.5, 4.6, 2.6),
        (16.5, 0.8, 2.0),
    ]
)


def attrs(x, y):
    P = np.c_[x.ravel(), y.ravel()]
    g = np.zeros(len(P))
    for a, b, r in GR:
        g = np.maximum(g, 1 - ss(r * 0.45, r * 1.15, np.hypot(P[:, 0] - a, P[:, 1] - b)))
    sd, ix = seg_sd(P, EDGE)
    g = g * np.where(P[:, 0] < 0, ss(0, 0.6, sd), 1)
    q = uv(P)
    d = octd(q)
    g = np.maximum(g, 0.62 * (1 - ss(0.9, 2.0, d)) * (1 - np.exp(-(((q[:, 0] + 0.35) / 1.2) ** 2)) * (q[:, 1] > 4.5)))
    g = np.maximum(g, 0.75 * (np.hypot(P[:, 0] - 4.7, P[:, 1] - 1.6) < 0.95))
    far = np.linalg.norm(P, axis=1)
    g = np.maximum(g, 0.8 * ss(24, 34, far))
    tone = 1 - ss(-3.5, 2.5, P[:, 0] + 0.25 * P[:, 1])
    sdc, _ = seg_sd(P, CEM)
    cem = (1 - ss(0.5, 0.72, np.abs(sdc))) * 0.0
    r = np.linalg.norm(P - BAN, axis=1)
    red = 0.75 * np.exp(-(((r - 1.9) / 0.9) ** 2))
    return dict(grass=g, tone=tone, cement=cem, redsoil=red)


def strip(P, w, n=60):
    P = bez(np.array(P, float), n)
    T = nrm(np.gradient(P, axis=0))
    N = np.c_[-T[:, 1], T[:, 0]]
    return P, T, N


def build(root):
    c = coll("01 Site & ground", root)

    def axis():
        a = np.arange(-12, 12.01, 0.1)
        o = [12.0]
        st = 0.12
        while o[-1] < 130:
            o.append(o[-1] + st)
            st = min(st * 1.07, 6)
        o = np.array(o[1:])
        return np.r_[-o[::-1], a, o]

    ax = axis()
    X, Y = np.meshgrid(ax, ax, indexing="ij")
    Z = zg(X, Y)
    n = len(ax)
    i = np.arange(n * n).reshape(n, n)
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    objm("Ground", raw_mesh("Ground", np.c_[X.ravel(), Y.ravel(), Z.ravel()], F, M["ground"], attrs(X, Y)), c)
    # brick paths : individually laid pavers
    for nm, PP, w in (("Brick path to temple", PATH1, 2.5), ("Brick path to gate", PATH2, 1.55)):
        r = np.random.default_rng(4)
        P, T, N = strip(PP, w, 400)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        vs = []
        fs = []
        rd = []
        k = 0
        bl, bw = 0.235, 0.118
        for j in range(int(s[-1] / bw)):
            for q in range(-int(w / bl / 2) - 1, int(w / bl / 2) + 2):
                o = (q + 0.5 * (j % 2)) * bl
                if abs(o) > w / 2:
                    continue
                if r.random() < 0.03:
                    continue
                t = (j + 0.5) * bw
                p = np.array([np.interp(t, s, P[:, a]) for a in (0, 1)])
                d = np.array([np.interp(t, s, T[:, a]) for a in (0, 1)])
                m = np.array([-d[1], d[0]])
                p = p + m * o + r.normal(size=2) * 0.003
                h = zg(p[0], p[1]) + 0.024 + r.normal() * 0.003
                L = bl / 2 - 0.003
                W = bw / 2 - 0.0025
                a = r.normal() * 0.02
                m2 = m * math.cos(a) + d * math.sin(a)
                d2 = d * math.cos(a) - m * math.sin(a)
                tl = r.normal(size=2) * 0.006
                cs = [p - m2 * L - d2 * W, p + m2 * L - d2 * W, p + m2 * L + d2 * W, p - m2 * L + d2 * W]
                for zz in (-0.05, 0.0):
                    for u, cc in enumerate(cs):
                        vs.append(
                            (*cc, h + zz + (tl[0] * (1 if u in (1, 2) else -1) * L + tl[1] * (1 if u > 1 else -1) * W))
                        )
                e = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
                fs += [[x + k for x in f] for f in e]
                k += 8
                rd += [r.random()] * 8
        F = np.array(fs)[:, ::-1]
        o = objm(nm, raw_mesh(nm, np.array(vs), F, M["paver"], dict(rnd=rd), False), c)
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = 0.004
        b.segments = 1
    # raised edge of the path, road, kerbs
    b = MB()
    P, T, N = strip(ROAD, 3, 160)
    Vv = []
    for o in np.linspace(-1.35, 1.35, 5):
        Q = P + N * o
        Vv.append(np.c_[Q, zg(Q[:, 0], Q[:, 1]) + 0.05])
    Vv = np.stack(Vv, 1).reshape(-1, 3)
    b.grid(Vv, len(P), 5, M["road"])
    for sd in (-1.35, 1.35):
        Q = P + N * sd
        z = zg(Q[:, 0], Q[:, 1])
        b.grid(np.stack([np.c_[Q, z + 0.05], np.c_[Q, z - 0.1]], 1).reshape(-1, 3), len(P), 2, M["road"], flip=sd > 0)
    b.obj("Concrete road", c)
    b = MB()

    def beam(P, w, z0, z1, m, sink=0):
        for a, d in zip(P[:-1], P[1:]):
            L = np.linalg.norm(d - a)
            k = max(1, int(L / 0.9))
            for i in range(k):
                p = a + (d - a) * (i + 0.5) / k
                b.box(
                    (
                        p[0],
                        p[1],
                        (z0 + z1) / 2
                        + rng.normal() * 0.006
                        - (sink * max(0, i + 2 - k) / 2 if d is not None and np.allclose(a, P[-2]) else 0),
                    ),
                    (L / k + 0.01, w, z1 - z0),
                    m,
                    math.atan2(d[1] - a[1], d[0] - a[0]) + rng.normal() * 0.006,
                )

    nor = lambda P, o: P + o * np.array([[-(P[-1] - P[0])[1], (P[-1] - P[0])[0]]]) / np.linalg.norm(P[-1] - P[0])
    beam(nor(np.array([KERB[0], KERB[1], (-2.05, 6.0)]), 0.07), 0.16, -0.1, 0.175, M["kerbm"])
    for sd in (-1, 1):  # low edging along the new paved way
        Q, T, N = strip(PATH1, 3, 44)
        E_ = Q + N * sd * 1.32
        for a, d in zip(E_[:-1], E_[1:]):
            p = (a + d) / 2
            if hall_d(p[None])[0] < 0.75:
                continue
            b.box(
                (p[0], p[1], zg(*p) - 0.02),
                (np.linalg.norm(d - a) + 0.01, 0.10, 0.16),
                M["kerbm"],
                math.atan2(d[1] - a[1], d[0] - a[0]),
            )
    b.obj("Kerbs & terrace edge", c, bevel=0.02)
    # tree planter ring
    b = MB()
    k = 30
    t = np.arange(k) / k * 2 * np.pi
    ri, ro = 0.93, 1.09
    pr = [(ri, 0.2), (ri, 0.27), (ro, 0.265), (ro + 0.02, -0.1)]
    VV = np.concatenate(
        [
            np.c_[
                4.7 + r * np.cos(t) * (1 + 0.012 * np.sin(5 * t)),
                1.6 + r * np.sin(t) * (1 + 0.012 * np.cos(4 * t)),
                np.full(k, z),
            ]
            for r, z in pr
        ]
    )
    b.add(
        VV,
        [
            (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)[::-1]
            for j in range(3)
            for i in range(k)
        ],
        M["kerbm"],
    )
    b.obj("Tree planter ring", c, bevel=0.025)
    # stone posts
    b = MB()
    r = np.random.default_rng(3)
    for p in [
        (-3.44, -17.8),
        (-3.9, -15.9),
        (-4.6, -13.7),
        (-5.4, -11.1),
        (-6.0, -8.5),
        (-6.45, -6.2),
        (-11.6, 7.1),
        (-12.3, 9.3),
        (-12.9, 11.5),
    ]:
        z = zg(*p)
        h = r.uniform(0.62, 0.72) if p[1] < 0 else 0.5
        b.frame(
            rotz(r.uniform(-0.3, 0.3))
            @ np.array(Matrix.Rotation(r.normal() * 0.07, 3, "X") @ Matrix.Rotation(r.normal() * 0.07, 3, "Y")),
            (p[0], p[1], z),
        )
        b.box((0, 0, h / 2 - 0.08), (0.15, 0.13, h + 0.16), M["stone_post"], taper=0.86)
    b.obj("Stone posts", c, bevel=0.022)
    # boundary wall with piers
    b = MB()

    def wall(P, h, m, pier=3.0, w=0.16, ph=0.12, cop=True):
        P = np.array(P, float)
        for a, d in zip(P[:-1], P[1:]):
            L = np.linalg.norm(d - a)
            an = math.atan2(d[1] - a[1], d[0] - a[0])
            k = max(1, round(L / pier))
            for i in range(k):
                p = a + (d - a) * (i + 0.5) / k
                z = zg(*p)
                b.box((p[0], p[1], z + h / 2 - 0.15), (L / k + 0.01, w, h + 0.3), m, an)
                if cop:
                    b.box((p[0], p[1], z + h + 0.03), (L / k + 0.02, w + 0.08, 0.06), m, an)
                q = a + (d - a) * i / k
                b.box((q[0], q[1], zg(*q) + (h + ph) / 2 - 0.15), (0.28, 0.28, h + ph + 0.3), m, an)
                b.box((q[0], q[1], zg(*q) + h + ph + 0.02), (0.36, 0.36, 0.07), m, an)

    wall([(15.5, 13.5), (17.6, 6), (19.9, -1), (21.9, -9), (23.0, -18), (22.0, -31)], 1.42, M["wall_old"])
    wall([(22.0, -31), (10, -30.5), (3.2, -29.3), (-4.6, -27.6)], 1.45, M["wall_old"])
    wall([(-4.6, -27.6), (-8.6, -26.6)], 1.5, M["wall_white"], pier=4)
    wall([(-15.6, -28.5), (-19.5, -30.8)], 1.45, M["wall_white"], pier=2.2)
    wall(
        [
            (-21.5, -25.5),
            (-15.9, -15.6),
            (-16.2, -11.5),
            (-16.0, -4),
            (-17.6, 2.5),
            (-19.6, 9),
            (-20.4, 17),
            (-20.2, 30),
            (-17.5, 46),
        ],
        1.4,
        M["wall_old"],
    )
    wall([(-34, -39), (-24, -41.5), (-12, -37)], 1.6, M["wall_brickish"], pier=2.5)
    for p in [(-8.9, -26.5), (-13.0, -27.6), (-21.8, -25.8)]:
        z = zg(*p)
        b.box((*p, z + 0.95), (0.62, 0.62, 2.1), M["stone_post"], 0.25)
        b.box((*p, z + 2.05), (0.85, 0.85, 0.12), M["wall_old"], 0.25)
    p = (-7.2, -26.85)
    z = zg(*p)
    b.frame(rotz(math.atan2(1, -4)), (*p, z + 0.8))
    b.lathe([(0.36, -0.0), (0.36, 0.05)], M["orange"], 24, (0, -0.1, 0), axis="y")
    b.frame()
    b.obj("Boundary walls & gate", c, bevel=0.012)
    # sand heaps + rubble by the gate
    b = MB()
    r = np.random.default_rng(6)
    for x, y, R, h in [
        (-8.6, -20.5, 1.7, 0.55),
        (-6.6, -19.0, 1.3, 0.35),
        (-11.4, -24.5, 1.6, 0.6),
        (-12.8, -24.0, 0.9, 0.3),
    ]:
        g = np.linspace(-1, 1, 25)
        A, B = np.meshgrid(g, g, indexing="ij")
        q = np.sqrt(A**2 + B**2)
        H = h * np.clip(1 - q, 0, 1) ** 0.9 + 0.03 * np.sin(A * 9 + x) * np.cos(B * 8) * (q < 0.9) - 0.06 * (q > 0.95)
        b.grid(
            np.c_[(x + A * R).ravel(), (y + B * R * 0.8).ravel(), (zg(x + A * R, y + B * R * 0.8) + H).ravel()],
            25,
            25,
            M["clay" if h > 0.5 else "kerbm"],
        )
    for i in range(46):
        p = np.array([-14.2, -24.6]) + r.normal(size=2) * [0.8, 0.4]
        b.box(
            (*p, zg(*p) + 0.07 + r.random() * 0.16),
            r.uniform(0.08, 0.34, 3) * [1, 1, 0.6],
            [M["wall_brickish"], M["cement"], M["blk"], M["wall_white"]][i % 4],
            r.random() * 3,
        )
    b.obj("Sand heaps & rubble", c)
    # houses beyond the gate
    b = MB()

    def house(x, y, w, d, h, rz, m, roof=None, win=2):
        z = zg(x, y)
        b.frame(rotz(rz), (x, y, z))
        b.box((0, 0, h / 2), (w, d, h), m)
        if roof:
            q = 0.4
            Vr = np.array(
                [
                    (-w / 2 - q, -d / 2 - q, h),
                    (w / 2 + q, -d / 2 - q, h),
                    (w / 2 + q, d / 2 + q, h),
                    (-w / 2 - q, d / 2 + q, h),
                    (-w / 2 - q, 0, h + 1.5),
                    (w / 2 + q, 0, h + 1.5),
                ]
            )
            b.add(Vr, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], roof)
        else:
            b.box((0, 0, h + 0.1), (w + 0.5, d + 0.5, 0.16), M["cement"])
            b.box((0, d / 2 - 0.05, h + 0.5), (w, 0.12, 0.8), m)
        for i in range(win):
            for f in range(max(1, int(h // 3))):
                xx = (i + 0.5) / win * w - w / 2
                b.box((xx, d / 2 + 0.02, 1.7 + f * 3), (1.0, 0.1, 1.2), M["void"])
                b.box((xx, d / 2 + 0.06, 2.4 + f * 3), (1.3, 0.35, 0.08), M["cement"])
        b.frame()

    house(-19, -50, 8, 7, 6.2, -0.35, M["wall_white"])
    house(-27.5, -47, 8, 6, 3.4, -0.5, M["wall_white"], M["tin"], 3)
    house(-36, -42, 7, 6, 5.8, -0.8, M["peach"])
    house(-12, -52, 5, 5, 4.5, -0.2, M["peach_dark"])
    house(-42, -33, 7, 7, 3.4, -1.0, M["wall_white"], M["tin"])
    b.frame(rotz(-0.6), (-31.5, -38, 0))
    b.box((0, 0.3, 4.3), (2.6, 0.08, 0.9), M["sign_white"])
    b.box((0.8, 0.35, 4.3), (1.3, 0.08, 0.86), M["moto_red"])
    b.frame()
    b.frame(rotz(-0.55), (-18.7, -32.0, zg(-18.7, -32.0)))
    b.tube([(0, 0, 0), (0, 0, 3)], 0.03, M["iron"])
    b.box((0, 0.04, 2.8), (0.75, 0.04, 0.85), M["tin"])
    b.frame()
    b.obj("Village houses beyond gate", c, bevel=0.02)
