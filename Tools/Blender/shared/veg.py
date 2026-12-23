"""Trees, palms, grass, fallen leaves and pebbles of the temple yard; the home lanes use the same plants."""

import bpy, math, numpy as np
import paths
from lib import *
from mats import M
from terrain import *


def tree_mesh(n, lm, bm):
    d = np.load(paths.TREES + n + ".npz")
    a = raw_mesh("wood_" + n, d["V"], d["F"], M[bm])
    l = raw_mesh("leaves_" + n, d["LV"], d["LF"], M[lm], dict(rnd=d["LR"]))
    return a, l


def put(c, me, name, p, rz=0, s=1.0, z=None):
    z = zg(p[0], p[1]) if z is None else z
    o = objm(name + " trunk", me[0], c, (p[0], p[1], z), rz, s)
    l = objm(name + " leaves", me[1], c)
    l.parent = o
    return o


def palm(seed, h, lean, nf=20, L=3.6, lw=0.017, nh=(0, 0.5)):
    r = np.random.default_rng(seed)
    b = MB()
    P = bez([(0, 0, -0.2), (lean * 0.10, 0, h * 0.3), (lean * 0.4, 0, h * 0.65), (lean, 0, h)], 36)
    rad = np.interp(np.linspace(0, 1, len(P)), [0, 0.06, 1], [0.24, 0.155, 0.10]) * (1 + 0.05 * (np.arange(len(P)) % 2))
    b.tube(P, rad, M["bark_palm"], 14)
    top = P[-1]
    V = []
    F = []
    R = []
    n = 0
    for i in range(nf):
        a = i * 2.399 + r.normal() * 0.15
        e = math.radians(np.interp(i / nf, [0, 0.35, 0.75, 1], [74, 38, 2, -46]) + r.normal() * 6)
        l = L * r.uniform(0.85, 1.08)
        k = 26
        d = np.array([math.cos(a), math.sin(a), 0])
        s = np.array([-d[1], d[0], 0])
        pts = []
        ang = e
        p = top.copy() + [0, 0, 0.05]
        for j in range(k):
            pts.append(p.copy())
            p = p + (d * math.cos(ang) + np.array([0, 0, math.sin(ang)])) * l / k
            ang -= 0.040 + 0.085 * (j / k)
        pts = np.array(pts)
        b.tube(pts, np.linspace(0.028, 0.006, k), M["leaf_palm"], 4)
        rn = r.random() * 0.6 + (0.4 if i > nf * 0.75 else 0)
        for j in range(3, k):
            u = j / k
            ll = 0.62 * math.sin(math.pi * min(1, u * 0.92 + 0.12)) ** 0.7 + 0.10
            t = nrm(pts[min(j + 1, k - 1)] - pts[j - 1])
            up = np.cross(s, t)
            for q in (-1, 1):
                for h_ in nh:
                    o = pts[j] + t * l / k * h_
                    dd = nrm(s * q + t * 0.75 + up * 0.15 + r.normal(size=3) * 0.05)
                    dr = np.array([0, 0, -1.0])
                    w = t * lw
                    m = o + dd * ll * 0.52 + dr * ll * 0.16
                    e_ = o + dd * ll * 0.80 + dr * ll * 0.58
                    V += [o - w, o + w, m - w * 0.9, m + w * 0.9, e_]
                    F += [(n, n + 1, n + 3), (n, n + 3, n + 2), (n + 2, n + 3, n + 4)]
                    R += [rn] * 5
                    n += 5
    for i in range(9):
        a = i * 0.7
        b.ell(
            top + np.array([0.2 * math.cos(a), 0.2 * math.sin(a), -0.22 - 0.1 * (i % 3)]),
            (0.10, 0.10, 0.125),
            M["leaf_mid"],
            10,
            7,
        )
    me = b.obj("tmp", bpy.context.scene.collection)
    w = me.data
    bpy.data.objects.remove(me)
    return w, raw_mesh("fronds", np.array(V), np.array(F), M["leaf_palm"], dict(rnd=R), False)


