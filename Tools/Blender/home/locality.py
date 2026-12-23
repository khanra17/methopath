"""Barail lanes: ground, lanes, ponds and masks. Metres, +x east, +y north, origin 23.0859 N 88.4440 E."""

import numpy as np, math

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
LOOP = np.array(
    [
        (28.0, 71.5),
        (23.9, 73.6),
        (9.3, 78.9),
        (-5.2, 83.9),
        (-19.8, 87.5),
        (-30, 88.8),
        (-36.6, 86.2),
        (-40.6, 80.1),
        (-41, 72.1),
        (-40.2, 64.8),
        (-39.3, 54.6),
        (-38.2, 44.4),
        (-39.8, 35.7),
        (-46.4, 27.7),
        (-48.8, 19.6),
        (-49.3, 9.4),
        (-48.4, -0.8),
        (-46.8, -9.5),
        (-44.6, -19.7),
        (-40.9, -28.0),
        (-32.9, -37.0),
        (-22.7, -37.9),
        (-11.1, -37.3),
        (2, -36.5),
        (15.2, -35.6),
        (26.0, -34.6),
        (29.2, -31.5),
        (29.9, -25.5),
        (31.4, -15.4),
        (35.1, -5.1),
        (40.2, 3.6),
        (45.2, 11.6),
        (50.4, 18.2),
    ]
)
MAIN = np.array(
    [
        (96, 14.8),
        (80, 14.6),
        (66, 16.8),
        (56, 19.0),
        (50.4, 20.6),
        (44.6, 25.8),
        (38.8, 33.0),
        (34.2, 41.5),
        (31.0, 50.3),
        (31.0, 58.0),
        (28.8, 66.3),
        (28.0, 71.5),
        (28.9, 77.5),
        (31.5, 88),
        (36, 104),
    ]
)
SIDE = dict(
    east=[(28.5, 75.6), (40, 74.6), (60, 73.6), (84, 76.5)],
    west=[(-41, 67.8), (-55, 67.7), (-82, 67.3)],
    southwest=[(-43.5, -25.5), (-55, -27.2), (-68, -30.0), (-90, -34)],
    southeast=[(29.2, -33.2), (35, -35.2), (42, -37.8), (50, -40.2), (62, -41)],
    north=[(-29, 89), (-31.5, 96), (-36, 108)],
    south=[(-27, -38.5), (-28.5, -50), (-27.5, -66)],
    court=[(4.9, -36), (4.8, -26), (4.5, -14)],
    fieldpath=[(33.5, 53.5), (40, 57.5), (46, 62)],
    south2=[(29.4, -36), (29.6, -50), (28.5, -60)],
)
SQ = np.array(
    [(10.6, 76.9), (27.5, 75.8), (28.2, 66.5), (24.5, 64.0), (20.5, 66.4), (14, 68.3), (10.9, 69.8)]
)  # packed-earth square before the Durga temple
POND_E = np.array(
    [
        (58, 10.4),
        (63, 9.6),
        (76, 6.0),
        (90, 4),
        (112, 2),
        (128, -20),
        (126, -46),
        (104, -58),
        (84, -52),
        (72, -46),
        (68, -38),
        (68, -27),
        (63, -24),
        (57, -25),
        (50, -29),
        (44, -31),
        (40.5, -29),
        (37.6, -23),
        (38.4, -15),
        (41, -8),
        (43.6, 0),
        (47, 5),
        (52, 9.2),
    ]
)
POND_I = np.array(
    [
        (3, 45),
        (10, 45),
        (17, 41.5),
        (23, 38.5),
        (25, 32),
        (24.5, 24),
        (22, 17),
        (19, 11),
        (12, 9.5),
        (3, 10),
        (-1.5, 13),
        (-4, 22),
        (-4.2, 31),
        (-2, 39),
    ]
)
POND_W = np.array(
    [
        (-73, -33),
        (-66, -32.5),
        (-58, -32),
        (-50, -31),
        (-47, -34),
        (-47, -41),
        (-54, -46),
        (-64, -50),
        (-72, -46),
        (-75, -39),
    ]
)
LAKE = np.array(
    [(-150, 20), (-104, 66), (-92, 82), (-78, 97), (-60, 108), (-44, 118), (-20, 132), (10, 170), (-150, 170)]
)
WATER = dict(E=(POND_E, -1.15), I=(POND_I, -1.25), W=(POND_W, -1.0), L=(LAKE, -1.6))


def poly_sd(P, Q):
    """signed distance to a closed polygon (negative inside)"""
    P = np.asarray(P, float)
    d = np.full(len(P), 1e9)
    ins = np.zeros(len(P), bool)
    n = len(Q)
    for i in range(n):
        a, b = Q[i], Q[(i + 1) % n]
        e = b - a
        t = np.clip(((P - a) @ e) / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * e, axis=1))
        c = (a[1] > P[:, 1]) != (b[1] > P[:, 1])
        x = (b[0] - a[0]) * (P[:, 1] - a[1]) / ((b[1] - a[1]) if b[1] != a[1] else 1e-9) + a[0]
        ins ^= c & (P[:, 0] < x)
    return np.where(ins, -d, d)


