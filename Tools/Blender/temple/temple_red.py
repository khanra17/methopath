import numpy as np, math
from lib import *
from mats import M
from terrain import *

Z0 = 1.13


def face(b, F, hw, out, zc, m, front):
    """decorate one wall. F(s,o,z)->xyz ; out = wall plane; zc = cornice curve"""

    def bx(s0, s1, o0, o1, z0, z1, mm=m):
        V = np.array([F(s, o, z) for z in (z0, z1) for s, o in ((s0, o0), (s1, o0), (s1, o1), (s0, o1))])
        f = [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]
        b.add(V, f, mm)

    def band(path, w, o0, o1, mm=m, off=0):
        P = np.array(path, float)
        T = nrm(np.gradient(P, axis=0))
        N = np.c_[-T[:, 1], T[:, 0]]
        a = P + N * (off - w / 2)
        c = P + N * (off + w / 2)
        n = len(P)
        V = np.array(
            [
                F(*q)
                for i in range(n)
                for q in (
                    (a[i, 0], o0, a[i, 1]),
                    (a[i, 0], o1, a[i, 1]),
                    (c[i, 0], o1, c[i, 1]),
                    (c[i, 0], o0, c[i, 1]),
                )
            ]
        )
        f = []
        for i in range(n - 1):
            f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        f += [(3, 2, 1, 0), (n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1)]
        b.add(V, f, mm)

    k = hw / 2.5
    S = np.linspace(-hw, hw, 41)
    # cornice: stepped curved mouldings + dentils
    for dz, w, o in (
        (-0.03, 0.07, 0.27),
        (-0.10, 0.06, 0.21),
        (-0.17, 0.06, 0.14),
        (-0.40, 0.045, 0.07),
        (-0.86, 0.05, 0.08),
        (-0.92, 0.03, 0.05),
    ):
        band([(s, zc(s) + dz) for s in S], w, -0.03, o)
    n = int(2 * hw / 0.135)
    for i in range(n):
        s = (i + 0.5) / n * 2 * hw - hw
        bx(s - 0.036, s + 0.036, 0, 0.15, zc(s) - 0.29, zc(s) - 0.2)
    n = int(2 * (hw - 0.5) / 0.2)
    for i in range(n):  # frieze of little niches below the eave
        s = ((i + 0.5) / n * 2 - 1) * (hw - 0.5)
        z = zc(s) - 0.63
        bx(s - 0.075, s + 0.075, 0, 0.045, z - 0.16, z + 0.16)
        bx(s - 0.045, s + 0.045, 0, 0.075, z - 0.11, z + 0.06)
        bx(s - 0.02, s + 0.02, 0, 0.09, z + 0.06, z + 0.12)
    # corner pilasters with clustered mouldings
    for sg in (-1, 1):
        a, c = sg * (hw - 0.42), sg * (hw + 0.0)
        lo, hi = min(a, c), max(a, c)
        top = min(zc(a), zc(c)) - 0.3
        bx(lo, hi, 0, 0.10, 1.05, top)
        for z in (1.18, 1.76, 2.34, 2.92):
            for q, (dz, o) in enumerate(((0, 0.15), (0.075, 0.22), (0.15, 0.17), (0.225, 0.13))):
                bx(lo - 0.03, hi + 0.03, 0, o, z + dz, z + dz + 0.055)
        bx(lo + 0.12, hi - 0.12, 0, 0.135, 1.45, top - 0.02)
        # rosette panel columns
        s0, s1 = sorted((sg * 1.46 * k, sg * 2.02 * k))
        top2 = min(zc(s0), zc(s1)) - 1.0
        for s in (s0, s1):
            bx(s - 0.025, s + 0.025, 0, 0.07, 1.08, top2 + 0.2)
        rows = max(3, int((top2 - 1.2) / 0.27))
        for r in range(rows + 1):
            bx(s0, s1, 0, 0.05, 1.12 + r * 0.27, 1.145 + r * 0.27)
        for r in range(rows):
            for q in (0.3, 0.7):
                s = s0 + (s1 - s0) * q
                z = 1.12 + (r + 0.55) * 0.27
                for a_ in range(4):
                    e = a_ * math.pi / 2
                    d = 0.052
                    bx(
                        s + d * math.cos(e) - 0.032,
                        s + d * math.cos(e) + 0.032,
                        0,
                        0.05,
                        z + d * math.sin(e) - 0.032,
                        z + d * math.sin(e) + 0.032,
                    )
                bx(s - 0.022, s + 0.022, 0, 0.075, z - 0.022, z + 0.022)
        # dentil column beside the big arch
        for r in range(17):
            z = 1.12 + r * 0.125
            s = sg * 1.27 * k
            bx(s - 0.04, s + 0.04, 0, 0.075, z, z + 0.07)
        # baluster niches beside the door
        c_ = F(sg * 0.76 * k, 0.075, 0)
        b.lathe(
            [
                (0.075, 1.08),
                (0.075, 1.16),
                (0.045, 1.2),
                (0.06, 1.38),
                (0.05, 1.5),
                (0.03, 1.56),
                (0.065, 1.6),
                (0.045, 1.7),
                (0.045, 1.86),
                (0.075, 1.9),
                (0.075, 1.96),
                (0.03, 2.06),
            ],
            m,
            12,
            c_,
        )
        bx(sg * 0.76 * k - 0.1, sg * 0.76 * k + 0.1, 0, 0.03, 1.06, 2.12)
    # big shallow arch: double frame carried on legs
    for w, zt, zs, o, th in (
        (1.40, 3.72, 3.22, 0.13, 0.10),
        (1.27, 3.60, 3.12, 0.08, 0.05),
        (1.02, 3.34, 2.86, 0.11, 0.09),
        (0.92, 3.24, 2.78, 0.06, 0.05),
    ):
        w *= k
        zt -= (1 - k) * 0.5
        zs -= (1 - k) * 0.5
        q = np.linspace(-1, 1, 31)
        band(
            [(-w, 1.05)]
            + [(-w, zs - 0.02)]
            + [(w * t, zs + (zt - zs) * (1 - abs(t) ** 2.2)) for t in q]
            + [(w, zs - 0.02), (w, 1.05)],
            th,
            0,
            o,
        )
    # cusped door arch
    hd, zs, zt = (0.36, 2.02, 2.46) if front else (0.40, 2.10, 2.62)
    a = np.linspace(0, math.pi, 15)
    for i, t in enumerate(a):  # petals
        s = -(hd + 0.115) * math.cos(t)
        z = zs + (zt - zs + 0.115) * math.sin(t)
        V = []
        k2 = 10
        for oo in (0, 0.14):
            V += [
                F(s + 0.066 * math.cos(j / k2 * 2 * math.pi), oo, z + 0.066 * math.sin(j / k2 * 2 * math.pi))
                for j in range(k2)
            ]
        b.add(
            np.array(V),
            [(j, (j + 1) % k2, k2 + (j + 1) % k2, k2 + j) for j in range(k2)] + [tuple(range(k2, 2 * k2))],
            m,
        )
    band(
        [(-hd - 0.03, 0.62)]
        + [(-(hd + 0.03) * math.cos(t), zs + (zt - zs + 0.03) * math.sin(t)) for t in a]
        + [(hd + 0.03, 0.62)],
        0.07,
        0,
        0.17,
    )
    band(
        [(-hd - 0.24, 1.05), (-hd - 0.24, zs)]
        + [(-(hd + 0.24) * math.cos(t), zs + (zt - zs + 0.25) * math.sin(t)) for t in a]
        + [(hd + 0.24, zs), (hd + 0.24, 1.05)],
        0.05,
        0,
        0.09,
    )
    # door leaf (arched) : planks
    n = 8
    for i in range(n):
        s0, s1 = -hd + 2 * hd * i / n, -hd + 2 * hd * (i + 1) / n
        sm = (s0 + s1) / 2
        bx(
            s0 + 0.004,
            s1 - 0.004,
            -0.05,
            0.02 + 0.004 * (i % 2),
            0.62,
            zs + (zt - zs) * math.sqrt(max(0, 1 - (sm / hd) ** 2)),
            M["door_green"] if front else M["void"],
        )
    if front:
        for z in (0.85, 1.5, 2.0):
            bx(-hd, hd, 0, 0.035, z, z + 0.05, M["door_green"])
    # plinth: mouldings broken by the doorway, plus steps
    for z0, z1, o in ((0.62, 0.70, 0.24), (0.70, 0.92, 0.17), (0.92, 0.99, 0.21), (0.99, 1.06, 0.26)):
        for sg in (-1, 1):
            bx(*sorted((sg * (hd + 0.08), sg * (hw + o - 0.0))), -0.02, o, z0, z1)
    bx(-hd - 0.1, hd + 0.1, 0, 0.36, 0.56, 0.63)
    bx(-hd - 0.22, hd + 0.02, 0, 0.95, -0.02, 0.2)
    bx(-hd - 0.12, hd + 0.02, 0, 0.68, 0.2, 0.4)
    if front:
        bx(-1.86, -1.46, 0, 0.275, 0.62, 0.88, M["marble"])