def banyan_trunk(c):
    r = np.random.default_rng(17)
    b = MB()
    m = M["bark_banyan"]
    z0 = zg(BAN[0] + 1.7, BAN[1] - 0.6) - 0.5
    H = 7.0
    k = 80
    t = np.arange(k) / k * 2 * np.pi
    V = []
    zs = np.linspace(0, H + 0.6, 34)
    fl = [(r.integers(5, 26), r.random() * 6.28, r.uniform(0.3, 1)) for _ in range(7)]
    for z in zs:
        s = 1.0 + 0.34 * math.exp(-z / 0.55) - 0.10 * math.sin(min(z / H, 1) * math.pi) - 0.22 * ss(H - 1.2, H + 0.6, z)
        w = sum(a * np.sin(f * t + p + z * 0.18 * math.sin(p * 3)) for f, p, a in fl) / 3
        q = s * (1 + 0.085 * w)
        V.append(np.c_[1.42 * q * np.cos(t), 1.40 * q * np.sin(t), np.full(k, z)])
    b.grid(np.concatenate([np.r_[v, v[:1]] for v in V]), len(zs), k + 1, m)
    for i in range(120):  # aerial roots fused into a fluted column
        a = r.random() * 2 * math.pi
        h = r.uniform(3.2, H + 2.6)
        s = r.uniform(0.045, 0.15) * (1.7 if r.random() < 0.2 else 1)
        n = 9
        P = []
        wob = r.normal(size=(n, 2)) * 0.05
        tw = r.normal() * 0.22
        for j in range(n):
            u = j / (n - 1)
            z = h * (1 - u)
            f = (
                1.07
                + 0.42 * math.exp(-z / 0.5)
                - 0.10 * math.sin(min(z / H, 1) * math.pi)
                - 0.20 * ss(H - 1.2, H + 0.6, z)
                + r.uniform(-0.01, 0.05)
            )
            aa = a + tw * (1 - u) + wob[j, 0]
            P.append((1.42 * f * math.cos(aa), 1.40 * f * math.sin(aa), z))
        Q = bez(P, 40)
        b.tube(Q, np.linspace(s * 0.7, s * 1.25, len(Q)) * (1 + 0.12 * np.sin(np.arange(len(Q)) * 0.8 + i)), m, 8)
    for i in range(26):  # stems rising out of the column into the crown
        a = r.random() * 6.28
        R = r.uniform(0.5, 1.25)
        a2 = a + r.normal() * 0.3
        P = [
            (R * math.cos(a), R * math.sin(a), 4.6),
            (R * 1.05 * math.cos(a), R * 1.05 * math.sin(a), 6.8),
            (R * 1.5 * math.cos(a2), R * 1.5 * math.sin(a2), 9.2),
            (R * 2.3 * math.cos(a2), R * 2.3 * math.sin(a2), 11.6),
        ]
        Q = bez(P, 24)
        b.tube(Q, np.linspace(r.uniform(0.12, 0.24), 0.035, len(Q)), m, 8)
    for i in range(18):  # spreading surface roots
        a = i / 18 * 2 * math.pi + r.normal() * 0.12
        L = r.uniform(0.9, 2.3)
        P = []
        for u in np.linspace(0, 1, 7):
            aa = a + 0.35 * math.sin(u * 3 + i) * u
            R = 1.35 + L * u
            x, y = 1.1 * R * math.cos(aa), R * math.sin(aa)
            P.append((x, y, zg(BAN[0] + x, BAN[1] + y) - z0 + 0.05 - 0.11 * u))
        Q = bez(P, 20)
        b.tube(Q, np.linspace(0.15, 0.03, len(Q)), m, 8)
    for i in range(34):  # hanging thin aerial roots
        a = r.random() * 6.28
        R = r.uniform(1.0, 2.4)
        L = r.uniform(0.8, 3.0)
        z = r.uniform(4.6, 7.6)
        x, y = R * math.cos(a), R * math.sin(a)
        b.tube(
            bez(
                [
                    (x, y, z),
                    (x + r.normal() * 0.08, y + r.normal() * 0.08, z - L * 0.5),
                    (x + r.normal() * 0.12, y + r.normal() * 0.12, z - L),
                ],
                8,
            ),
            r.uniform(0.006, 0.018),
            m,
            5,
        )
    b.obj("Banyan fluted trunk", c, (BAN[0], BAN[1], z0))
    return z0