def line_d(P, Q):
    P = np.asarray(P, float)
    Q = np.asarray(Q, float)
    d = np.full(len(P), 1e9)
    for a, b in zip(Q[:-1], Q[1:]):
        e = b - a
        t = np.clip(((P - a) @ e) / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * e, axis=1))
    return d


def smooth(P, n=8, closed=False):
    P = np.asarray(P, float)
    Q = np.r_[P[-1:], P, P[:2]] if closed else np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]
    out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1 : i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.concatenate(out + ([] if closed else [P[-1:]]))


SW = {k: (smooth(q, 6, True), z) for k, (q, z) in WATER.items()}
SL = smooth(LOOP, 5)
SM = smooth(MAIN, 5)
LW, MW = 1.55, 2.05  # half widths of the lanes


def lanes_d(P):
    return np.minimum(line_d(P, SL) - LW, line_d(P, SM) - MW)


def base(P):
    x, y = P[:, 0], P[:, 1]
    return (
        0.10 * np.sin(x * 0.11 + 1.3) * np.cos(y * 0.09)
        + 0.06 * np.sin(x * 0.31 + y * 0.27)
        + 0.035 * np.sin(x * 0.83 - y * 0.6)
    )


def zh(x, y, lane=True):
    P = np.c_[np.ravel(x).astype(float), np.ravel(y).astype(float)]
    z = base(P)
    dl = lanes_d(P)
    z = (
        z * ss(-0.2, 3.5, dl) * 0.9
        + 0.02 * ss(0.2, 1.2, dl)
        + 0.03 * np.sin(P[:, 0] * 2.1) * np.cos(P[:, 1] * 1.7) * ss(0.3, 1.5, dl)
    )
    for k, (Q, zw) in SW.items():
        d = poly_sd(P, Q)
        w = 2.6 if k != "L" else 9.0
        t = ss(w, -1.6, d)
        z = z * (1 - t) + (zw - 1.0) * t
    for q in SIDE.values():
        d = line_d(P, q)
        z = z * ss(0.6, 2.2, d)
    z = np.where(poly_sd(P, SQ) < 0, z * 0.25, z)
    return z.reshape(np.shape(x)) if np.shape(x) else float(z[0])


def masks(P):
    """grass, grey dust, paving/cement, red-brown soil and water edge"""
    P = np.asarray(P, float)
    dl = lanes_d(P)
    x, y = P[:, 0], P[:, 1]
    n = 0.5 + 0.25 * np.sin(x * 0.37 + 1.7 * np.sin(y * 0.29)) + 0.25 * np.sin(y * 0.43 + 1.3 * np.sin(x * 0.21))
    n2 = 0.5 + 0.5 * np.sin(x * 1.7 + y * 0.9) * np.sin(y * 1.9 - x * 0.5)
    g = 0.45 + 0.55 * n
    g = g * ss(0.15, 1.3, dl) * (0.6 + 0.4 * n2)
    for q in SIDE.values():
        g = g * ss(0.75, 1.7, line_d(P, q))
    g = g * ss(-0.6, 1.2, poly_sd(P, SQ))
    red = 0.30 * n2 * (1 - n)
    for x0, x1, y0, y1, k in (
        (-40, -18, 48, 58, 0.25),
        (-20, -2, 38, 52, 0.2),
        (-17, 5, -35, -18, 0.2),
        (-57, -46, -19, -12.5, 0.0),
        (20, 30, -26, -8, 0.25),
        (1, 13, -50, -38, 0.3),
        (-2, 12, 48, 66, 0.25),
        (-30, -8, 65, 79, 0.45),
        (36, 52, 58, 66, 0.4),
        (56, 68, 24, 44, 0.45),
        (-54, -44, 60, 72, 0.4),
    ):  # swept yards around the houses
        q = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))
        g = g * (k + (1 - k) * ss(-0.5, 1.5, q))
    f = poly_sd(P, np.array([(52, 22), (40, 34), (35, 46), (37, 52), (48, 50), (56, 44), (54.6, 26)]))
    g = np.where(f < 0, np.maximum(g, 0.62 * ss(0.0, -2, f) * ss(0.2, 1.2, dl)), g)
    tone = np.clip(0.35 + 0.5 * (1 - n) + 0.4 * (1 - ss(0.0, 1.6, dl)), 0, 1)
    wet = np.zeros(len(P))
    for k, (Q, zw) in SW.items():
        d = poly_sd(P, Q)
        wet = np.maximum(wet, 1 - ss(0.1, 1.6, d))
        g = np.where((d > 0.6) & (d < 3.4), np.maximum(g, 0.85 * n2 + 0.1), g)
        g = g * ss(0.1, 0.9, d)
    return dict(
        grass=np.clip(g, 0, 1), tone=tone, cement=np.zeros(len(P)), redsoil=np.clip(red + wet * 0.55, 0, 1), wet=wet
    )


def free(P, houses, margin=0.35):
    """True where nothing is built (houses = list of (cx,cy,w,d,rot))"""
    ok = np.ones(len(P), bool)
    for cx, cy, w, d, rot in houses:
        a = math.radians(rot)
        q = (P - [cx, cy]) @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        ok &= ~((np.abs(q[:, 0]) < w / 2 + margin) & (np.abs(q[:, 1]) < d / 2 + margin))
    return ok