def plain_face(b, F, hw, zc, m, door=False):
    """the smoother walls: bowed cornice, corner mouldings; the west one has the trefoil arch over double doors"""

    def bx(s0, s1, o0, o1, z0, z1, mm=m):
        V = np.array([F(s, o, z) for z in (z0, z1) for s, o in ((s0, o0), (s1, o0), (s1, o1), (s0, o1))])
        b.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], mm)

    def band(path, w, o0, o1, mm=m):
        P = np.array(path, float)
        T = nrm(np.gradient(P, axis=0))
        N = np.c_[-T[:, 1], T[:, 0]]
        a = P - N * w / 2
        c = P + N * w / 2
        n = len(P)
        V = np.array(
            [
                F(*q)
                for i in range(n)
                for q in (
                    (a[i, 0], o0, a[i, 1]),
                    (a[i, 0], o1, a[i, 1]),
                    (c[i, 0], o1, c[i, 1]),
                    (c[i, 0], o0, c[i, 1]),
                )
            ]
        )
        f = []
        for i in range(n - 1):
            f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        b.add(V, f + [(3, 2, 1, 0), (n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1)], mm)

    S = np.linspace(-hw, hw, 41)
    for dz, w, o in (
        (-0.03, 0.07, 0.27),
        (-0.10, 0.06, 0.21),
        (-0.17, 0.06, 0.14),
        (-0.40, 0.05, 0.09),
        (-0.50, 0.035, 0.05),
    ):
        band([(s, zc(s) + dz) for s in S], w, -0.03, o)
    n = int(2 * hw / 0.125)
    for i in range(n):
        s = (i + 0.5) / n * 2 * hw - hw
        bx(s - 0.03, s + 0.03, 0, 0.16, zc(s) - 0.32, zc(s) - 0.2)
    for sg in (-1, 1):
        lo, hi = sorted((sg * (hw - 0.40), sg * hw))
        top = min(zc(lo), zc(hi)) - 0.3
        bx(lo, hi, 0, 0.08, 1.0, top)
        for z in (1.06, 1.62, 2.22, 2.86):
            for q, (dz, o) in enumerate(((0, 0.13), (0.07, 0.20), (0.14, 0.24), (0.21, 0.16), (0.28, 0.11))):
                bx(lo - 0.03, hi + 0.03, 0, o, z + dz, z + dz + 0.05)
    for z0, z1, o in ((0.62, 0.72, 0.24), (0.72, 0.92, 0.15), (0.92, 1.0, 0.19)):
        for sg in ((-1, 1) if door else (0,)):
            if sg:
                bx(*sorted((sg * 0.66, sg * (hw + o))), -0.02, o, z0, z1)
            else:
                bx(-hw - o, hw + o, -0.02, o, z0, z1)
    q = np.linspace(-1, 1, 25)
    if not door:
        for w, zt, zs, o, th in ((1.28, 3.55, 3.05, 0.07, 0.07), (1.12, 3.40, 2.92, 0.045, 0.05)):
            band(
                [(-w, 1.0), (-w, zs)]
                + [(w * t, zs + (zt - zs) * (1 - abs(t) ** 2.2)) for t in q]
                + [(w, zs), (w, 1.0)],
                th,
                0,
                o,
            )
        return
    H = 2.72
    hd = 0.52
    # outer frame with small raised flowers, inner frame
    for w, zt, zs, o, th in ((1.30, 3.74, 3.42, 0.05, 0.05), (1.02, 3.62, 3.30, 0.09, 0.07)):
        band(
            [(-w, 1.0), (-w, zs)] + [(w * t, zs + (zt - zs) * (1 - abs(t) ** 2.6)) for t in q] + [(w, zs), (w, 1.0)],
            th,
            0,
            o,
        )
    r = np.random.default_rng(8)

    def flower(s, z, R=0.055):
        for a in range(6):
            t = a * math.pi / 3
            c_ = F(s + R * math.cos(t), 0.03, z + R * math.sin(t))
            b.ell(c_, (0.035, 0.035, 0.035), m, 7, 5)
        b.ell(F(s, 0.05, z), (0.032, 0.032, 0.032), m, 7, 5)

    for sg in (-1, 1):
        for i in range(8):
            flower(sg * 1.16, 1.30 + i * 0.275 + r.normal() * 0.01, 0.05)
    for t in np.linspace(-0.82, 0.82, 8):
        flower(1.16 * t, 3.52 + 0.17 * (1 - abs(t) ** 2.4), 0.042)

    # trefoil arch: outline of three lobes ending in a small point
    def tre(k, up):
        L = [(-0.66 * k, H - 0.34)] + [(-0.66 * k, H - 0.02 + up)]
        A = []
        for c_, zc_, R, a0, a1 in (
            (-0.36, H + 0.10, 0.30, 180, 62),
            (0.0, H + 0.36, 0.33, 152, 28),
            (0.36, H + 0.10, 0.30, 118, 0),
        ):
            A += [
                (c_ * k + R * k * math.cos(math.radians(a)), zc_ + up + R * k * math.sin(math.radians(a)))
                for a in np.linspace(a0, a1, 11)
            ]
        return L + A + [(0.66 * k, H - 0.02 + up), (0.66 * k, H - 0.34)]

    band(tre(1.12, 0.02), 0.085, 0, 0.13)
    band(tre(0.94, 0.02), 0.05, 0, 0.07)
    for sg in (-1, 1):
        bx(*sorted((sg * 0.61, sg * 0.80)), 0, 0.15, H - 0.40, H - 0.30)
        bx(*sorted((sg * 0.62, sg * 0.78)), 0, 0.10, 0.66, H - 0.40)
    b.ell(F(0, 0.07, H + 0.30), (0.05, 0.05, 0.065), M["white_pl"], 12, 8)
    # door frame, one leaf open and one ajar, dim room with the small grille window behind
    G = M["door_green"]
    for sg in (-1, 1):
        bx(*sorted((sg * hd, sg * (hd + 0.075))), -0.10, 0.05, 0.62, H)
    bx(-hd - 0.075, hd + 0.075, -0.10, 0.05, H - 0.075, H)

    def leaf(hs, ang):
        c_, s_ = math.cos(ang), math.sin(ang)
        w = hd - 0.01

        def at(a, o, z):
            return F(hs * (hd - 0.005 - a * c_ - o * s_), -0.06 - a * s_ + o * c_, z)

        def lb(a0, a1, o0, o1, z0, z1, mm=G):
            V = np.array([at(a, o, z) for z in (z0, z1) for a, o in ((a0, o0), (a1, o0), (a1, o1), (a0, o1))])
            b.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], mm)

        lb(0, w, 0, 0.035, 0.64, H - 0.08)
        for z in (0.72, 1.28, 1.86, 2.44):
            lb(0.03, w - 0.03, -0.018, 0.053, z, z + 0.09)
        for a in (0.02, w - 0.09):
            lb(a, a + 0.07, -0.018, 0.053, 0.64, H - 0.08)

    leaf(1, math.radians(78))
    leaf(-1, math.radians(70))
    for i, (w, z0, z1) in enumerate(((0.80, 0.42, 0.60), (0.86, 0.21, 0.42), (0.92, -0.02, 0.21))):
        bx(-w + 0.14 * (2 - i) * 0.0, w, 0, 0.40 + 0.30 * i, z0, z1)