def surface_roots(c, p, m, n=15, R0=0.2, L=(1.0, 2.6), seed=2, name="Surface roots"):
    r = np.random.default_rng(seed)
    b = MB()

    def root(a, x, y, l, rad, dep=0):
        P = []
        k = 9
        w = r.random() * 6
        for j in range(k):
            u = j / (k - 1)
            P.append(
                (
                    x,
                    y,
                    zg(p[0] + x, p[1] + y)
                    - zg(*p)
                    + rad * (1.1 - 1.5 * u)
                    - 0.004
                    + (0.16 * (1 - u * 7) if (u < 0.13 and dep == 0) else 0),
                )
            )
            a += 0.30 * math.sin(j * 1.3 + w) + r.normal() * 0.12
            x += math.cos(a) * l / k
            y += math.sin(a) * l / k
            if dep < 2 and j in (3, 5) and r.random() < 0.75:
                root(a + r.choice([-1, 1]) * 0.6, x, y, l * 0.5, rad * 0.6, dep + 1)
        Q = bez(P, 30)
        b.tube(Q, np.linspace(rad, rad * 0.22, len(Q)), M[m], 7)

    for i in range(n):
        a = i / n * 2 * math.pi + r.normal() * 0.15
        root(a, R0 * math.cos(a), R0 * math.sin(a), r.uniform(*L), r.uniform(0.035, 0.075))
    b.obj(name, c, (p[0], p[1], zg(*p)))


