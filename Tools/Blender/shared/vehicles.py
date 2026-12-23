import numpy as np, math
from lib import *
from mats import M
from terrain import zg


def wheel(b, c, R, tyre, rim, spokes=36, tr=0.019, hub=0.028, sp=0.0019, fl=1.15):
    b.torus(c, R - tr, tr, tyre, 56, 9, flat=fl)
    b.torus(c, R - 2.1 * tr, 0.0125, rim, 48, 6, flat=1.3)
    b.lathe(
        [
            (hub * 0.6, -0.05),
            (hub * 1.3, -0.045),
            (hub * 1.3, -0.036),
            (hub * 0.6, -0.03),
            (hub * 0.6, 0.03),
            (hub * 1.3, 0.036),
            (hub * 1.3, 0.045),
            (hub * 0.6, 0.05),
        ],
        rim,
        12,
        c,
        axis="y",
    )
    ri = R - 2.6 * tr
    for i in range(spokes):
        a = i / spokes * 2 * math.pi
        s = 1 if i % 2 else -1
        h = a + s * 0.9 * (1 if i % 4 < 2 else -1)
        b.tube(
            [
                (c[0] + hub * 1.2 * math.cos(h), 0.04 * s, c[2] + hub * 1.2 * math.sin(h)),
                (c[0] + ri * math.cos(a), 0, c[2] + ri * math.sin(a)),
            ],
            sp,
            rim,
            3,
            caps=False,
            smooth=False,
        )


def guard(b, c, R, a0, a1, m, w=0.034, n=26):
    t = np.radians(np.linspace(a0, a1, n))
    pr = [
        (-w, -0.018),
        (-w * 0.85, -0.004),
        (-w * 0.4, 0.006),
        (0, 0.009),
        (w * 0.4, 0.006),
        (w * 0.85, -0.004),
        (w, -0.018),
    ]
    V = [(c[0] + (R + q) * math.cos(a), y, c[2] + (R + q) * math.sin(a)) for a in t for y, q in pr]
    b.grid(np.array(V), n, len(pr), m)
    V2 = [(c[0] + (R + q - 0.003) * math.cos(a), y, c[2] + (R + q - 0.003) * math.sin(a)) for a in t for y, q in pr]
    b.grid(np.array(V2), n, len(pr), m)