def rails(b, xs, A, B, m, h=0.92, n=3):
    """bright steel handrail on each side: A top, B bottom as (y,z)"""
    for x in xs:
        a, c = np.array([x, *A]), np.array([x, *B])
        up = np.array([0, 0, h])
        d = (c - a) / np.linalg.norm(c - a)
        P = (
            [a + [0, 0, 0.02], a + up * 0.86, a + up + d * 0.10]
            + [a + up + (c - a) * t for t in (0.3, 0.6, 0.9)]
            + [c + up * 0.97, c + up * 0.80 + d * 0.05, c + [0, 0, 0.02]]
        )
        Q = np.concatenate([[P[0]], bez(P[1:-1], 30), [P[-1]]])
        b.tube(Q, 0.024, m, 10)
        for t in np.linspace(0, 1, n + 1)[1:-1]:
            q = a + (c - a) * t
            b.tube([q, q + up], 0.019, m, 8)
        for q in (a, c):
            b.lathe([(0.05, 0), (0.05, 0.012), (0.03, 0.02)], m, 12, q)
        if n > 2:
            b.tube([a + up * 0.5, c + up * 0.5], 0.012, m, 6)


def curved_roof(b, hw, hd, over, zcF, zcS, ztop, rx, ry, m, nk=16, ns=25, p=0.88, ridge=0.0):
    """char-chala: four convex curved slopes with bowed eaves"""
    kk = np.linspace(0, 1, nk)
    ss_ = np.linspace(-1, 1, ns)
    for ax_ in (0, 1):
        for sg in (-1, 1):
            V = [
                (
                    (s * (hw + over), sg * (hd + over), zcF(s * hw) - 0.075)
                    if ax_ == 0
                    else (sg * (hw + over), s * (hd + over), zcS(s * hd) - 0.075)
                )
                for s in ss_
            ]
            for k in kk:
                fx = (hw + over) * (1 - k) + rx * k
                fy = (hd + over) * (1 - k) + ry * k
                g = math.sin(k * math.pi / 2) ** p
                for s in ss_:
                    zc = zcF(s * hw) if ax_ == 0 else zcS(s * hd)
                    z = zc + 0.03 + (ztop - zc) * g + ridge * k * (1 - s * s)
                    V.append((s * fx, sg * fy, z) if ax_ == 0 else (sg * fx, s * fy, z))
            b.grid(np.array(V), nk + 1, ns, m, flip=(sg < 0) == (ax_ == 0) if ax_ == 0 else sg < 0)
            U_ = []
            for q in (over, -0.03):
                U_ += [
                    (
                        (s * (hw + q), sg * (hd + q), zcF(s * hw) - 0.072)
                        if ax_ == 0
                        else (sg * (hw + q), s * (hd + q), zcS(s * hd) - 0.072)
                    )
                    for s in ss_
                ]
            b.grid(np.array(U_), 2, ns, m)
    b.box((0, 0, ztop - 0.02), (2 * rx + 0.1, 2 * ry + 0.1, 0.1), m)


