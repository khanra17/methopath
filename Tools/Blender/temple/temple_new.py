import numpy as np, math
from mathutils import Matrix
from lib import *
from mats import M
from terrain import *


def spandrel(b, x0, x1, F, ztop, zs, zt, th, m):
    n = 25
    t = np.linspace(-1, 1, n)
    xs = (x0 + x1) / 2 + (x1 - x0) / 2 * t
    zb = zs + (zt - zs) * np.sqrt(np.clip(1 - np.abs(t) ** 2.6, 0, 1)) + 0.035 * np.abs(np.sin(t * math.pi * 1.5))
    V = []
    for x, z in zip(xs, zb):
        V += [F(x, -th / 2, z), F(x, -th / 2, ztop), F(x, th / 2, ztop), F(x, th / 2, z)]
    f = []
    for i in range(n - 1):
        f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
    b.add(np.array(V), f, m)


def column(b, x, y, zb):
    k = 8
    P, W, PK = M["cream"], M["white_wash"], M["white_wash"]
    L = lambda pr, m: b.lathe(pr, m, k, (x, y, 0), smooth=False)
    L([(0.33, zb), (0.33, zb + 0.20), (0.30, zb + 0.32)], PK)
    L(
        [
            (0.275, zb + 0.30),
            (0.275, 2.06),
            (0.33, 2.09),
            (0.335, 2.17),
            (0.29, 2.21),
            (0.29, 2.36),
            (0.335, 2.40),
            (0.33, 2.47),
            (0.27, 2.52),
            (0.262, 3.62),
        ],
        W,
    )
    L([(0.264, 3.62), (0.26, 4.12)], P)
    L([(0.27, 4.12), (0.31, 4.17), (0.40, 4.23), (0.42, 4.33), (0.37, 4.40), (0.33, 4.48), (0.33, 4.54)], P)
    L([(0.29, 4.54), (0.30, 4.62), (0.355, 4.66), (0.355, 4.75), (0.29, 4.80), (0.28, 4.84), (0.20, 5.32)], P)


def scrolls(b, F, s0, s1, z0, z1, m):
    """dark wrought grille of paired spirals between two columns; F(s,o,z)"""
    mid = (s0 + s1) / 2
    for s in (s0, mid, s1):
        b.tube([F(s, 0, z0), F(s, 0, z1)], 0.02, m, 5)
    for z in (z0 + 0.02, z0 + 0.42, z1 - 0.42, z1 - 0.02):
        b.tube([F(s0, 0, z), F(s1, 0, z)], 0.012, m, 5)
    n = max(3, int((z1 - z0 - 0.9) / 0.52))
    hh = (z1 - z0 - 0.9) / n
    t = np.linspace(0, 1, 15)
    for i in range(n):
        zc = z0 + 0.45 + hh * (i + 0.5)
        for a, c in ((s0, mid), (mid, s1)):
            sc = (a + c) / 2
            R = min(hh, (c - a)) * 0.47
            for sg in (-1, 1):
                th = sg * math.pi / 2 + t * 4.3 * math.pi / 2 * 1.35
                r = R * (1 - 0.78 * t)
                cx, cz = sc, zc + sg * R * 0.42
                b.tube(
                    [F(cx + q * math.cos(h) * 0.95 * sg, 0, cz + q * math.sin(h) * 0.62) for h, q in zip(th, r)],
                    0.0125,
                    m,
                    4,
                )
            b.ell(F(sc, 0.0, zc), (0.03, 0.03, 0.03), m, 6, 4)
    for a, c in ((s0, mid), (mid, s1)):
        for z, sg in ((z0 + 0.42, -1), (z1 - 0.42, 1)):
            k = 3
            for i in range(k):
                x = a + (c - a) * (i + 0.5) / k
                b.tube([F(x, 0, z), F(x, 0, z + sg * 0.2), F(x + 0.05, 0, z + sg * 0.38)], 0.008, m, 4)


