"""Village plants that the temple file does not have: banana, papaya, taro, bamboo. Leaves carry the same attributes the leaf material uses ('rnd')."""

import numpy as np, math
from lib import bez
from mats import M


def tb(b, P, r0, r1, m, k):
    b.tube(P, np.linspace(r0, r1, len(P)), m, k)


def blade(
    b,
    p0,
    az,
    el,
    L,
    w,
    droop,
    m,
    rnd,
    n=7,
    fold=0.18,
    tear=0,
    r=None,
    wid=lambda t: np.sin(np.clip(t * 1.02 + 0.03, 0, 1) * np.pi) ** 0.6,
):
    """long leaf: two halves folded along a drooping midrib"""
    t = np.linspace(0, 1, n + 1)
    a = el - droop * t**1.35
    ds = L / n
    P = np.zeros((n + 1, 3))
    d = np.array([math.cos(az), math.sin(az)])
    x = np.r_[0, np.cumsum(np.cos(a[:-1]) * ds)]
    z = np.r_[0, np.cumsum(np.sin(a[:-1]) * ds)]
    P = np.c_[p0[0] + d[0] * x, p0[1] + d[1] * x, p0[2] + z]
    sd = np.array([-d[1], d[0], 0])
    nn = np.c_[-np.sin(a) * d[0], -np.sin(a) * d[1], np.cos(a)]
    ww = wid(t) * w / 2
    for sg in (-1, 1):
        E = P + sd * sg * ww[:, None] + nn * (fold * ww)[:, None]
        V = np.empty((2 * (n + 1), 3))
        V[0::2] = P
        V[1::2] = E
        F = [
            (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if sg < 0 else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
            for i in range(n)
        ]
        b.add(V, F, m, True, np.repeat(np.clip(rnd + 0.10 * t, 0, 1), 2))


def banana(b, x, y, z, s=1.0, seed=0):
    r = np.random.default_rng(seed)
    for k in range(int(r.integers(2, 5))):
        q = np.array([x + r.normal() * 0.38 * s, y + r.normal() * 0.38 * s, z - 0.05])
        h = s * r.uniform(1.3, 2.7)
        ln = r.normal(0, 0.07, 2)
        top = q + [ln[0] * h, ln[1] * h, h]
        b.q = r.random()
        tb(b, bez([q, (q + top) / 2, top], 6), 0.13 * s, 0.065 * s, M["banana_stem"], 8)
        for i in range(int(r.integers(6, 10))):
            blade(
                b,
                top - [0, 0, 0.03 * i * s],
                i * 2.4 + r.random() * 0.5,
                r.uniform(0.85, 1.35),
                s * r.uniform(1.5, 2.4),
                s * r.uniform(0.48, 0.66),
                r.uniform(1.4, 2.3),
                M["leaf_banana"],
                r.uniform(0.25, 0.9),
                9,
            )
        for i in range(3):
            blade(
                b,
                top - [0, 0, 0.25 * s],
                i * 2.1 + r.random(),
                -0.5,
                s * 1.2,
                s * 0.3,
                1.2,
                M["leaf_dry"],
                r.random(),
                5,
            )


def papaya(b, x, y, z, s=1.0, seed=0):
    r = np.random.default_rng(seed)
    h = s * r.uniform(2.4, 3.8)
    p = np.array([x, y, z - 0.05])
    top = p + [r.normal() * 0.12, r.normal() * 0.12, h]
    b.q = 0.5
    tb(b, bez([p, (p + top) / 2, top], 7), 0.085 * s, 0.045 * s, M["bark_papaya"], 8)
    for i in range(20):
        az = i * 2.4
        el = r.uniform(-0.1, 0.95)
        L = s * r.uniform(0.6, 0.9)
        q = top - [0, 0, 0.022 * i * s]
        e = q + L * np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        b.tube([q, e], 0.010 * s, M["banana_stem"], 4)
        for j in range(7):
            blade(
                b,
                e,
                az + (j - 3) * 0.62,
                0.1 - 0.15 * abs(j - 3) * 0.5,
                s * r.uniform(0.26, 0.34),
                s * 0.13,
                0.7,
                M["leaf_banana"],
                r.uniform(0.35, 0.8),
                3,
                wid=lambda t: np.sin(np.clip(t * 0.9 + 0.1, 0, 1) * np.pi) ** 0.8,
            )
    for i in range(7):
        a = i * 2.4
        b.ell(
            top + [math.cos(a) * 0.13 * s, math.sin(a) * 0.13 * s, -0.22 * s - 0.05 * (i % 3)],
            (0.075 * s, 0.075 * s, 0.12 * s),
            M["fruit_green"],
            8,
            6,
        )


def taro(b, x, y, z, s=1.0, seed=0):
    r = np.random.default_rng(seed)
    for i in range(int(r.integers(5, 9))):
        a = r.random() * 6.28
        h = s * r.uniform(0.35, 0.75)
        e = np.array([x + math.cos(a) * h * 0.45, y + math.sin(a) * h * 0.45, z + h])
        b.tube(
            bez([(x, y, z - 0.03), (x + math.cos(a) * h * 0.1, y + math.sin(a) * h * 0.1, z + h * 0.6), e], 4),
            0.010 * s,
            M["banana_stem"],
            4,
        )
        blade(
            b,
            e - [math.cos(a) * 0.1 * s, math.sin(a) * 0.1 * s, -0.03 * s],
            a,
            -0.35,
            s * r.uniform(0.34, 0.52),
            s * r.uniform(0.30, 0.42),
            0.6,
            M["leaf_banana"],
            r.uniform(0.1, 0.6),
            4,
            wid=lambda t: np.clip(1.25 * (1 - t) ** 0.75 * np.minimum(1, t * 6 + 0.35), 0, 1),
        )


def bamboo(b, x, y, z, s=1.0, seed=0, n=26):
    r = np.random.default_rng(seed)
    for k in range(n):
        a = r.random() * 6.28
        q = np.array([x + math.cos(a) * r.random() * 0.85 * s, y + math.sin(a) * r.random() * 0.85 * s, z - 0.1])
        h = s * r.uniform(6.0, 9.5)
        o = r.uniform(0.8, 2.8) * s
        top = q + [math.cos(a) * o, math.sin(a) * o, h]
        mid = q + [math.cos(a) * o * 0.18, math.sin(a) * o * 0.18, h * 0.62]
        P = bez([q, mid, top], 10)
        b.q = r.random()
        tb(b, P, 0.042 * s, 0.010 * s, M["bamboo_stem"], 6)
        for j in range(4, len(P)):
            for i in range(3 if j < 8 else 5):
                az = r.random() * 6.28
                c = P[j] + r.normal(0, 0.12, 3)
                L = r.uniform(0.4, 0.9) * s
                tw = c + [math.cos(az) * L, math.sin(az) * L, -0.12 * L]
                for g in range(7):
                    t = r.random()
                    blade(
                        b,
                        c + (tw - c) * t,
                        az + r.normal() * 0.9,
                        r.uniform(-0.9, 0.2),
                        s * r.uniform(0.24, 0.38),
                        0.045 * s,
                        0.5,
                        M["leaf_bamboo"],
                        r.random(),
                        2,
                        wid=lambda t: np.array([0.25, 1.0, 0.0])[: len(t)],
                    )


def weed(b, x, y, z, s=1.0, seed=0, spread=0.32, hh=0.38, n=46):
    """knee-high broad-leaved weeds and creepers"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.random() * 6.28
        d = spread * math.sqrt(r.random())
        h = hh * r.uniform(0.15, 1.0) * (1.15 - d / spread * 0.6)
        p = np.array([x + math.cos(a) * d, y + math.sin(a) * d, z + h]) * 1.0
        blade(
            b,
            p * [s, s, s],
            a + r.normal() * 0.8,
            r.uniform(-0.1, 0.7),
            s * r.uniform(0.09, 0.17),
            s * r.uniform(0.06, 0.11),
            0.8,
            M["leaf_weed"],
            r.random(),
            2,
            wid=lambda t: np.array([0.35, 1.0, 0.0])[: len(t)],
        )
        if i % 5 == 0:
            b.tube([(x * s, y * s, z), tuple(p * s)], 0.004 * s, M["banana_stem"], 3, caps=False)


def mats_():
    import mats

    mats.leafmat("leaf_weed", [(0.0, (60, 86, 34)), (0.55, (96, 124, 48)), (1.0, (150, 164, 78))], 0.4, 0.5, False)
    mats.leafmat("leaf_banana", [(0.0, (74, 104, 40)), (0.55, (122, 158, 60)), (1.0, (176, 190, 92))], 0.5, 0.4, False)
    mats.leafmat("leaf_bamboo", [(0.0, (84, 108, 46)), (0.6, (138, 158, 74)), (1.0, (196, 188, 110))], 0.45, 0.5, False)
    mats.simple("banana_stem", (142, 150, 92), 0.6)
    mats.simple("bark_papaya", (158, 146, 122), 0.9)
    mats.simple("fruit_green", (98, 140, 56), 0.5)
    mats.simple("bamboo_stem", (140, 146, 84), 0.55)