def body(b, hw, hd, zcF, zcS, m, n=33, west_door=None):
    for ax_, h, o, zc in ((0, hw, hd, zcF), (1, hd, hw, zcS)):
        for sg in (-1, 1):
            if west_door and ax_ == 1 and sg < 0:  # wall with a real opening for the double doors
                dw, z0, z1 = west_door
                for lo_, hi_, k, dr in ((-h, -dw, 13, 0), (-dw, dw, 9, 1), (dw, h, 13, 0)):
                    s = np.linspace(lo_, hi_, k)
                    for za, zb in (((-0.05, z0), (z1, None)) if dr else ((-0.05, None),)):
                        b.grid(
                            np.array([(-o, q, za) for q in s] + [(-o, q, zc(q) if zb is None else zb) for q in s]),
                            2,
                            k,
                            m,
                            smooth=False,
                        )
                continue
            s = np.linspace(-h, h, n)
            lo = [(q, sg * o, -0.05) if ax_ == 0 else (sg * o, q, -0.05) for q in s]
            hi = [(q, sg * o, zc(q)) if ax_ == 0 else (sg * o, q, zc(q)) for q in s]
            b.grid(np.array(lo + hi), 2, n, m, smooth=False, flip=(sg > 0) == (ax_ == 0) if ax_ == 0 else sg > 0)