def build(root):
    c = coll("08 Hero trees", root)
    p = (-6.5, -2.85)
    put(c, tree_mesh("near", "leaf_near", "bark_near"), "Tree over the viewer", p)
    surface_roots(c, p, "bark_near", 17, 0.22, (1.0, 2.4), name="Surface roots")
    put(c, tree_mesh("right", "leaf_right", "bark_right"), "Planter tree", (4.7, 1.6), z=0.24)
    z = banyan_trunk(c)
    put(c, tree_mesh("banyan", "leaf_banyan", "bark_banyan"), "Banyan", BAN, z=z + 0.1)
    put(c, tree_mesh("lean", "leaf_mid", "bark_right"), "Leaning tree", (15.6, -1.75))
    put(c, tree_mesh("round", "leaf_round", "bark_near"), "Round tree", (-12.2, 13.3))
    put(c, tree_mesh("shrub", "leaf_mid", "bark_shrub"), "Bare shrub", (-6.55, -1.42))
    c = coll("09 Palms", root)
    p1 = palm(1, 10.2, 0.9)
    p2 = palm(5, 13.0, -1.2)
    o = [
        (p1, (8.3, -17.2), 2.6, 1.0),
        (p2, (26.5, -14), 1, 0.98),
        (p2, (-19.6, 12.8), 2, 0.92),
        (p1, (-22.5, 17.5), 0.6, 1.05),
        (p2, (28, -18), 4, 0.95),
        (p1, (30, -9), 3.3, 1.15),
        (p1, (12.6, -24), 5, 1.02),
        (p2, (24.5, -21), 1.2, 1.05),
        (p1, (20.5, 12.5), 0.4, 1.1),
        (p2, (-24, 6), 3.1, 0.95),
        (p1, (-7.5, -34), 2.2, 1.05),
        (p2, (17, -29), 4.4, 1.1),
    ]
    for i, (m, p, a, s) in enumerate(o):
        put(c, m, f"Palm {i+1}", p, a, s)
    pa = palm(9, 5.2, 0.2, 11, 1.7)
    put(c, pa, "Areca palm", (-15.3, 22.0), 1, 1.0)
    put(c, pa, "Areca palm 2", (-17.8, 20.4), 2, 1.1)
    c = coll("10 Surrounding trees", root)
    r = np.random.default_rng(31)
    A, Bm, C, TA, TB, BU = [
        tree_mesh(n, l, "bark_bg")
        for n, l in (
            ("bgA", "leaf_dark"),
            ("bgB", "leaf_mid"),
            ("bgC", "leaf_dark"),
            ("teakA", "leaf_teak"),
            ("teakB", "leaf_teak"),
            ("bush", "leaf_mid"),
        )
    ]
    # traced / plausible positions, clockwise from the hut
    L = [
        (TA, -11.5, 25, 1.0),
        (TB, -8.3, 24.6, 1.05),
        (TA, -5.0, 25.8, 1.05),
        (TB, -2.6, 27.5, 1.0),
        (TA, -13.5, 30, 1.1),
        (TA, 0.5, 32, 1.0),
        (TB, 4.5, 32.5, 0.95),
        (TB, -7, 31, 1.2),
        (TA, 8.5, 33, 0.95),
        (Bm, -15.2, 26.5, 0.9),
        (TB, -10, 21.7, 0.62),
        (A, 16.8, 11.5, 0.95),
        (C, 13.6, 15.5, 1.0),
        (A, 20, 16, 1.05),
        (Bm, 24, 9, 1.0),
        (A, 12.5, 21, 0.9),
        (C, 17.5, 21, 1.1),
        (Bm, 25, 20, 1.1),
        (C, 19.5, 8.6, 1.05),
        (A, 22.2, 4.2, 0.86),
        (C, 23.4, 0.2, 1.12),
        (A, 25.6, -3.5, 0.9),
        (C, 24.6, -7.4, 1.15),
        (A, 27.5, -9.5, 0.95),
        (C, 25.5, -13, 1.2),
        (Bm, 30, 2, 1.0),
        (A, 31, -6, 1.0),
        (A, 26.6, -18.5, 1.15),
        (C, 25, -22, 1.3),
        (Bm, 31, -15, 1.05),
        (A, 27, -28, 1.2),
        (Bm, 16.5, -20.5, 1.05),
        (A, 12.3, -19.6, 1.02),
        (Bm, 18.8, -25, 1.15),
        (A, 14.5, -27.5, 1.2),
        (Bm, 9.8, -24.5, 1.1),
        (A, 8.5, -33.5, 1.2),
        (Bm, 3.5, -34.5, 1.15),
        (A, 14, -34, 1.3),
        (C, 5.6, -26, 1.15),
        (C, -4.15, -16.4, 0.92),
        (A, -23, -60, 1.2),
        (Bm, -31, -56, 1.1),
        (A, -15, -61, 1.15),
        (C, -39, -50, 1.3),
        (A, -45, -42, 1.1),
        (Bm, -27, -64, 1.2),
        (C, -20, -41.5, 0.75),
        (A, -10.6, -31.5, 0.85),
        (Bm, -15.8, -34.5, 0.8),
        (C, -6.5, -29.5, 1.0),
        (C, 1.2, -25.6, 1.1),
        (A, -1.7, -20.6, 0.78),
        (C, -3.0, -30.5, 1.1),
        (A, -1.5, -36, 1.1),
        (Bm, -6.5, -33, 1.0),
        (C, -2.8, -24.8, 1.0),
        (A, -18.6, -17.5, 0.92),
        (C, -18.4, -13.8, 1.05),
        (A, -19.2, -8.5, 0.92),
        (C, -18.6, -4, 1.1),
        (A, -20.5, 0.5, 1.0),
        (Bm, -22.5, -5, 1.0),
        (A, -24, -13, 1.0),
        (C, -21.5, 5, 1.15),
        (A, -23.4, 8.8, 0.95),
        (Bm, -25, 1, 1.1),
        (C, -22.6, -21, 1.0),
        (A, -27, -19, 1.0),
        (Bm, -24.5, 13.5, 1.0),
        (A, -26, 19, 0.95),
        (C, -23, 24, 1.1),
        (Bm, -24, 32, 1.0),
        (A, -29, 26, 1.1),
        (C, -20.5, 37, 1.2),
    ]
    for i, (m, x, y, s) in enumerate(L):
        put(
            c,
            m,
            f"Tree {i+1:02d}",
            (x, y),
            r.random() * 6.28,
            np.array([1, 1, r.uniform(0.88, 1.28)]) * s * r.uniform(0.85, 1.1) * (1.12 if (x > 3 and y < -15) else 1.0),
        )
    for i in range(64):  # understorey right behind the boundary wall
        a = i / 64 * 2 * math.pi
        d = r.uniform(26.5, 33)
        x, y = d * math.sin(a), d * math.cos(a)
        if (-32 < x < -5 and y < -20) or abs(seg_sd(np.array([[x, y]]), ROAD)[0][0]) < 3:
            continue
        put(
            c,
            BU if i % 3 else C,
            f"Understorey {i+1:02d}",
            (x, y),
            r.random() * 6.28,
            np.array([1, 1, r.uniform(0.7, 1.3)]) * (r.uniform(1.3, 2.1) if i % 3 else r.uniform(0.6, 0.85)),
        )
    # outer ring closes the horizon
    for i in range(46):
        a = i / 46 * 2 * math.pi + r.normal() * 0.03
        d = r.uniform(38, 52)
        x, y = d * math.sin(a), d * math.cos(a)
        if -34 < x < -6 and y < -24:
            continue
        put(
            c,
            [A, Bm, C, TA, A][i % 5] if y > 10 else [A, Bm, C, A][i % 4],
            f"Far tree {i+1:02d}",
            (x, y),
            r.random() * 6.28,
            r.uniform(1.0, 1.35),
        )
    k = 0
    for x, y, s in [
        (11.2, 12.6, 1.0),
        (12.8, 11.2, 0.9),
        (10.3, 15.5, 1.1),
        (12.6, 14.2, 1.2),
        (14, 9.6, 0.9),
        (15.4, 11, 1.1),
        (8.6, 17.9, 1.0),
        (11.2, 18.4, 1.3),
        (13.6, 17.6, 1.2),
        (11.9, 9.2, 0.7),
        (-9.6, 22, 0.8),
        (-11.2, 20.4, 0.9),
        (-14.3, 25, 1.0),
        (-4.3, 23, 0.9),
        (-2.4, 24.6, 1.0),
        (24.2, -1, 1.2),
        (24.5, 3, 1.1),
        (9.2, -22, 1.3),
        (12.5, -21.5, 1.2),
        (15.5, -22, 1.2),
        (6.6, -22.5, 1.1),
        (6.8, -26.8, 1.2),
        (16.8, -17.5, 1.0),
        (-18.2, -19.5, 1.0),
        (-19.6, -11, 1.1),
        (-19.5, -1.5, 1.1),
        (-22, -24, 0.9),
        (-20.6, -33.5, 1.1),
        (-22, 10.8, 1.1),
        (17.3, -16.4, 1.1),
        (14.8, -19.2, 1.1),
        (-12.0, 18.3, 0.55),
    ]:
        k += 1
        put(c, BU, f"Bush {k:02d}", (x, y), r.random() * 6.28, s)
    # bent tree and bamboo beside the red temple
    b = MB()
    b.tube(
        bez([(0, 0, -0.1), (0.15, 0.1, 1.6), (-0.1, 0.2, 3.0), (-1.0, 0.5, 4.4), (-1.5, 0.8, 6.2), (-1.2, 0.9, 8)], 30),
        0.19,
        M["bark_near"],
        12,
    )
    b.obj("Bent tree", c, (6.3, -21.6, zg(6.3, -21.6)), 0.4)
    put(c, A, "Bent tree crown", (7.2, -22.6), 1.2, 0.92)