def build(root):
    c = coll("03 New temple (peach)", root)
    o = (*N0, 0)
    W, D = 7.1, 5.9
    ZF = 1.2
    b = MB()
    b.b2((0, 0, -0.2), (W, D + 0.1, ZF - 0.10), M["hall_red"])
    b.b2((-0.05, -0.05, ZF - 0.12), (W + 0.05, D + 0.1, ZF), M["white_wash"])
    for i in range(5):  # polygonal front steps
        hw = 1.15 + (i + 1) * 0.27
        dpt = (i + 1) * 0.30
        x = 3.42
        z = ZF - 0.18 * (i + 1)
        P = [
            (x - hw, 0.02),
            (x - hw, -dpt * 0.35),
            (x - hw + dpt * 0.55, -dpt),
            (x + hw - dpt * 0.55, -dpt),
            (x + hw, -dpt * 0.35),
            (x + hw, 0.02),
        ]
        b.prism(P, -0.2, z - 0.035, M["white_wash"])
        P2 = np.array(P)
        P2 = P2 + np.sign(P2 - np.array([x, 0.0])) * np.array([0.02, 0.02])
        b.prism(P2, z - 0.04, z, M["marble"])
    b.obj("Plinth & steps", c, o, T2, bevel=0.014)
    b = MB()
    cx = [0.30, 2.30, 4.50, 6.80]
    cy = [1.95, 3.6, 5.25]
    for x in cx:
        column(b, x, 0.30, ZF)
    for y in cy:
        column(b, 0.30, y, ZF)
        column(b, 6.80, y, ZF)
    b.obj("Columns", c, o, T2, bevel=0.012, seg=2)
    b = MB()
    P = M["cream"]
    TR = M["trim_red"]
    for a, d in zip(cx[:-1], cx[1:]):
        spandrel(b, a + 0.2, d - 0.2, lambda s, q, z: (s, 0.30 + q, z), 5.34, 4.30, 4.72, 0.24, P)
    for a, d in zip([0.3] + cy[:-1], cy):
        for X in (0.30, 6.80):
            spandrel(b, a + 0.2, d - 0.2, lambda s, q, z, X=X: (X + q, s, z), 5.34, 4.30, 4.70, 0.24, P)
    b.b2((0.12, 0.12, 5.18), (W - 0.12, 0.48, 5.4), P)
    b.b2((0.12, 0.12, 5.18), (0.48, D, 5.4), P)
    b.b2((W - 0.48, 0.12, 5.18), (W - 0.12, D, 5.4), P)
    b.b2((-0.42, -0.45, 5.4), (W + 0.42, D + 0.2, 5.56), P)
    b.b2((-0.47, -0.50, 5.46), (W + 0.47, D + 0.2, 5.60), TR)
    b.b2((-0.14, -0.02, 5.12), (W + 0.02, 0.10, 5.18), TR)
    # faceted dome over the hall: white panels framed in maroon, cream crown
    n8 = 8
    cx_, cy_ = 3.55, 2.95
    an = (np.arange(n8) + 0.5) / n8 * 2 * math.pi

    def ring(r, z):
        return np.array([(cx_ + r * 1.12 * math.cos(q), cy_ + r * math.sin(q), z) for q in an])

    def frus(r0, z0, r1, z1, m):
        V = np.r_[ring(r0, z0), ring(r1, z1)]
        b.add(V, [(i, (i + 1) % n8, n8 + (i + 1) % n8, n8 + i) for i in range(n8)] + [tuple(range(n8, 2 * n8))], m)

    frus(2.95, 5.58, 2.95, 5.86, P)
    frus(3.02, 5.86, 3.02, 5.94, TR)
    frus(2.75, 5.94, 1.55, 7.25, TR)
    frus(1.68, 7.25, 1.68, 7.36, TR)
    frus(1.62, 7.36, 1.62, 7.58, M["yellow_wall"])
    frus(1.70, 7.58, 1.70, 7.66, P)
    b.lathe([(1.45, 7.66), (1.3, 7.86), (0.85, 8.05), (0.3, 8.13), (0.02, 8.15)], P, 24, (cx_, cy_, 0))
    b.lathe(
        [(0.12, 8.1), (0.2, 8.2), (0.1, 8.32), (0.16, 8.42), (0.05, 8.55), (0.015, 8.8)], M["brass"], 14, (cx_, cy_, 0)
    )
    A, B = ring(2.75, 5.94), ring(1.55, 7.25)
    for i in range(n8):
        j = (i + 1) % n8
        q = lambda u, v: (A[i] * (1 - u) + A[j] * u) * (1 - v) + (B[i] * (1 - u) + B[j] * u) * v
        nn = nrm(np.cross(A[j] - A[i], B[i] - A[i]))
        b.add(
            np.array(
                [
                    q(u, v) + nn * h
                    for h in (0.0, 0.035)
                    for u, v in ((0.13, 0.12), (0.87, 0.12), (0.84, 0.86), (0.16, 0.86))
                ]
            ),
            [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
            M["white_wash"],
        )
        b.add(
            np.array(
                [
                    q(u, v) + nn * h
                    for h in (0.03, 0.055)
                    for u, v in ((0.34, 0.30), (0.66, 0.30), (0.63, 0.66), (0.37, 0.66))
                ]
            ),
            [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
            TR,
        )
    b.obj("Mandapa roof", c, o, T2, bevel=0.012)
    # interior
    b = MB()
    dx0, dx1, dz = 2.55, 4.55, 3.95
    WM, MR, GR, PW = M["wall_mint"], M["maroon"], M["granite"], M["pink_wall"]
    for xa, xb in ((0.0, dx0), (dx1, W)):
        b.b2((xa, D, ZF), (xb, D + 0.22, 2.15), MR)
        b.b2((xa, D + 0.01, 2.15), (xb, D + 0.22, 5.4), WM)
    b.b2((dx0, D + 0.01, dz), (dx1, D + 0.22, 5.4), WM)
    b.b2((0.1, 0.4, ZF), (W - 0.1, D, ZF + 0.02), M["marble"])
    for xa, xb, za, zb in (
        (dx0 - 0.22, dx0 + 0.02, ZF, dz + 0.22),
        (dx1 - 0.02, dx1 + 0.22, ZF, dz + 0.22),
        (dx0 - 0.22, dx1 + 0.22, dz, dz + 0.24),
    ):
        b.b2((xa, D - 0.10, za), (xb, D + 0.24, zb), GR)
    for xa in (0.75, 5.15):
        b.b2((xa, D - 0.05, 2.5), (xa + 1.3, D + 0.02, 3.35), M["white_wash"])
        b.b2((xa + 0.06, D - 0.065, 2.56), (xa + 1.24, D - 0.04, 3.29), M["marble"])
        [
            b.b2(
                (xa + 0.16 + 0.05 * (i % 2), D - 0.07, 3.16 - i * 0.095),
                (xa + 1.14 - 0.09 * (i % 3), D - 0.062, 3.185 - i * 0.095),
                M["iron"],
            )
            for i in range(6)
        ]
    # sanctum: pink room, marble plinth, gilded arch, brass kalash with leaves, garlands and lamps
    x0_, x1_, y1_ = 1.75, 5.35, 9.35
    b.b2((x0_, D + 0.2, ZF - 0.05), (x1_, y1_, ZF + 0.02), M["marble"])
    b.b2((x0_ - 0.05, D + 0.2, ZF), (x0_, y1_, 4.6), PW)
    b.b2((x1_, D + 0.2, ZF), (x1_ + 0.05, y1_, 4.6), PW)
    b.b2((x0_, y1_ - 0.05, ZF), (x1_, y1_, 4.6), WM)
    b.b2((x0_, D + 0.2, 4.55), (x1_, y1_, 4.6), M["white_wash"])
    xm_ = (dx0 + dx1) / 2
    b.b2((xm_ - 1.35, 8.0, ZF), (xm_ + 1.35, y1_ - 0.05, ZF + 0.42), M["marble"])
    b.b2((xm_ - 1.05, 8.35, ZF + 0.42), (xm_ + 1.05, y1_ - 0.05, ZF + 0.78), M["marble"])
    q = np.linspace(0, math.pi, 29)
    zb_ = ZF + 0.78
    for R0, y_, m_, th in (
        (1.02, 9.24, M["trim_red"], 0.16),
        (0.88, 9.2, M["cream"], 0.13),
        (0.76, 9.16, M["brass"], 0.06),
    ):
        b.tube(
            [(xm_ - R0, y_, zb_)]
            + [
                (xm_ - R0 * math.cos(t), y_, zb_ + 1.15 + R0 * 1.12 * math.sin(t) + 0.06 * abs(math.sin(t * 4.5)))
                for t in q
            ]
            + [(xm_ + R0, y_, zb_)],
            th * 0.55,
            m_,
            8,
        )
    for i in range(15):
        t = math.pi * (i + 0.5) / 15
        b.ell(
            (xm_ - 0.95 * math.cos(t), 9.13, zb_ + 1.15 + 1.07 * math.sin(t)), (0.055, 0.03, 0.055), M["brass"], 10, 6
        )
    b.b2((xm_ - 0.72, 9.24, zb_), (xm_ + 0.72, 9.29, zb_ + 1.9), M["hibiscus"])
    b.lathe(
        [(0.10, 0), (0.21, 0.10), (0.26, 0.24), (0.21, 0.38), (0.10, 0.46), (0.15, 0.53)],
        M["brass"],
        28,
        (xm_, 8.8, zb_),
    )
    b.ell((xm_, 8.8, zb_ + 0.66), (0.13, 0.13, 0.15), M["bark_near"], 14, 10)
    b.ell((xm_, 8.67, zb_ + 0.67), (0.03, 0.012, 0.05), M["hibiscus"], 8, 6)
    for a_ in range(7):
        t = a_ * 0.8976
        b.ell(
            (xm_ + 0.16 * math.cos(t), 8.8 + 0.16 * math.sin(t), zb_ + 0.60),
            (0.15, 0.05, 0.015),
            M["leaf_round"],
            8,
            4,
            M=rotz(t) @ np.array(Matrix.Rotation(-0.5, 3, "Y")),
        )

    def garland(P, r_, m1, m2, step=0.055):
        Q = bez(P, 60)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        for i, t in enumerate(np.arange(0, L[-1], step)):
            p = [np.interp(t, L, Q[:, k]) for k in range(3)]
            b.ell(p, (r_, r_, r_), m1 if i % 6 else m2, 7, 5)

    garland(
        [
            (xm_ - 0.42, 8.62, zb_ + 0.02),
            (xm_ - 0.24, 8.54, zb_ + 0.26),
            (xm_, 8.5, zb_ + 0.36),
            (xm_ + 0.24, 8.54, zb_ + 0.26),
            (xm_ + 0.42, 8.62, zb_ + 0.02),
        ],
        0.036,
        M["marigold"],
        M["hibiscus"],
    )
    garland(
        [
            (xm_ - 0.78, 9.1, zb_ + 1.9),
            (xm_ - 0.4, 9.06, zb_ + 1.55),
            (xm_, 9.05, zb_ + 1.42),
            (xm_ + 0.4, 9.06, zb_ + 1.55),
            (xm_ + 0.78, 9.1, zb_ + 1.9),
        ],
        0.04,
        M["hibiscus"],
        M["marigold"],
        0.06,
    )
    for k in range(4):
        xa, xb = dx0 + (dx1 - dx0) * k / 4, dx0 + (dx1 - dx0) * (k + 1) / 4
        garland(
            [(xa, D - 0.13, dz + 0.02), ((xa + xb) / 2, D - 0.15, dz - 0.22), (xb, D - 0.13, dz + 0.02)],
            0.034,
            M["marigold"],
            M["hibiscus"],
            0.06,
        )
    for sg in (-1, 1):
        X = xm_ + sg * 0.92
        b.lathe(
            [
                (0.13, 0),
                (0.05, 0.05),
                (0.025, 0.1),
                (0.03, 0.42),
                (0.05, 0.46),
                (0.03, 0.5),
                (0.10, 0.56),
                (0.02, 0.57),
            ],
            M["brass"],
            16,
            (X, 8.2, ZF + 0.42),
        )
        b.ell((X, 8.2, ZF + 1.02), (0.018, 0.018, 0.045), M["bulb"], 8, 6)
        b.lathe([(0.12, 0.42), (0.14, 0.46), (0.02, 0.46)], M["brass"], 16, (xm_ + sg * 0.45, 8.25, ZF))
        for i in range(8):
            b.ell(
                (xm_ + sg * 0.45 + 0.07 * math.cos(i), 8.25 + 0.07 * math.sin(i * 1.7), ZF + 0.48),
                (0.03, 0.03, 0.025),
                M["hibiscus" if i % 2 else "marigold"],
                7,
                5,
            )
    # chandelier over the hall
    b.tube([(3.45, 3.1, 5.3), (3.45, 3.1, 4.72)], 0.012, M["brass"], 6)
    for R_, z_ in ((0.34, 4.66), (0.22, 4.50), (0.10, 4.36)):
        b.torus((3.45, 3.1, z_), R_, 0.012, M["brass"], 24, 5, "z")
        for i in range(int(R_ * 42)):
            t = i / int(R_ * 42) * 2 * math.pi
            b.ell(
                (3.45 + R_ * math.cos(t), 3.1 + R_ * math.sin(t), z_ - 0.05),
                (0.014, 0.014, 0.04),
                M["bulb" if R_ > 0.3 and i % 3 == 0 else "glass_l"],
                6,
                4,
            )
    b.lathe([(0.10, 1.0), (0.12, 1.12), (0.155, 1.2), (0.16, 1.26)], M["brass"], 20, (3.45, D - 0.35, 3.0 - 1.0 + 0.75))
    b.tube([(3.45, D - 0.35, 4.0), (3.45, D - 0.35, 5.3)], 0.01, M["trim_red"], 5)
    b.obj("Hall interior", c, o, T2)
    b = MB()
    R = M["grille"]
    for a_, d_ in ((0.62, 2.00), (4.80, 6.48)):
        scrolls(b, lambda s, q, z: (s, 0.33 + q, z), a_, d_, ZF + 0.04, 4.28, R)
    for a_, d_ in zip([0.3] + cy[:-1], cy):
        for X in (0.30, 6.80):
            scrolls(b, lambda s, q, z, X=X: (X + q, s, z), a_ + 0.30, d_ - 0.30, ZF + 0.04, 4.26, R)
    for X in (2.62, 4.18):
        scrolls(
            b, lambda s, q, z, X=X: (X + 0.0 + q, 0.38 + s * (1 if True else 1), z), 0.0, 0.72, ZF + 0.04, 4.0, R
        )  # front gate folded open
    b.obj("Wrought grilles", c, o, T2)
    # dhak drum
    b = MB()
    b.lathe(
        [(0.20, -0.36), (0.27, -0.2), (0.30, 0), (0.27, 0.2), (0.20, 0.36)], M["maroon"], 24, (1.15, 5.2, 2.0), axis="y"
    )
    b.lathe([(0.205, -0.37), (0.205, -0.33)], M["white_wash"], 24, (1.15, 5.2, 2.0), axis="y")
    b.b2((1.05, 4.9, ZF), (1.25, 5.5, 1.75), M["iron"])
    b.obj("Dhak drum", c, o, T2)
    # sanctuary with tower
    b = MB()
    P, TR, OR, WW = M["cream"], M["trim_red"], M["panel_orange"], M["white_wash"]
    S0, S1, x0, x1 = 6.1, 11.2, -0.42, W + 0.42
    b.b2((x0, S0, -0.2), (x0_ - 0.05, S1, 6.6), P)
    b.b2((x1_ + 0.05, S0, -0.2), (x1, S1, 6.6), P)
    b.b2((x0_ - 0.05, y1_, -0.2), (x1_ + 0.05, S1, 6.6), P)
    b.b2((x0_ - 0.05, S0 + 0.02, 4.6), (x1_ + 0.05, y1_, 6.6), P)
    b.b2((x0_ - 0.05, S0 + 0.02, -0.2), (x1_ + 0.05, y1_, ZF - 0.05), P)
    for xa, xb in ((x0 - 0.03, x0_ - 0.05), (x1_ + 0.05, x1 + 0.03)):
        b.b2((xa, S0, -0.2), (xb, S1 + 0.03, 0.95), M["hall_red"])
    b.b2((x0, S1 - 0.02, -0.2), (x1, S1 + 0.03, 0.95), M["hall_red"])
    xm, ym = (x0 + x1) / 2, (S0 + S1) / 2
    for y in (S0 + 0.1, S0 + 1.55, S1 - 0.25):
        for X, q_ in ((x0, -1), (x1, 1)):
            b.b2(
                (X - 0.12 if q_ < 0 else X - 0.1, y - 0.17, -0.2), (X + 0.1 if q_ < 0 else X + 0.12, y + 0.17, 6.6), WW
            )
    b.b2((x0 - 0.02, S0 + 2.3, 1.3), (x0 + 0.1, S0 + 3.15, 3.6), M["door_green"])
    b.b2((x0 - 0.3, S0 + 2.15, 3.7), (x0 + 0.1, S0 + 3.3, 3.8), WW)
    for i in range(6):
        b.b2((x0 - (6 - i) * 0.3, S0 + 1.9, -0.2), (x0 - (5 - i) * 0.3, S0 + 3.6, 0.35 + i * 0.15), M["cement"])
    for z0, z1, e_, m in (
        (5.62, 5.72, 0.05, TR),
        (6.45, 6.62, 0.22, WW),
        (6.62, 6.80, 0.40, WW),
        (6.80, 6.86, 0.42, TR),
    ):
        b.b2((x0 - e_, S0 - e_ * 0.4, z0), (x1 + e_, S1 + e_, z1), m)

    def fr(z0, a0, d0, z1, a1, d1, m):
        V = np.array(
            [
                (xm + sx * a, ym + sy * d, z)
                for z, a, d in ((z0, a0, d0), (z1, a1, d1))
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
        )
        b.add(V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    fr(6.86, 3.55, 2.30, 7.15, 3.40, 2.25, WW)
    fr(7.15, 3.05, 2.22, 7.75, 2.75, 2.18, P)
    fr(7.75, 2.85, 2.24, 7.86, 2.85, 2.24, TR)
    fr(7.86, 2.62, 2.16, 8.20, 2.50, 2.12, WW)
    fr(8.20, 2.58, 2.18, 8.28, 2.58, 2.18, TR)
    z0, z1, a0, a1, d0, d1 = 8.28, 11.7, 2.30, 1.05, 2.05, 1.0
    fr(z0, a0, d0, z1, a1, d1, WW)
    # four sloping faces: maroon line, cream border, terracotta relief panel with a lotus
    for k in range(4):
        sg = 1 if k < 2 else -1
        ax_ = k % 2

        def G(u, v, h):  # u across -1..1, v up 0..1, h outward
            a, d, z = a0 + (a1 - a0) * v, d0 + (d1 - d0) * v, z0 + (z1 - z0) * v
            return (
                (xm + u * a, ym + sg * (d + h), z + h * 0.3)
                if ax_ == 0
                else (xm + sg * (a + h), ym + u * d, z + h * 0.3)
            )

        def pan(u0, u1, v0, v1, h0, h1, m, t=0.0):
            b.add(
                np.array(
                    [G(u * (1 - t * v_), v_, h) for h in (h0, h1) for u, v_ in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
                ),
                [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)],
                m,
            )

        pan(-0.80, 0.80, 0.05, 0.93, 0, 0.03, TR)
        pan(-0.74, 0.74, 0.075, 0.905, 0.02, 0.05, WW)
        pan(-0.63, 0.63, 0.12, 0.86, 0.04, 0.07, TR)
        pan(-0.58, 0.58, 0.14, 0.84, 0.05, 0.085, OR)
        R0 = 0.62 if ax_ == 0 else 0.56
        vc = 0.47

        def P3(r_, t, h):
            return G(
                r_ * math.cos(t) / (a0 + (a1 - a0) * vc if ax_ == 0 else d0 + (d1 - d0) * vc),
                vc + r_ * math.sin(t) / (z1 - z0),
                h,
            )

        for rr, n_, w_, m in ((R0, 12, 0.17, P), (R0 * 0.62, 10, 0.13, TR), (R0 * 0.33, 8, 0.10, M["yellow_wall"])):
            for i in range(n_):
                t = i / n_ * 2 * math.pi
                V = [
                    P3(rr * 0.45, t - 0.16, 0.08),
                    P3(rr * 0.78, t - w_ / rr * 0.55, 0.10),
                    P3(rr, t, 0.09),
                    P3(rr * 0.78, t + w_ / rr * 0.55, 0.10),
                    P3(rr * 0.45, t + 0.16, 0.08),
                    P3(rr * 0.72, t, 0.15),
                ]
                b.add(np.array(V), [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)], m, True)
        b.ell(P3(0, 0, 0.10), (0.09, 0.09, 0.09), M["brass"], 12, 8)
        for v_ in (0.22, 0.75):
            for u_ in (-0.42, 0.42):
                b.ell(G(u_, v_, 0.09), (0.10, 0.10, 0.10), P, 10, 6)
    fr(11.7, 1.18, 1.13, 11.84, 1.18, 1.13, TR)
    fr(11.84, 1.08, 1.03, 12.10, 1.0, 0.96, WW)
    for i in range(16):  # lotus collar, ribbed amalaka, pot finial, trident
        t = i / 16 * 2 * math.pi
        ct, st = math.cos(t), math.sin(t)
        V = [
            (xm + ct * 0.72 - st * 0.17, ym + st * 0.72 + ct * 0.17, 12.08),
            (xm + ct * 0.72 + st * 0.17, ym + st * 0.72 - ct * 0.17, 12.08),
            (xm + ct * 1.08 + st * 0.15, ym + st * 1.08 - ct * 0.15, 12.34),
            (xm + ct * 1.22, ym + st * 1.22, 12.55),
            (xm + ct * 1.08 - st * 0.15, ym + st * 1.08 + ct * 0.15, 12.34),
        ]
        b.add(np.array(V), [(0, 1, 2, 3, 4)], OR if i % 2 else WW, True)
    for i in range(20):
        t = i / 20 * 2 * math.pi
        b.ell(
            (xm + 0.66 * math.cos(t), ym + 0.66 * math.sin(t), 12.50),
            (0.20, 0.11, 0.17),
            WW if i % 2 else P,
            8,
            6,
            M=rotz(t),
        )
    b.lathe([(0.66, 12.36), (0.70, 12.5), (0.60, 12.66), (0.36, 12.74), (0.30, 12.80)], TR, 24, (xm, ym, 0))
    b.lathe(
        [
            (0.18, 12.78),
            (0.34, 12.92),
            (0.36, 13.05),
            (0.22, 13.18),
            (0.12, 13.24),
            (0.19, 13.32),
            (0.07, 13.44),
            (0.10, 13.54),
            (0.02, 13.85),
        ],
        M["brass"],
        20,
        (xm, ym, 0),
    )
    b.tube([(xm, ym, 13.8), (xm, ym, 14.55)], 0.014, M["brass"], 6)
    b.tube(
        bez(
            [
                (xm - 0.15, ym, 14.5),
                (xm - 0.14, ym, 14.3),
                (xm, ym, 14.18),
                (xm + 0.14, ym, 14.3),
                (xm + 0.15, ym, 14.5),
            ],
            16,
        ),
        0.012,
        M["brass"],
        6,
    )
    b.tube([(x0 - 0.16, S0 + 1.1, 6.45), (x0 - 0.16, S0 + 1.1, 2.9)], 0.045, WW)
    b.obj("Sanctuary & tower", c, o, T2, bevel=0.012)
    build_hall(root)
    build_yard(root)


def build_hall(root):
    """the open hall with dark timber posts on red bases and a tin roof, added in front of the temple"""
    c = coll("04 Open hall", root)
    o = (*N0, 0.0)
    zf = 0.42
    b = MB()
    FL, BK, RD = M["hall_floor"], M["hall_black"], M["hall_red"]
    fl = [
        (-3.6, 5.2),
        (-3.6, -7.7),
        (-0.8, -10.5),
        (5.8, -10.5),
        (8.6, -7.7),
        (8.6, -0.4),
        (7.12, -0.4),
        (7.12, -0.02),
        (-0.02, -0.02),
        (-0.02, 5.2),
    ]
    b.prism(fl, -0.25, zf - 0.05, BK, BK)
    E_ = np.array(fl)
    b.prism(E_, zf - 0.05, zf, FL)
    q = 1 / math.sqrt(2)
    for i in range(2):  # steps on the corner that faces the red temple, and the long low steps on the west side
        d = (2 - i) * 0.36
        z = zf - (2 - i) * 0.14
        p0, p1 = np.array([-3.25, -8.05]), np.array([-1.15, -10.15])
        nn = np.array([-q, -q])
        b.prism([p0 - nn * 0.2, p1 - nn * 0.2, p1 + nn * d, p0 + nn * d], -0.25, z - 0.03, RD)
        b.prism([p0 - nn * 0.2, p1 - nn * 0.2, p1 + nn * (d + 0.02), p0 + nn * (d + 0.02)], z - 0.03, z, FL)
        b.b2((-3.6 - d, -6.9, -0.25), (-3.5, 1.6, z - 0.03), M["white_wash"])
        b.b2((-3.62 - d, -6.92, z - 0.03), (-3.5, 1.62, z), M["cement"])
    b.obj("Hall floor & steps", c, o, T2, bevel=0.012)
    posts = (
        [(-3.35, y) for y in (4.9, 2.45, 0.0, -2.5, -5.0, -7.55)]
        + [(-0.85, -10.05), (2.45, -10.25), (5.65, -10.2), (8.3, -7.6), (8.35, -4.9), (8.35, -2.4)]
        + [(0.35, -7.2), (4.75, -7.2), (0.35, -3.1), (4.75, -3.1)]
    )
    b = MB()
    WD = M["wood_dark"]
    ez, rz = 3.42, 4.62
    L0, L1 = np.array([0.6, -5.0]), np.array([4.4, -5.0])
    eave = np.array([(-4.15, -7.95), (-1.05, -11.05), (6.05, -11.05), (9.15, -7.95), (9.15, -0.55), (-4.15, -0.55)])

    def roofz(x, y):
        v = [
            (y + 11.05) / 6.05,
            (9.15 - x) / 4.75,
            (x + 4.15) / 4.75,
            (-0.0 - y) / 4.4,
            (x + y + 12.1) / 7.2,
            (9.15 + 7.95 - (x - y) + 0.0) / 7.2 + 0.0,
        ]
        return ez + (rz - ez) * float(np.clip(min(v[0], v[1], v[2], v[4], v[5]), 0, 1))

    for i, (x, y) in enumerate(posts):
        inner = i >= 12
        w = 0.25
        top = (roofz(x, y) - 0.20) if inner else ez - 0.16
        b.b2((x - w, y - w, zf), (x + w, y + w, zf + 0.20), BK)
        b.b2((x - w + 0.01, y - w + 0.01, zf + 0.20), (x + w - 0.01, y + w - 0.01, zf + 0.88), RD)
        b.b2((x - w - 0.02, y - w - 0.02, zf + 0.88), (x + w + 0.02, y + w + 0.02, zf + 0.94), RD)
        b.b2((x - 0.10, y - 0.10, zf + 0.94), (x + 0.10, y + 0.10, top), WD)
        b.b2((x - 0.15, y - 0.15, top - 0.42), (x + 0.15, y + 0.15, top - 0.34), M["terracotta"])
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b.tube(
                [(x + sx * 0.08, y + sy * 0.08, top - 0.36), (x + sx * 0.52, y + sy * 0.52, top - 0.02)], 0.035, WD, 6
            )
    b.obj("Hall posts", c, o, T2, bevel=0.012)
    b = MB()

    def beam(p, q_, w=0.09, h=0.14, m=WD):
        p, q_ = np.array(p, float), np.array(q_, float)
        d = q_ - p
        L = np.linalg.norm(d)
        d /= L
        s_ = nrm(np.cross(d, [0, 0, 1.0]))
        u = np.cross(s_, d)
        V = np.array(
            [e_ + s_ * a * w / 2 + u * c_ * h / 2 for e_ in (p, q_) for a, c_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        )
        b.add(V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    per = [(-3.35, 4.9), (-3.35, -7.55), (-0.85, -10.05), (5.65, -10.2), (8.3, -7.6), (8.35, -0.5)]
    for p, q_ in zip(per[:-1], per[1:]):
        beam((*p, ez - 0.10), (*q_, ez - 0.10), 0.10, 0.18)
    for y in (-7.2, -3.1):
        beam((-3.35, y, ez + 0.02), (8.35, y, ez + 0.02), 0.09, 0.15)
    for x in (0.35, 4.75):
        beam((x, -10.2, ez + 0.02), (x, -0.4, ez + 0.02), 0.09, 0.15)
    beam((*L0, rz - 0.10), (*L1, rz - 0.10), 0.09, 0.16)
    for x, y in ((0.35, -7.2), (4.75, -7.2), (0.35, -3.1), (4.75, -3.1)):
        beam((x, y, roofz(x, y) - 0.25), (min(max(x, 0.6), 4.4), -5.0, rz - 0.12), 0.07, 0.12)
    # rafters and purlins under the tin
    R = np.arange(-3.6, 8.9, 1.05)
    for x in R:
        xc = min(max(x, 0.6), 4.4)
        yb = -11.0 if -1.05 < x < 6.05 else (-12.1 - x if x <= -1.05 else x - 17.1)
        beam((x, yb, roofz(x, yb) - 0.05), (xc, -5.0, rz - 0.06), 0.055, 0.085)
    for y in np.arange(-9.9, -0.6, 1.05):
        for sg in (-1, 1):
            xe = -4.1 if sg < 0 else 9.1
            xi = 0.6 if sg < 0 else 4.4
            xe = max(xe, -12.1 - y) if sg < 0 else min(xe, 17.1 + y)
            beam((xe, y, roofz(xe, y) - 0.05), (xi, -5.0, rz - 0.06), 0.055, 0.085)
    for f in (0.25, 0.5, 0.75):
        E2 = [(e_ * (1 - f) + np.array([min(max(e_[0], 0.6), 4.4), -5.0]) * f) for e_ in eave[:4]]
        E2 = (
            [np.array([-4.15 * (1 - f) + 0.6 * f, -0.55 * (1 - f) - 5.0 * f])]
            + E2
            + [np.array([9.15 * (1 - f) + 4.4 * f, -0.55 * (1 - f) - 5.0 * f])]
        )
        for p, q_ in zip(E2[:-1], E2[1:]):
            beam((*p, ez + (rz - ez) * f - 0.03), (*q_, ez + (rz - ez) * f - 0.03), 0.05, 0.06)
    for y in np.arange(-0.4, 5.6, 1.05):
        beam((-4.15, y, ez - 0.04), (-0.42, y, ez + 0.62), 0.055, 0.085)
    for f in (0.2, 0.5, 0.8):
        x = -4.15 + 3.7 * f
        beam((x, -0.8, ez + 0.66 * f - 0.02), (x, 5.35, ez + 0.66 * f - 0.02), 0.05, 0.06)
    b.obj("Hall roof timbers", c, o, T2)
    # tin sheets: gently ribbed, one strip per sheet, slightly uneven
    b = MB()
    TN = M["tin_sheet"]

    def sheet(A, B, C_, D_):  # A,B along the eave; C_,D_ along the top (may coincide)
        A, B, C_, D_ = [np.array(v, float) for v in (A, B, C_, D_)]
        L = np.linalg.norm(B - A)
        n = max(1, int(L / 0.105))
        nn = nrm(np.cross(B - A, C_ - A))
        nn = nn if nn[2] > 0 else -nn
        V = []
        for i in range(n + 1):
            t = i / n
            h = 0.016 * (1 if i % 2 else -1) + 0.004 * math.sin(i * 0.31 + L)
            for v in (0, 0.5, 1.0):
                p = (A * (1 - t) + B * t) * (1 - v) + (D_ * (1 - t) + C_ * t) * v
                V.append(p + nn * h)
        b.grid(np.array(V), n + 1, 3, TN, smooth=False)

    P3 = lambda p, z: (*p, z)
    T0, T1 = P3(L0, rz), P3(L1, rz)
    e = [P3(p, ez) for p in eave]
    sheet(e[1], e[2], T1, T0)
    sheet(e[0], e[1], T0, T0)
    sheet(e[2], e[3], T1, T1)
    sheet(e[5], e[0], T0, T0)
    sheet(e[3], e[4], T1, T1)
    sheet((9.15, -0.55, ez), (-4.15, -0.55, ez), T0, T1)
    sheet((-4.2, -0.9, ez + 0.0), (-4.2, 5.6, ez + 0.0), (-0.42, 5.6, ez + 0.66), (-0.42, -0.9, ez + 0.66))
    for p, q_ in ((T0, T1), (e[0], T0), (e[1], T0), (e[2], T1), (e[3], T1)):
        b.tube([np.array(p) + [0, 0, 0.02], np.array(q_) + [0, 0, 0.02]], 0.06, TN, 8)
    b.obj("Hall tin roof", c, o, T2)
    # bulbs on drooping wires, notice board
    b = MB()

    def bulbs(p, q_, n, sag=0.22):
        p, q_ = np.array(p, float), np.array(q_, float)
        t = np.linspace(0, 1, 12)[:, None]
        w = p * (1 - t) + q_ * t
        w[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]
        b.tube(w, 0.007, M["blk"], 4)
        for i in range(n):
            u = (i + 0.5) / n
            x = p * (1 - u) + q_ * u
            x[2] -= sag * 4 * u * (1 - u)
            b.tube([x, x - [0, 0, 0.10]], 0.012, M["blk"], 5)
            b.ell(x - [0, 0, 0.15], (0.042, 0.042, 0.055), M["bulb"], 10, 8)

    zz = ez - 0.24
    bulbs((-3.35, 4.9, zz), (-3.35, -2.5, zz), 3, 0.1)
    bulbs((-3.35, -2.5, zz), (-3.35, -7.55, zz), 2, 0.1)
    bulbs((-3.35, -7.55, zz), (-0.85, -10.05, zz), 1, 0.08)
    bulbs((-0.85, -10.05, zz), (5.65, -10.2, zz), 3, 0.1)
    bulbs((8.3, -7.6, zz), (8.35, -2.4, zz), 2, 0.1)
    bulbs((0.35, -7.2, zz + 0.12), (4.75, -7.2, zz + 0.12), 2, 0.12)
    bulbs((0.35, -3.1, zz + 0.12), (4.75, -3.1, zz + 0.12), 2, 0.12)
    bulbs((0.35, -7.2, zz + 0.1), (0.35, -3.1, zz + 0.1), 2, 0.12)
    bulbs((4.75, -7.2, zz + 0.1), (4.75, -3.1, zz + 0.1), 2, 0.12)
    b.b2((6.45, -1.42, 1.55), (7.65, -1.38, 2.35), M["sign_yellow"])
    [b.b2((x - 0.025, -1.44, zf), (x + 0.025, -1.39, 2.4), WD) for x in (6.47, 7.63)]
    [
        b.b2(
            (6.58 + 0.05 * (i % 2), -1.435, 2.22 - i * 0.11),
            (7.5 - 0.1 * (i % 3), -1.42, 2.255 - i * 0.11),
            M["trim_red"],
        )
        for i in range(6)
    ]
    b.obj("Hall bulbs & notice board", c, o, T2)


def build_yard(root):
    c = coll("05 Yard", root)
    # clay oven
    b = MB()
    q = n_world(np.array([[10.5, -8.6]]))[0]
    z = zg(*q)
    b.frame(rotz(-math.radians(48)), (*q, z))
    a = np.linspace(0, math.pi, 15)
    out = [(0.68 * math.cos(t), 0.02 + 0.74 * math.sin(t) ** 0.8) for t in a]
    inn = [(0.30 * math.cos(t), 0.02 + 0.46 * math.sin(t) ** 0.85) for t in a]
    n = 15
    V = (
        [(x, -0.55, z_) for x, z_ in out]
        + [(x, -0.55, z_) for x, z_ in inn]
        + [(x * 0.86, 0.6, z_ * 0.86) for x, z_ in out]
        + [(x, 0.3, z_) for x, z_ in inn]
    )
    f = (
        [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        + [(i, 2 * n + i, 2 * n + i + 1, i + 1) for i in range(n - 1)]
        + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]
        + [tuple(range(2 * n, 3 * n))]
    )
    b.add(np.array(V), f, M["hall_red"], True)
    b.add(np.array(V), [tuple(range(3 * n, 4 * n))], M["void"])
    b.obj("Clay oven", c)
    b = MB()
    b.box((9.6, 17.2, 0.55), (6.5, 0.25, 0.6), M["wall_brickish"], 0.25)
    b.obj("Low brick wall", c, bevel=0.02)
    # ---- pump house
    b = MB()
    Q = np.array([-7.05, 19.9])
    z = zg(*Q)
    w, d, h = 4.0, 3.4, 3.25
    Y = M["hut_yellow"]
    b.b2((-w / 2, -d / 2, -0.2), (w / 2, d / 2, 0.52), M["grey_plinth"])
    x0, x1, z0, z1 = -0.52, 0.52, 1.05, 2.6
    f = -d / 2
    b.b2((-w / 2, f + 0.2, 0.52), (w / 2, d / 2, h), Y)
    b.b2((-w / 2, f, 0.52), (x0, f + 0.2, h), Y)
    b.b2((x1, f, 0.52), (w / 2, f + 0.2, h), Y)
    b.b2((x0, f, 0.52), (x1, f + 0.2, z0), Y)
    b.b2((x0, f, z1), (x1, f + 0.2, h), Y)
    b.b2((x0, f + 0.15, z0), (x1, f + 0.21, z1), M["void"])
    b.b2((-w / 2 - 0.2, -d / 2 - 0.2, h), (w / 2 + 0.2, d / 2 + 0.2, h + 0.12), Y)
    b.b2((x0 - 0.2, f - 0.3, z1 + 0.04), (x1 + 0.2, f + 0.05, z1 + 0.12), M["cement"])
    for i in range(9):
        x = x0 + (i + 0.5) * (x1 - x0) / 9
        b.tube([(x, f + 0.07, z0), (x, f + 0.07, z1)], 0.012, M["lattice_red"], 6)
    b.box((0, f + 0.07, (z0 + z1) / 2), (x1 - x0, 0.03, 0.04), M["lattice_red"])
    for sx in (x0 + 0.03, x1 - 0.03):
        b.box((sx, f + 0.06, (z0 + z1) / 2), (0.06, 0.08, z1 - z0), M["lattice_red"])
    b.tube(bez([(1.55, f - 0.04, h + 0.1), (1.6, f - 0.05, 1.8), (1.75, f - 0.08, 0.0)], 14), 0.03, M["blk"], 7)
    b.lathe(
        [
            (0.60, h + 0.12),
            (0.62, h + 0.3),
            (0.60, h + 0.5),
            (0.62, h + 0.55),
            (0.60, h + 0.8),
            (0.62, h + 0.85),
            (0.60, h + 1.15),
            (0.52, h + 1.27),
            (0.25, h + 1.36),
            (0.25, h + 1.46),
            (0.02, h + 1.47),
        ],
        M["tank_pink"],
        32,
        (1.0, -0.3, 0),
    )
    b.tube([(1.75, -0.3, h + 0.1), (1.75, -0.3, h + 1.6), (0.9, -0.3, h + 1.62)], 0.025, M["iron"], 6)
    b.b2((w / 2, -0.6, 2.6), (w / 2 + 0.5, 0.5, 2.68), M["cement"])
    b.obj("Pump house & tank", c, (*Q, z), T2, bevel=0.014)