def bicycle(name, fm, gm, grip, ladies=False, basket=True, net=True, gtip=True, handle="chrome"):
    b = MB()
    R = 0.352
    A = np.array([0, 0, R])
    F = np.array([1.13, 0, R])
    BB = np.array([0.475, 0, 0.285])
    X = lambda s: M[s]
    fm, gm, grip, hm = X(fm), X(gm), X(grip), X(handle)
    wheel(b, A, R, X("rubber_dusty"), X("steel"))
    wheel(b, F, R, X("rubber_dusty"), X("steel"))
    seat = np.array([0.27, 0, 0.80])
    st = np.array([0.30, 0, 0.70])
    H1 = np.array([0.905, 0, 0.90])
    H0 = np.array([0.945, 0, 0.72])
    b.tube([BB, st], 0.0165, fm, 10)
    b.tube([st, seat], 0.0125, X("chrome"), 8)
    b.tube([H0, H1], 0.021, fm, 10)
    if ladies:
        b.tube(bez([H0 + [-0.005, 0, 0.02], (0.72, 0, 0.45), (0.52, 0, 0.315), BB], 14), 0.0165, fm, 9)
        b.tube(bez([H1 + [0.01, 0, -0.05], (0.70, 0, 0.62), (0.46, 0, 0.45), (0.385, 0, 0.47)], 14), 0.0145, fm, 9)
    else:
        b.tube([H0 + [-0.003, 0, 0.02], BB], 0.0175, fm, 10)
        b.tube([H1 + [0.006, 0, -0.04], st + [0, 0, 0.0]], 0.0145, fm, 10)
    for s in (-1, 1):
        b.tube([BB + [0, 0.035 * s, 0], A + [0, 0.06 * s, 0]], 0.0095, fm, 7)
        b.tube([st + [-0.01, 0.018 * s, -0.02], A + [0, 0.06 * s, 0]], 0.008, fm, 7)
        b.tube(
            bez(
                [H0 + [0.0, 0.045 * s, -0.02], (1.0, 0.05 * s, 0.55), (1.06, 0.05 * s, 0.44), F + [0, 0.05 * s, 0]], 10
            ),
            0.0115,
            fm,
            8,
        )
        b.tube([F + [0, 0.05 * s, 0], F + [0.0, 0.035 * s, R + 0.012]], 0.003, X("steel"), 4)
        b.tube([A + [0, 0.06 * s, 0], A + [-0.25, 0.036 * s, 0.262]], 0.003, X("steel"), 4)
    b.tube([H0 + [0, -0.05, -0.018], H0 + [0, 0.05, -0.018]], 0.014, fm, 8)
    guard(b, A, R + 0.018, 14, 196, gm)
    guard(b, F, R + 0.018, 28, 168, gm)
    if gtip:
        guard(b, A, R + 0.0205, 168, 197, X("white_pl"), 0.036, 8)
        b.lathe(
            [(0.022, -0.004), (0.022, 0.004)],
            X("tail_red"),
            12,
            A + [-(R + 0.03) * math.cos(math.radians(20)), 0, (R + 0.03) * math.sin(math.radians(20))],
            axis="x",
        )
    # chain case + crank
    pl = []
    for a in np.linspace(-90, 90, 11):
        pl.append((BB[0] + 0.115 * math.cos(math.radians(a)), BB[2] + 0.115 * math.sin(math.radians(a))))
    for a in np.linspace(90, 270, 9):
        pl.append((0.0 + 0.058 * math.cos(math.radians(a)), R - 0.0 + 0.052 * math.sin(math.radians(a))))
    n = len(pl)
    V = np.array([(x, y, z) for y in (-0.075, -0.048) for x, z in pl])
    b.add(
        V,
        [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)],
        fm,
    )
    b.lathe([(0.075, -0.082), (0.08, -0.076)], X("steel"), 20, BB, axis="y", caps=True)
    b.lathe([(0.018, -0.10), (0.018, 0.10)], X("chrome"), 10, BB, axis="y")
    for s in (-1, 1):
        a = 0.55 if s < 0 else 0.55 + math.pi
        p = BB + [0.165 * math.cos(a), 0.095 * s, 0.165 * math.sin(a)]
        b.tube([BB + [0, 0.095 * s, 0], p], 0.0085, X("chrome"), 6)
        b.box(p + [0, 0.06 * s, 0], (0.085, 0.09, 0.022), X("blk"))
    # carrier
    zc = 0.80
    for s in (-1, 1):
        b.tube(
            bez(
                [
                    (0.20, 0.055 * s, zc - 0.01),
                    (0.0, 0.062 * s, zc),
                    (-0.30, 0.065 * s, zc),
                    (-0.35, 0.05 * s, zc + 0.005),
                    (-0.36, 0, zc + 0.005),
                ],
                16,
            ),
            0.0068,
            X("wire"),
            6,
        )
        b.tube([(-0.17, 0.066 * s, zc), A + [-0.005, 0.075 * s, 0]], 0.0065, X("wire"), 6)
        b.tube([(-0.02, 0.066 * s, zc), A + [0.0, 0.075 * s, 0]], 0.005, X("wire"), 6)
    for x in (0.12, 0.02, -0.08, -0.18, -0.28):
        b.tube([(x, -0.062, zc), (x, 0.062, zc)], 0.0055, X("wire"), 5)
    b.tube([(0.12, 0, zc + 0.012), (-0.33, 0, zc + 0.012)], 0.0055, X("wire"), 5)
    if net:  # skirt-guard mesh on both sides of the rear wheel
        for s in (-1, 1):
            y = 0.047 * s
            RR = R + 0.004
            a0, a1 = math.radians(28), math.radians(112)
            for i in range(19):
                a = a0 + (a1 - a0) * i / 18
                b.tube(
                    [(0.10 * math.cos(a), y, R + 0.10 * math.sin(a)), (RR * math.cos(a), y, R + RR * math.sin(a))],
                    0.0011,
                    X("wire"),
                    3,
                    False,
                    smooth=False,
                )
            for r in np.linspace(0.1, RR, 13):
                b.tube(arc((0, y, R), r, 28, 112, 14), 0.0011, X("wire"), 3, False, smooth=False)
    # saddle
    k = 11
    V = []
    xs = np.linspace(-0.13, 0.17, 12)
    for x in xs:
        w = 0.088 * (1 - np.clip((x + 0.02) / 0.19, 0, 1) ** 0.8 * 0.76) * (1 if x > -0.1 else 0.82)
        for q in np.linspace(-1, 1, k):
            V.append(
                (
                    seat[0] + x - 0.02,
                    w * q,
                    seat[2] + 0.075 - 0.055 * abs(q) ** 2.6 - 0.02 * np.exp(-(((x - 0.02) / 0.06) ** 2)),
                )
            )
    b.grid(np.array(V), 12, k, X("blk"))
    V = np.array(V)
    V[:, 2] -= 0.03
    b.grid(V, 12, k, X("blk"))
    for s in (-1, 1):
        b.lathe([(0.017, -0.02), (0.017, 0.035)], X("chrome"), 8, seat + [-0.09, 0.045 * s, 0.0])
    # handlebar
    b.tube([H1, H1 + [-0.012, 0, 0.12]], 0.0125, X("chrome"), 8)
    h = H1 + np.array([-0.012, 0, 0.115])
    for s in (-1, 1):
        P = bez(
            [
                h,
                h + [0.03, 0.09 * s, 0.035],
                h + [0.02, 0.21 * s, 0.07],
                h + [-0.07, 0.275 * s, 0.062],
                h + [-0.22, 0.285 * s, 0.035],
            ],
            22,
        )
        b.tube(P, 0.0115, hm, 8)
        b.tube([h + [-0.115, 0.279 * s, 0.056], h + [-0.235, 0.287 * s, 0.032]], 0.0165, grip, 9)
        b.tube([h + [-0.03, 0.24 * s, 0.045], h + [-0.17, 0.262 * s, 0.022]], 0.0045, X("chrome"), 5)
    b.ell(h + np.array([-0.02, 0.12, 0.065]), (0.026, 0.026, 0.02), X("chrome"), 12, 8)
    b.ell(h + np.array([0.07, 0, -0.02]), (0.03, 0.036, 0.036), X("chrome"), 14, 8)
    if basket:
        c = h + np.array([0.19, 0, -0.17])
        mat = X("wire")
        for z, g in ((-0.13, 0.72), (-0.07, 0.8), (0, 0.88), (0.07, 0.95), (0.13, 1.0)):
            x, y = 0.115 * g, 0.165 * g
            b.tube(
                [c + [-x, -y, z], c + [x, -y, z], c + [x, y, z], c + [-x, y, z]],
                0.0035 if z < 0.1 else 0.006,
                mat,
                4,
                closed=True,
                smooth=False,
            )
        for i in range(8):
            t = -1 + 2 * i / 7
            for sx in (-1, 1):
                b.tube(
                    [c + [sx * 0.115 * 0.72, t * 0.165 * 0.72, -0.13], c + [sx * 0.115, t * 0.165, 0.13]],
                    0.0024,
                    mat,
                    3,
                    smooth=False,
                )
            b.tube(
                [c + [-0.115 * 0.72, t * 0.165 * 0.72, -0.13], c + [0.115 * 0.72, t * 0.165 * 0.72, -0.13]],
                0.0024,
                mat,
                3,
                smooth=False,
            )
        for i in range(6):
            t = -1 + 2 * i / 5
            for sy in (-1, 1):
                b.tube(
                    [c + [t * 0.115 * 0.72, sy * 0.165 * 0.72, -0.13], c + [t * 0.115, sy * 0.165, 0.13]],
                    0.0024,
                    mat,
                    3,
                    smooth=False,
                )
        for s in (-1, 1):
            b.tube([c + [0, 0.1 * s, -0.13], F + [0, 0.055 * s, 0]], 0.004, X("steel"), 4)
    for w, a in ((A, 3.6), (A, 5.4), (F, 0.9), (F, 4.1)):
        p = w + [0.21 * math.cos(a), 0, 0.21 * math.sin(a)]
        b.box(p, (0.028, 0.012, 0.07), X("refl_orange"))
    b.tube([(0.05, 0.07, R - 0.05), (0.02, 0.19, 0.02)], 0.009, X("steel"), 6)
    b.tube(
        bez([h + [-0.02, 0.1, 0.05], h + [0.12, 0.05, 0.10], h + [0.10, 0.02, -0.12], H0 + [0.03, 0.02, 0.0]], 14),
        0.0028,
        X("blk"),
        4,
    )
    return b