def build(root):
    c = coll("02 Red terracotta temple", root)
    o = (*PLC, 0)
    # octagonal platform
    b = MB()
    b.prism(octa(5.9, 5.05, 3.3), 0.62, Z0 - 0.001, M["red_paint"], M["plat_top"])
    b.prism(octa(6.0, 5.15, 3.33), -0.2, 0.62, M["cement"])
    b.prism(octa(5.93, 5.08, 3.31), Z0 - 0.07, Z0 + 0.012, M["red_paint"], M["plat_top"])
    b.obj("Octagonal platform", c, o, TH, bevel=0.015)
    # front stairs with sloping side walls  (local: x along front, y outward)
    b = MB()
    xc, w = -0.35, 1.08
    y0 = 5.05
    n = 8
    run, rise = 0.285, Z0 / 8.0
    for i in range(n):
        b.b2(
            (xc - w / 2 - (0.16 if i > 5 else 0), y0, -0.2),
            (xc + w / 2 + (0.16 if i > 5 else 0), y0 + (i + 1) * run, Z0 - i * rise - rise * 0.0 - 0.03),
            M["cement"],
        )
        b.b2(
            (xc - w / 2 - (0.18 if i > 5 else 0), y0 + i * run - 0.02, Z0 - i * rise - 0.035),
            (xc + w / 2 + (0.18 if i > 5 else 0), y0 + (i + 1) * run + 0.025, Z0 - i * rise),
            M["step_top"],
        )
    for sg in (-1, 1):
        x0, x1 = sorted((xc + sg * (w / 2), xc + sg * (w / 2 + 0.17)))
        L = 6 * run
        ye = y0 + L
        P = [(y0 - 0.05, -0.2), (ye, -0.2), (ye, 0.33), (y0 - 0.05, Z0 + 0.10)]
        Vv = np.array([(x, y, z) for x in (x0, x1) for y, z in P])
        b.add(Vv, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M["red_paint"])
        P = [(y0 - 0.05, Z0 + 0.10), (ye + 0.02, 0.33), (ye + 0.02, 0.38), (y0 - 0.05, Z0 + 0.15)]
        e = 0.025
        Vv = np.array([(x, y, z) for x in (x0 - e, x1 + e) for y, z in P])
        b.add(Vv, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M["red_roof"])
        if sg < 0:
            b.b2((x0 - 0.09, ye - 0.02, -0.2), (x1 + 0.05, ye + 0.36, 0.40), M["red_paint"])
            b.b2((x0 - 0.12, ye - 0.05, 0.40), (x1 + 0.08, ye + 0.39, 0.45), M["red_roof"])
    rails(
        b,
        (xc - w / 2 - 0.085, xc + w / 2 + 0.085),
        (y0 + 0.12, Z0 + 0.12),
        (y0 + 6 * run - 0.10, 0.42),
        M["steel_rail"],
    )
    b.obj("Front stairs", c, o, TH, bevel=0.014)
    # side stairs on the right (descend toward -x)
    b = MB()
    x0 = -5.9
    yc = 0.0
    w = 2.0
    n = 7
    run = 0.31
    for i in range(n):
        b.b2((x0, yc - w / 2, -0.2), (x0 - (i + 1) * run, yc + w / 2, Z0 - i * Z0 / n - 0.03), M["red_paint"])
        b.b2(
            (x0 - i * run + 0.02, yc - w / 2, Z0 - i * Z0 / n - 0.035),
            (x0 - (i + 1) * run - 0.02, yc + w / 2, Z0 - i * Z0 / n),
            M["step_top"],
        )
    X1 = x0 - n * run + 0.1
    for sg in (-1, 1):
        for k, (e0, e1, h_) in enumerate(
            ((0, 0.30, 0.06), (0.05, 0.25, 0.12), (0.10, 0.20, 0.17))
        ):  # stepped ridge profile of the side walls
            ya, yb = sorted((yc + sg * (w / 2 + e0), yc + sg * (w / 2 + e1)))
            P = [(x0 + 0.05, -0.2), (X1, -0.2), (X1, 0.10 + h_), (x0 + 0.05, Z0 + h_)]
            Vv = np.array([(x, y, z) for y in (ya, yb) for x, z in P])
            b.add(
                Vv,
                [(3, 2, 1, 0), (4, 5, 6, 7), (1, 5, 4, 0), (2, 6, 5, 1), (3, 7, 6, 2), (0, 4, 7, 3)],
                M["red_paint"] if k == 0 else M["red_roof"],
            )
    b.frame(np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]))
    rails(b, (-w / 2 - 0.15, w / 2 + 0.15), (-x0 + 0.15, Z0 + 0.14), (-X1 - 0.15, 0.26), M["steel_rail"])
    b.frame()
    b.obj("Side stairs", c, o, TH, bevel=0.014)
    # temple body
    HW, HD = 2.5, 2.05
    zF = lambda s: 3.42 + 1.40 * (1 - abs(np.clip(s / HW, -1, 1)) ** 2.05)
    zS = lambda s: 3.42 + 1.02 * (1 - abs(np.clip(s / HD, -1, 1)) ** 2.05)
    b = MB()
    m = M["red_plaster"]
    body(b, HW, HD, zF, zS, m, west_door=(0.52, 0.62, 2.72))
    face(b, lambda s, q, z: (s, HD + q, z), HW, HD, zF, m, True)
    plain_face(b, lambda s, q, z: (-s, -HD - q, z), HW, zF, m)
    plain_face(b, lambda s, q, z: (-HW - q, -s, z), HD, zS, m, True)
    plain_face(b, lambda s, q, z: (HW + q, s, z), HD, zS, m)
    for z0, z1, e in ((-0.02, 0.30, 0.36), (0.30, 0.42, 0.30), (0.42, 0.62, 0.26)):
        b.b2((-HW - e, -HD - e, z0), (HW + e, HD + e, z1), m)
    b.obj("Temple body", c, (PLC[0], PLC[1], Z0), TH, bevel=0.008, seg=1)
    b = MB()
    k_ = M["maroon"]
    X0, X1_, Y_ = -HW + 0.12, 1.3, 1.25
    b.b2((X0, -Y_, 0.50), (X1_, Y_, 0.62), M["hall_floor"])  # the dim room behind the west door
    b.b2((X0, Y_, 0.6), (X1_, Y_ + 0.05, 3.2), k_)
    b.b2((X0, -Y_ - 0.05, 0.6), (X1_, -Y_, 3.2), k_)
    b.b2((X0, -Y_, 3.2), (X1_, Y_, 3.25), k_)
    b.b2((X1_, -Y_, 0.6), (X1_ + 0.05, Y_, 3.2), k_)
    for sg in (-1, 1):
        b.b2((-HW + 0.02, sg * 0.56, 0.6), (X0, sg * Y_, 3.2), k_)
    b.b2((-HW + 0.02, -0.56, 2.75), (X0, 0.56, 3.2), k_)
    b.b2((X1_ - 0.03, -0.24, 1.0), (X1_ - 0.01, 0.24, 1.75), M["bulb_dim"])
    [
        b.b2((X1_ - 0.06, y - 0.012, 1.0), (X1_ - 0.03, y + 0.012, 1.75), M["white_wash"])
        for y in np.linspace(-0.24, 0.24, 8)
    ]
    [b.b2((X1_ - 0.06, -0.28, z - 0.02), (X1_ - 0.03, 0.28, z + 0.02), M["white_wash"]) for z in (1.0, 1.37, 1.75)]
    b.lathe(
        [(0.05, 0.62), (0.13, 0.68), (0.17, 0.78), (0.13, 0.88), (0.07, 0.92), (0.10, 0.96)],
        M["brass"],
        20,
        (0.55, 0.0, 0),
    )
    b.ell((0.55, 0, 1.04), (0.085, 0.085, 0.10), M["bark_near"], 12, 8)
    for a in range(5):
        t = a * 1.2566
        b.ell(
            (0.55 + 0.09 * math.cos(t), 0.09 * math.sin(t), 1.0), (0.09, 0.035, 0.012), M["leaf_mid"], 8, 4, M=rotz(t)
        )
    b.obj("Room behind the west door", c, (PLC[0], PLC[1], Z0), TH)
    b = MB()
    r = M["red_roof"]
    RX, RY, ZT = 1.30, 0.86, 6.32
    curved_roof(b, HW, HD, 0.29, zF, zS, ZT, RX, RY, r, 20, 29, 0.80)
    b.obj("Lower curved roof", c, (PLC[0], PLC[1], Z0), TH, merge=True)
    # upper storey
    b = MB()
    hw, hd = 1.24, 0.80
    uF = lambda s: 0.62 + 0.36 * (1 - abs(np.clip(s / hw, -1, 1)) ** 2.1)
    uS = lambda s: 0.62 + 0.29 * (1 - abs(np.clip(s / hd, -1, 1)) ** 2.1)
    body(b, hw, hd, uF, uS, m, 17)
    for ax_, h, o_, zc in ((0, hw, hd, uF), (1, hd, hw, uS)):
        for sg in (-1, 1):
            F = (
                (lambda s, q, z, sg=sg, o_=o_: (s, sg * (o_ + q), z))
                if ax_ == 0
                else (lambda s, q, z, sg=sg, o_=o_: (sg * (o_ + q), s, z))
            )
            for i in range(15):
                s = (i + 0.5) / 15 * 2 * h - h
                q = np.array(F(s, 0.03, zc(s) - 0.13))
                b.box(q, (0.06, 0.1, 0.07) if ax_ == 0 else (0.1, 0.06, 0.07), m)
            for s in (-0.0,):  # small arched openings
                for q_, w_, mm in ((0.02, 0.15, m), (0.035, 0.095, M["void"])):
                    A = np.linspace(0, math.pi, 9)
                    P = (
                        [(s - w_, 0.12)]
                        + [(s - w_ * math.cos(t), 0.34 + w_ * 1.2 * math.sin(t)) for t in A]
                        + [(s + w_, 0.12)]
                    )
                    Vv = np.array([F(x, q_, z) for x, z in P])
                    f = tuple(range(len(P)))
                    b.add(Vv, [f, f[::-1]], mm)
            for q in (-1, 1):
                p = np.array(F(q * (h - 0.08), 0.0, 0.24))
                b.box(p, (0.2, 0.2, 0.56), m)
    b.obj("Upper storey", c, (PLC[0], PLC[1], Z0 + ZT - 0.02), TH)
    b = MB()
    curved_roof(b, hw, hd, 0.13, uF, uS, 1.93, 0.20, 0.08, r, 16, 21, 0.72, 0.0)
    for x, h_ in ((-0.0, 0.98), (-0.42, 0.5), (0.42, 0.5)):
        z = 1.84 if x == 0 else 1.72
        b.lathe(
            [(0.07, 0), (0.09, 0.05), (0.05, 0.1), (0.075, 0.17), (0.03, 0.24), (0.012, 0.3), (0.010, h_)],
            M["iron"],
            10,
            (x, 0, z),
        )
        if x == 0:
            b.tube(
                bez(
                    [
                        (-0.13, 0, z + h_ - 0.02),
                        (-0.12, 0, z + h_ - 0.16),
                        (0, 0, z + h_ - 0.22),
                        (0.12, 0, z + h_ - 0.16),
                        (0.13, 0, z + h_ - 0.02),
                    ],
                    16,
                ),
                0.009,
                M["iron"],
                5,
            )
            b.tube([(0, 0, z + h_ - 0.25), (0, 0, z + h_ + 0.06)], 0.009, M["iron"], 5)
    b.obj("Upper roof & trident", c, (PLC[0], PLC[1], Z0 + ZT - 0.02), TH)

    # iron incense and candle tray beside the west stairs, water bucket
    b = MB()
    I = M["iron"]
    ox, oy = -6.95, 2.4
    for x in (-0.85, 0.85):
        for y in (-0.24, 0.24):
            b.b2((x - 0.02, y - 0.02, -0.2), (x + 0.02, y + 0.02, 0.78), I)
    b.b2((-0.92, -0.30, 0.78), (0.92, 0.30, 0.80), I)
    for y in (-0.30, 0.28):
        b.b2((-0.92, y, 0.80), (0.92, y + 0.02, 0.96), I)
    for x in (-0.92, 0.90):
        b.b2((x, -0.30, 0.80), (x + 0.02, 0.30, 0.96), I)
    b.b2((-0.89, -0.27, 0.80), (0.89, 0.27, 0.90), M["ash"])
    r = np.random.default_rng(3)
    for i in range(26):
        x, y = r.uniform(-0.8, 0.8), r.uniform(-0.2, 0.2)
        b.tube(
            [(x, y, 0.88), (x + r.normal() * 0.03, y + r.normal() * 0.03, 0.90 + r.uniform(0.05, 0.16))],
            0.004,
            M["marigold" if i % 3 else "hibiscus"],
            4,
        )
    for i in range(9):
        x, y = r.uniform(-0.8, 0.8), r.uniform(-0.2, 0.2)
        b.lathe([(0.022, 0.89), (0.03, 0.915), (0.018, 0.915)], M["clay"], 8, (x, y, 0))
    p = PLC + ox * U + oy * V
    b.obj("Incense tray", c, (*p, zg(*p)), TH + math.pi / 2)
    b = MB()
    b.lathe(
        [(0.125, 0), (0.165, 0.32), (0.18, 0.32), (0.18, 0.345), (0.155, 0.345), (0.118, 0.02)],
        M["bucket_red"],
        24,
        caps=False,
    )
    b.lathe([(0.118, 0.02), (0.0, 0.02)], M["bucket_red"], 24, caps=False)
    t = np.linspace(0, math.pi, 12)
    b.tube(np.c_[0.17 * np.cos(t), 0.16 * np.sin(t), 0.33 - 0.05 * np.sin(t)], 0.005, M["steel"], 5)
    p = PLC - 8.6 * U + 1.55 * V
    b.obj("Red bucket", c, (*p, zg(*p)))