def motorbike(name, body="moto_red", accent="moto_gold", sporty=False, box=True):
    b = MB()
    R = 0.305
    A = np.array([0, 0, R])
    F = np.array([1.27, 0, R])
    X = lambda s: M[s]
    bm = X(body)
    for w, rr in ((A, 0.043), (F, 0.036)):
        b.torus(w, R - rr, rr, X("rubber"), 44, 12)
        b.torus(w, R - 2.1 * rr, 0.016, X("alloy") if sporty else X(body), 40, 6, flat=1.6)
        b.lathe([(0.05, -0.07), (0.095, -0.05), (0.095, 0.05), (0.05, 0.07)], X("alloy"), 20, w, axis="y")
        for i in range(6 if sporty else 28):
            a = i / (6 if sporty else 28) * 2 * math.pi
            q = R - 2.3 * rr
            if sporty:
                b.tube(
                    [w + [0.08 * math.cos(a), 0, 0.08 * math.sin(a)], w + [q * math.cos(a), 0, q * math.sin(a)]],
                    0.017,
                    X("blk"),
                    6,
                )
            else:
                s = 1 if i % 2 else -1
                b.tube(
                    [
                        w + [0.09 * math.cos(a + s * 0.5), 0.045 * s, 0.09 * math.sin(a + s * 0.5)],
                        w + [q * math.cos(a), 0, q * math.sin(a)],
                    ],
                    0.0022,
                    X("chrome"),
                    3,
                    False,
                    smooth=False,
                )
    guard(b, F, R + 0.02, 35, 172, bm, 0.055)
    guard(b, A, R + 0.035, 60, 175, X("blk"), 0.06)
    # forks, triple clamp, headlamp
    T = np.array([1.02, 0, 0.93])
    for s in (-1, 1):
        b.tube([F + [0, 0.085 * s, 0], F + (T - F) * 0.45 + [0, 0.085 * s, 0]], 0.024, X("alloy"), 10)
        b.tube([F + (T - F) * 0.4 + [0, 0.085 * s, 0], T + [0, 0.085 * s, 0]], 0.0165, X("chrome"), 10)
    b.box(T + [0, 0, -0.02], (0.07, 0.22, 0.04), X("blk"))
    b.ell(T + np.array([0.13, 0, -0.05]), (0.115, 0.115, 0.125), bm, 16, 10, p=0.8)
    b.lathe([(0.085, 0), (0.09, 0.012), (0.04, 0.03)], X("glass_l"), 18, T + np.array([0.215, 0, -0.05]), axis="x")
    b.box(T + np.array([0.05, 0, 0.09]), (0.11, 0.17, 0.08), X("blk"), 0, 0.8)
    for s in (-1, 1):
        P = bez(
            [
                T + [0.0, 0.05 * s, 0.05],
                T + [-0.02, 0.16 * s, 0.12],
                T + [-0.08, 0.30 * s, 0.13],
                T + [-0.15, 0.38 * s, 0.10],
            ],
            16,
        )
        b.tube(P, 0.0125, X("chrome"), 8)
        b.tube([P[-1], P[-6]], 0.0185, X("blk"), 9)
        b.tube([P[8] + [0.03, 0, 0], P[-1] + [0.045, -0.02 * s, -0.01]], 0.005, X("steel"), 5)
        b.tube([P[7], P[7] + [0.02, 0.06 * s, 0.17]], 0.005, X("blk"), 5)
        b.ell(P[7] + [0.015, 0.075 * s, 0.21], (0.012, 0.052, 0.036), X("blk"), 14, 8)
        b.ell(T + np.array([0.10, 0.17 * s, -0.05]), (0.028, 0.045, 0.028), X("refl_orange"), 10, 8)

    # tank: lofted
    def loft(cs, m, k=18, p=0.8):
        V = []
        t = np.arange(k) / k * 2 * math.pi
        sg = lambda x: np.sign(x) * np.abs(x) ** p
        for x, z, w, h in cs:
            V.append(np.c_[np.full(k, x), w * sg(np.cos(t)), z + h * sg(np.sin(t))])
        n = len(cs)
        b.add(
            np.concatenate(V),
            [
                (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
                for j in range(n - 1)
                for i in range(k)
            ]
            + [tuple(range(k)), tuple(range((n - 1) * k, n * k))],
            m,
            True,
        )

    loft(
        [
            (0.42, 0.80, 0.06, 0.045),
            (0.47, 0.815, 0.105, 0.075),
            (0.58, 0.84, 0.135, 0.10),
            (0.72, 0.86, 0.15, 0.115),
            (0.86, 0.865, 0.142, 0.11),
            (0.95, 0.86, 0.11, 0.085),
            (1.0, 0.85, 0.05, 0.05),
        ],
        bm,
    )
    for s in (-1, 1):
        b.add(
            np.array(
                [
                    (0.50, 0.128 * s, 0.82),
                    (0.66, 0.156 * s, 0.845),
                    (0.86, 0.152 * s, 0.86),
                    (0.92, 0.135 * s, 0.88),
                    (0.80, 0.153 * s, 0.90),
                    (0.62, 0.147 * s, 0.875),
                ]
            ),
            [(0, 1, 2, 3, 4, 5)],
            X(accent),
        )
    b.lathe([(0.035, 0), (0.035, 0.02), (0.02, 0.03)], X("chrome"), 14, (0.74, 0, 0.965))
    # seat, side panels, tail
    loft(
        [
            (-0.27, 0.83, 0.07, 0.03),
            (-0.22, 0.835, 0.115, 0.045),
            (0.0, 0.825, 0.135, 0.05),
            (0.22, 0.81, 0.13, 0.05),
            (0.36, 0.80, 0.115, 0.05),
            (0.45, 0.815, 0.075, 0.045),
        ],
        X("blk"),
    )
    loft(
        [(0.12, 0.855, 0.12, 0.022), (0.28, 0.845, 0.12, 0.03), (0.42, 0.83, 0.10, 0.03)],
        bm if not sporty else X("blk"),
    )
    loft(
        [
            (-0.36, 0.82, 0.035, 0.03),
            (-0.30, 0.78, 0.085, 0.06),
            (-0.1, 0.73, 0.12, 0.07),
            (0.12, 0.68, 0.13, 0.09),
            (0.32, 0.65, 0.125, 0.09),
            (0.40, 0.65, 0.08, 0.06),
        ],
        bm,
    )
    b.box((-0.38, 0, 0.80), (0.05, 0.13, 0.07), X("tail_red"))
    b.box((-0.41, 0, 0.62), (0.02, 0.2, 0.13), X("white_pl"))
    b.tube([(-0.36, 0, 0.78), (-0.42, 0, 0.56)], 0.02, X("blk"), 6)
    for s in (-1, 1):
        b.add(
            np.array(
                [(0.10, 0.142 * s, 0.62), (0.34, 0.138 * s, 0.60), (0.36, 0.13 * s, 0.70), (0.14, 0.138 * s, 0.73)]
            ),
            [(0, 1, 2, 3)],
            X(accent),
        )
    b.tube(
        bez(
            [(-0.25, 0.10, 0.86), (-0.38, 0.10, 0.90), (-0.42, 0, 0.905), (-0.38, -0.10, 0.90), (-0.25, -0.10, 0.86)],
            16,
        ),
        0.011,
        X("chrome"),
        7,
    )
    if box:
        b.box((-0.17, -0.21, 0.60), (0.36, 0.14, 0.26), bm)
        b.box((-0.17, -0.285, 0.62), (0.24, 0.01, 0.08), X("white_pl"))
        b.tube(
            [(-0.36, -0.29, 0.47), (-0.36, -0.29, 0.76), (0.03, -0.29, 0.76), (0.03, -0.29, 0.47)],
            0.008,
            X("chrome"),
            6,
        )
    # engine, exhaust, frame
    b.tube(
        bez([(1.0, 0, 0.78), (0.88, 0, 0.48), (0.62, 0, 0.27), (0.35, 0, 0.27), (0.28, 0, 0.55)], 18), 0.02, X("blk"), 8
    )
    b.tube([(1.0, 0, 0.84), (0.30, 0, 0.74), (-0.25, 0, 0.74)], 0.018, X("blk"), 8)
    b.ell((0.50, 0, 0.36), (0.17, 0.13, 0.115), X("alloy"), 18, 10, p=0.7)
    b.lathe([(0.085, -0.15), (0.09, -0.13), (0.09, 0.13), (0.085, 0.15)], X("steel"), 22, (0.58, 0, 0.35), axis="y")
    b.lathe([(0.07, -0.15), (0.07, 0.15)], X("steel"), 18, (0.40, 0, 0.37), axis="y")
    d = np.array([0.20, 0, 1.0])
    d /= np.linalg.norm(d)
    for i in range(9):
        c = np.array([0.64, 0, 0.43]) + d * 0.026 * i
        b.box(c, (0.175, 0.19, 0.0125), X("alloy"))
    b.tube([np.array([0.64, 0, 0.42]), np.array([0.64, 0, 0.42]) + d * 0.26], 0.065, X("blk"), 12)
    b.box((0.36, 0, 0.55), (0.14, 0.12, 0.10), X("blk"))
    b.tube(
        bez(
            [
                (0.76, -0.05, 0.60),
                (0.90, -0.09, 0.52),
                (0.90, -0.12, 0.32),
                (0.72, -0.14, 0.215),
                (0.3, -0.15, 0.215),
                (0.05, -0.165, 0.27),
            ],
            26,
        ),
        0.0175,
        X("chrome"),
        9,
    )
    b.tube(
        [(0.22, -0.158, 0.235), (0.05, -0.168, 0.27), (-0.12, -0.175, 0.31), (-0.40, -0.185, 0.36)],
        [0.028, 0.042, 0.044, 0.036],
        X("chrome"),
        12,
    )
    for s in (-1, 1):
        b.tube([A + [0, 0.10 * s, 0], (0.33, 0.09 * s, 0.33)], 0.017, X("blk"), 8)
        b.tube([A + [0.0, 0.12 * s, 0], (0.05, 0.12 * s, 0.70)], 0.016, X("chrome"), 8)
        b.tube([A + [0.02, 0.12 * s, 0.12], (0.047, 0.12 * s, 0.62)], 0.030, bm if not sporty else X("blk"), 10)
        b.tube([(0.42, 0.12 * s, 0.27), (0.42, 0.24 * s, 0.27)], 0.013, X("blk"), 7)
    b.box((0.17, 0.11, 0.34), (0.42, 0.02, 0.10), X("blk"))
    b.tube([(0.42, 0.08, 0.25), (0.34, 0.24, 0.03)], 0.011, X("blk"), 6)
    return b


def scooter(name):
    b = MB()
    R = 0.23
    X = lambda s: M[s]
    A = np.array([0, 0, R])
    F = np.array([1.24, 0, R])
    m = X("moto_red")
    for w in (A, F):
        b.torus(w, R - 0.048, 0.048, X("rubber"), 36, 12)
        b.lathe([(0.05, -0.05), (0.13, -0.035), (0.13, 0.035), (0.05, 0.05)], X("alloy"), 20, w, axis="y")

    def loft(cs, m, k=18, p=0.7):
        V = []
        t = np.arange(k) / k * 2 * math.pi
        sg = lambda x: np.sign(x) * np.abs(x) ** p
        for x, z, w, h in cs:
            V.append(np.c_[np.full(k, x), w * sg(np.cos(t)), z + h * sg(np.sin(t))])
        n = len(cs)
        b.add(
            np.concatenate(V),
            [
                (j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
                for j in range(n - 1)
                for i in range(k)
            ]
            + [tuple(range(k)), tuple(range((n - 1) * k, n * k))],
            m,
            True,
        )

    loft(
        [
            (-0.38, 0.68, 0.05, 0.04),
            (-0.30, 0.62, 0.13, 0.10),
            (-0.05, 0.56, 0.18, 0.15),
            (0.22, 0.50, 0.17, 0.16),
            (0.40, 0.42, 0.15, 0.11),
            (0.44, 0.36, 0.13, 0.05),
        ],
        m,
    )
    loft(
        [(-0.32, 0.76, 0.10, 0.03), (-0.1, 0.77, 0.15, 0.045), (0.2, 0.74, 0.15, 0.05), (0.42, 0.72, 0.10, 0.04)],
        X("blk"),
    )
    b.b2((0.36, -0.17, 0.27), (0.95, 0.17, 0.34), m)
    P = bez([(0.93, 0, 0.28), (1.02, 0, 0.50), (1.07, 0, 0.75), (1.03, 0, 0.98)], 14)
    V = []
    k = 11
    for i, p in enumerate(P):
        w = 0.20 + 0.02 * math.sin(i / 13 * 3.1)
        for q in np.linspace(-1, 1, k):
            V.append((p[0] + 0.11 * (1 - q * q), w * q * (1 - 0.15 * (i / 13)), p[2]))
    b.grid(np.array(V), len(P), k, m)
    V = np.array(V)
    V[:, 0] -= 0.025
    b.grid(V, len(P), k, X("blk"))
    b.add(
        np.array([(1.155, -0.08, 0.62), (1.155, 0.08, 0.62), (1.165, 0.12, 0.86), (1.165, -0.12, 0.86)]),
        [(0, 1, 2, 3)],
        X("white_pl"),
    )
    b.ell((1.06, 0, 1.02), (0.11, 0.16, 0.075), m, 16, 10, p=0.75)
    b.ell((1.15, 0, 1.02), (0.04, 0.09, 0.05), X("glass_l"), 14, 8)
    guard(b, F, R + 0.03, 25, 160, m, 0.065)
    b.tube([F + [0, 0, 0.0], (1.10, 0, 0.62)], 0.03, X("alloy"), 10)
    for s in (-1, 1):
        Q = bez([(1.02, 0.1 * s, 1.04), (0.98, 0.25 * s, 1.06), (0.92, 0.36 * s, 1.05)], 10)
        b.tube(Q, 0.018, X("blk"), 8)
        b.tube([Q[4], Q[4] + [0.0, 0.05 * s, 0.17]], 0.006, X("blk"), 5)
        b.ell(Q[4] + [0, 0.06 * s, 0.21], (0.012, 0.055, 0.035), X("blk"), 12, 8)
    b.box((-0.40, 0, 0.64), (0.04, 0.18, 0.06), X("tail_red"))
    b.ell((0.12, 0.10, 0.30), (0.24, 0.09, 0.12), X("blk"), 14, 8)
    b.tube([(0.3, 0.12, 0.25), (0.24, 0.2, 0.03)], 0.012, X("blk"), 6)
    return b


def place(col, b_or_me, name, rear, front, lean=0, R=0.35):
    rear, front = np.array(rear, float), np.array(front, float)
    d = front - rear
    z = min(zg(*rear), zg(*(rear + d / np.linalg.norm(d) * 1.15)))
    if isinstance(b_or_me, MB):
        o = b_or_me.obj(name, col)
    else:
        o = bpy.data.objects.new(name, b_or_me)
        col.objects.link(o)
    o.location = (*rear, z - 0.004)
    o.rotation_euler = (math.radians(lean), 0, math.atan2(d[1], d[0]))
    return o


def build(root):
    c = coll("05 Bicycles & motorbikes", root)
    lb = lambda *a, **k: bicycle(*a, **k)
    place(
        c,
        lb("b", "bike_blue", "bike_blue2", "grip_blue", basket=False),
        "Blue roadster (nearest)",
        (-0.59, -1.64),
        (-1.52, -0.97),
        9,
    )
    place(
        c,
        lb("b", "bike_blue", "bike_blue2", "grip_blue", basket=True),
        "Blue roadster 2",
        (-1.36, -0.40),
        (-2.3, 0.24),
        9,
    )
    pur = place(
        c,
        lb("b", "bike_purple", "bike_purple", "blk", True, True, True, False, "blk"),
        "Purple bicycle",
        (-1.02, -2.18),
        (-1.9, -1.52),
        8,
    )
    place(c, pur.data, "Purple bicycle 2", (-1.85, -0.62), (-2.72, 0.12), 8)
    red = place(
        c,
        lb("b", "bike_red", "bike_red", "blk", True, False, False, False),
        "Red bicycle",
        (-3.45, 1.72),
        (-2.72, 2.55),
        -9,
    )
    place(
        c,
        lb("b", "bike_red", "bike_red", "grip_blue", True, True, False, False),
        "Red bicycle with basket",
        (-1.93, 2.85),
        (-1.63, 1.80),
        8,
    )
    place(c, red.data, "Red bicycle 3", (-2.28, 2.35), (-2.36, 3.5), -7)
    place(c, lb("b", "blk", "blk", "blk", False, False, False), "Black bicycle", (8.45, 0.72), (7.45, 0.33), 8)
    place(c, motorbike("m"), "Red commuter motorbike", (-6.35, -0.68), (-5.76, 0.48), -7)
    sp = place(
        c, motorbike("m", "moto_red", "blk", True, False), "Motorbike by the planter", (7.75, -0.48), (8.95, -0.10), 6
    )
    place(c, sp.data, "Red motorbike far left", (-1.75, -13.9), (-0.45, -13.75), 6)
    place(c, sp.data, "Red motorbike far wall", (17.7, -6.6), (17.4, -5.4), 6)
    place(c, scooter("s"), "Red scooter", (-8.15, -3.35), (-8.25, -2.15), 6)
