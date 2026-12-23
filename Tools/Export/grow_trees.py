"""Grow trees by space colonisation around hand-traced trunks/limbs -> npz (wood + leaves)."""

import os, sys, time, numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def blob(rng, c, r, n, shell=0.35):
    """points in ellipsoid, biased to the outer shell"""
    d = nrm(rng.normal(size=(n, 3)))
    rad = rng.random(n) ** shell
    return np.array(c) + d * rad[:, None] * np.array(r)


def polyres(P, step):
    P = np.array(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    # catmull style smoothing by cubic interpolation when enough points
    if len(P) > 3:
        from scipy.interpolate import PchipInterpolator as I

        return np.stack([I(s, P[:, k])(t) for k in range(3)], 1)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)


def grow(rng, limbs, attr, step=0.25, di=3.0, dk=0.45, maxit=260, up=0.08, jit=0.25):
    """limbs: list of (attach_index_or_None, polyline)."""
    pos = []
    par = []
    for att, P in limbs:
        Q = polyres(P, step)
        if att is not None:
            base = int(np.argmin(np.linalg.norm(np.array(pos) - Q[0], axis=1)))
            Q = Q[1:]
            prev = base
        else:
            prev = -1
        Q = Q + rng.normal(size=Q.shape) * step * 0.07
        for q in Q:
            pos.append(q)
            par.append(prev)
            prev = len(pos) - 1
    pos = [np.array(p) for p in pos]
    attr = attr.copy()
    kids = {}
    for it in range(maxit):
        if len(attr) < 5:
            break
        A = np.array(pos)
        t = cKDTree(A)
        d, i = t.query(attr)
        keep = d > dk
        attr = attr[keep]
        d = d[keep]
        i = i[keep]
        m = d < di
        if not m.any():
            di *= 1.4
            continue
        dirs = nrm(attr[m] - A[i[m]])
        acc = np.zeros_like(A)
        np.add.at(acc, i[m], dirs)
        idx = np.unique(i[m])
        nd = nrm(nrm(acc[idx]) + rng.normal(size=(len(idx), 3)) * jit + np.array([0, 0, up]))
        add = 0
        for k, j in enumerate(idx):
            p = A[j] + nd[k] * step
            ks = kids.setdefault(j, [])
            if len(ks) >= 3 or any(np.linalg.norm(p - pos[c]) < step * 0.45 for c in ks):
                continue
            ks.append(len(pos))
            pos.append(p)
            par.append(int(j))
            add += 1
        if add == 0:
            attr = attr[rng.random(len(attr)) > 0.3]
    return np.array(pos), np.array(par)


def radii(par, r0, R):
    n = len(par)
    ch = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0:
            ch[p].append(i)
    tips = np.array([1.0 if not c else 0.0 for c in ch])
    cnt = tips.copy()
    for i in range(n - 1, -1, -1):
        if par[i] >= 0:
            cnt[par[i]] += cnt[i]
    e = np.log(max(cnt.max(), 2)) / np.log(R / r0)
    return r0 * np.maximum(cnt, 1) ** (1 / e), ch


def mesh_wood(pos, par, rad, ch, flare=None, rng=None):
    pos = pos.copy()
    # relax
    for _ in range(2):
        q = pos.copy()
        for i, p in enumerate(par):
            if p >= 0 and ch[i] and rad[i] < rad.max() * 0.6:
                c = max(ch[i], key=lambda k: rad[k])
                q[i] = 0.5 * pos[i] + 0.25 * (pos[p] + pos[c])
        pos = q
    V = []
    F = []
    n = 0
    starts = [i for i, p in enumerate(par) if p < 0]
    stack = [(s, -1) for s in starts]
    while stack:
        s, p0 = stack.pop()
        chain = [] if p0 < 0 else [p0]
        c = s
        while True:
            chain.append(c)
            if not ch[c]:
                break
            k = max(ch[c], key=lambda k: rad[k])
            for o in ch[c]:
                if o != k:
                    stack.append((o, c))
            c = k
        P = pos[chain]
        r = rad[chain].copy()
        if p0 >= 0:
            r[0] = min(r[0], r[1] * 1.25)
        if len(P) < 2:
            continue
        r[-1] *= 0.5
        R = r.max()
        m = 22 if R > 0.22 else 12 if R > 0.09 else 7 if R > 0.035 else 5 if R > 0.015 else 3
        T = nrm(np.gradient(P, axis=0))
        a = np.array([1.0, 0, 0]) if abs(T[0][0]) < 0.8 else np.array([0, 1.0, 0])
        N = nrm(np.cross(T[0], a))
        th = np.arange(m) / m * 2 * np.pi
        L = 0
        for j in range(len(P)):
            N = nrm(N - T[j] * (N @ T[j]))
            B = np.cross(T[j], N)
            rr = np.full(m, r[j])
            if m >= 12 and rng is not None:
                rr = rr * (
                    1
                    + 0.07 * np.sin(3 * th + j * 0.21 + s)
                    + 0.05 * np.sin(5 * th - j * 0.33)
                    + rng.normal(size=m) * 0.015
                )
            if flare and p0 < 0 and s == starts[0]:
                h = P[j][2] - P[0][2]
                w = np.exp(-h / flare[1])
                rr = rr * (1 + w * (flare[0] * (0.45 + 0.55 * np.abs(np.sin(2.5 * th + 1)))))
            V.append(P[j] + np.cos(th)[:, None] * N * rr[:, None] + np.sin(th)[:, None] * B * rr[:, None])
            if j:
                L += np.linalg.norm(P[j] - P[j - 1])
        k = np.arange(m)
        kk = (k + 1) % m
        for j in range(len(P) - 1):
            a0 = n + j * m
            b0 = a0 + m
            F.append(np.stack([a0 + k, a0 + kk, b0 + kk, b0 + k], 1))
        n += m * len(P)
    return np.concatenate(V).astype("f4"), np.concatenate(F).astype("i4"), pos


def leaf_shape(kind):
    if kind == "obovate":  # 8 verts, 6 faces(tris/quads as quads w/ degenerate avoided)
        v = np.array(
            [
                [0, 0, 0],
                [0.38, 0, -0.02],
                [0.72, 0, -0.05],
                [1, 0, -0.13],
                [0.38, 0.17, 0.045],
                [0.72, 0.24, 0.03],
                [0.38, -0.17, 0.045],
                [0.72, -0.24, 0.03],
            ]
        )
        f = np.array([[0, 1, 4], [1, 2, 5], [1, 5, 4], [2, 3, 5], [0, 6, 1], [6, 7, 1], [7, 2, 1], [7, 3, 2]])
    elif kind == "lance":
        v = np.array([[0, 0, 0], [0.45, 0, -0.03], [1, 0, -0.16], [0.42, 0.17, 0.03], [0.42, -0.17, 0.03]])
        f = np.array([[0, 1, 3], [1, 2, 3], [0, 4, 1], [4, 2, 1]])
    else:  # broad
        v = np.array([[0, 0, 0], [0.45, 0, -0.03], [1, 0, -0.16], [0.42, 0.31, 0.05], [0.42, -0.31, 0.05]])
        f = np.array([[0, 1, 3], [1, 2, 3], [0, 4, 1], [4, 2, 1]])
    return v, f


def leaves(rng, pos, par, rad, ch, thr, n_target, size, kind, rosette=0, upb=0.7, spread=0.1):
    v0, f0 = leaf_shape(kind)
    idx = np.where((rad < thr) & (par >= 0))[0]
    ax = nrm(pos[idx] - pos[par[idx]])
    tip = np.array([not ch[i] for i in idx])
    if rosette:
        w = np.where(tip, 3.0, 1.0)
        k = max(1, int(n_target / rosette))
        s = rng.choice(len(idx), k, p=w / w.sum())
        c = pos[idx[s]] + rng.normal(size=(k, 3)) * spread
        a = nrm(ax[s] + rng.normal(size=(k, 3)) * 0.45 + np.array([0, 0, 0.25]))
        c = np.repeat(c, rosette, 0)
        a = np.repeat(a, rosette, 0)
        n = len(c)
        t = nrm(np.cross(a, rng.normal(size=(k, 3)).repeat(rosette, 0)))
        b = np.cross(a, t)
        ph = np.tile(np.arange(rosette) / rosette * 2 * np.pi, k) + rng.normal(size=n) * 0.25
        el = rng.uniform(0.75, 1.35, n)
        D = nrm(a * np.cos(el)[:, None] + (t * np.cos(ph)[:, None] + b * np.sin(ph)[:, None]) * np.sin(el)[:, None])
        Nn = nrm(a + np.array([0, 0, upb]) + rng.normal(size=(n, 3)) * 0.18)
    else:
        n = n_target
        s = rng.integers(0, len(idx), n)
        u = rng.random(n)[:, None]
        c = pos[par[idx[s]]] * (1 - u) + pos[idx[s]] * u + rng.normal(size=(n, 3)) * spread
        D = nrm(ax[s] * 0.5 + rng.normal(size=(n, 3)) * 0.8 + np.array([0, 0, -0.15]))
        Nn = nrm(rng.normal(size=(n, 3)) * 0.5 + np.array([0, 0, upb]))
    S = nrm(np.cross(Nn, D))
    Nn = np.cross(D, S)
    sz = size * rng.uniform(0.65, 1.2, n)
    V = (
        c[:, None]
        + (v0[None, :, 0, None] * D[:, None] + v0[None, :, 1, None] * S[:, None] + v0[None, :, 2, None] * Nn[:, None])
        * sz[:, None, None]
    )
    F = f0[None] + np.arange(n)[:, None, None] * len(v0)
    rnd = np.repeat(rng.random(n), len(v0))
    return V.reshape(-1, 3).astype("f4"), F.reshape(-1, 3).astype("i4"), rnd.astype("f4")


def make(name, seed, limbs, attr_fn, R, r0, step, leaf, di=3.0, dk=0.45, flare=None, extra=None, up=0.08, jit=0.25):
    t = time.time()
    rng = np.random.default_rng(seed)
    at = attr_fn(rng)
    pos, par = grow(rng, limbs, at, step, di, dk, up=up, jit=jit)
    rad, ch = radii(par, r0, R)
    V, F, p2 = mesh_wood(pos, par, rad, ch, flare, rng)
    LV, LF, LR = leaves(rng, p2, par, rad, ch, **leaf)
    np.savez(
        paths.TREES + name,
        V=V,
        F=F,
        LV=LV,
        LF=LF,
        LR=LR,
        pos=p2,
        par=par,
        rad=rad,
        flare=np.array(flare or (0, 1.0)),
        kind=leaf["kind"],
        lsize=leaf["size"],
    )
    print(
        f"{name}: nodes {len(pos)} wood {len(F)} leaves {len(LF)} bbox {LV.min(0).round(1)} {LV.max(0).round(1)} {time.time()-t:.1f}s",
        flush=True,
    )


C = np.concatenate
if __name__ == "__main__":
    want = sys.argv[1:]

    def do(n):
        return not want or n in want

    # --- hero trees, world coordinates relative to trunk base ---
    if do("near"):  # broad-leaved tree over the viewer; base at (-6.5,-2.9)
        limbs = [
            (
                None,
                [
                    (0, 0, -0.1),
                    (0.02, -0.05, 1.2),
                    (-0.12, -0.18, 2.4),
                    (-0.3, -0.35, 3.6),
                    (-0.2, -0.5, 5.0),
                    (0.2, -0.6, 6.6),
                    (0.5, -0.8, 8.2),
                ],
            ),
            (
                None,
                [
                    (0.12, 0.30, -0.1),
                    (0.14, 0.36, 1.2),
                    (0.2, 0.42, 2.0),
                    (0.5, 0.55, 2.5),
                    (0.62, 0.7, 3.3),
                    (0.6, 0.8, 4.6),
                    (0.9, 0.9, 6.2),
                    (1.6, 0.7, 7.6),
                ],
            ),
            (
                1,
                [
                    (0.2, 0.42, 2.05),
                    (-0.05, 0.35, 2.6),
                    (-0.02, 0.45, 3.6),
                    (0.4, 0.4, 5.2),
                    (1.2, 0.3, 6.6),
                    (2.4, 0.2, 7.6),
                ],
            ),
            (1, [(-0.28, -0.33, 3.5), (-1.2, -1.1, 4.6), (-2.0, -2.2, 5.8)]),
            (1, [(-0.2, -0.5, 5.0), (1.3, -1.2, 5.9), (3.2, -1.9, 6.6), (5.0, -2.4, 7.0)]),
            (1, [(0.6, 0.8, 4.6), (2.0, 1.6, 5.8), (3.6, 2.2, 6.7), (5.0, 2.6, 7.2)]),
            (1, [(-0.3, -0.4, 3.8), (0.8, -2.0, 4.9), (2.0, -3.8, 5.9), (3.6, -5.2, 6.7)]),
            (1, [(1.3, -1.2, 5.9), (3.6, -1.6, 5.7), (6.0, -1.8, 5.3), (8.2, -1.7, 4.9)]),
            (1, [(3.6, 2.2, 6.7), (5.6, 1.4, 7.1), (7.4, 0.4, 7.3)]),
            (1, [(3.6, 2.2, 6.7), (5.0, 4.0, 7.2), (5.9, 5.2, 7.5)]),
        ]

        def at(r):
            return C(
                [
                    blob(r, (1.6, -1.0, 8.3), (5.6, 5.6, 3.0), 2600),
                    blob(r, (4.9, -1.6, 7.6), (2.6, 4.6, 1.4), 1000),
                    blob(r, (4.0, 2.6, 7.6), (2.9, 2.6, 1.3), 700),
                    blob(r, (3.5, -5.6, 7.4), (3.8, 3.6, 1.9), 900),
                    blob(r, (-2.5, -1.8, 6.6), (3.2, 3.6, 2.2), 800),
                    blob(r, (7.9, -1.7, 5.0), (1.5, 1.9, 0.6), 190),
                    blob(r, (7.6, 0.2, 7.4), (1.6, 1.5, 0.7), 200),
                    blob(r, (5.6, 4.9, 7.8), (1.7, 1.9, 0.9), 330),
                    blob(r, (-3.6, -6.0, 6.4), (3.6, 3.4, 2.2), 600),
                    blob(r, (2.6, -7.6, 5.7), (4.0, 3.0, 1.7), 620),
                ]
            )

        make(
            "near",
            3,
            limbs,
            at,
            0.21,
            0.0065,
            0.22,
            dict(thr=0.034, n_target=138000, size=0.175, kind="obovate", rosette=6, upb=0.6, spread=0.17),
            flare=(0.9, 0.35),
        )
    if do("right"):  # wide tree in the round planter; base at (4.7,1.6)
        limbs = [
            (
                None,
                [
                    (0, 0, -0.1),
                    (0.0, -0.02, 1.0),
                    (-0.03, 0.02, 2.0),
                    (-0.03, 0.0, 3.0),
                    (0.05, 0.1, 4.4),
                    (0.1, 0.2, 6.0),
                    (0.0, 0.3, 7.8),
                ],
            ),
            (
                1,
                [
                    (-0.03, 0.02, 2.0),
                    (0.45, -0.65, 2.9),
                    (1.0, -1.5, 3.9),
                    (1.6, -2.6, 4.7),
                    (2.2, -4.0, 5.2),
                    (2.8, -5.4, 5.9),
                ],
            ),
            (1, [(-0.03, 0.0, 3.0), (-0.35, 0.75, 3.9), (-0.8, 1.6, 5.0), (-1.5, 2.6, 6.3)]),
            (1, [(0.0, 0.05, 3.7), (-0.9, 0.2, 4.8), (-1.8, 0.5, 6.0), (-2.4, 0.9, 7.4)]),
            (1, [(0.05, 0.1, 4.4), (0.9, -0.8, 5.6), (1.6, -1.8, 7.0), (2.0, -2.6, 8.4)]),
            (1, [(-0.03, 0.0, 3.1), (1.0, 1.0, 4.3), (2.2, 2.0, 5.6), (3.2, 2.8, 6.8)]),
        ]

        def at(r):
            return C(
                [
                    blob(r, (0.6, 0.2, 8.0), (4.6, 5.0, 2.9), 2600),
                    blob(r, (2.9, -4.4, 7.1), (3.1, 3.6, 2.2), 1300),
                    blob(r, (-0.5, 2.2, 7.1), (2.6, 2.3, 2.0), 800),
                    blob(r, (4.6, -1.0, 7.6), (2.6, 3.4, 2.2), 700),
                    blob(r, (3.2, 2.4, 6.8), (2.6, 2.6, 1.9), 500),
                ]
            )

        make(
            "right",
            5,
            limbs,
            at,
            0.245,
            0.005,
            0.2,
            dict(thr=0.032, n_target=215000, size=0.125, kind="lance", rosette=0, upb=0.6, spread=0.17),
            dk=0.4,
            flare=(0.55, 0.3),
        )
    if do("banyan"):  # crown + limbs of the old banyan; the fluted trunk is built separately; base (-10.6,3.3)
        limbs = [
            (
                None,
                [
                    (0.7, 1.2, 3.6),
                    (1.3, 2.5, 5.2),
                    (3.0, 4.5, 7.2),
                    (5.4, 5.9, 8.8),
                    (7.2, 6.3, 10.6),
                    (8.6, 5.9, 12.4),
                ],
            ),
            (1, [(3.0, 4.5, 7.2), (4.3, 6.0, 7.3), (5.6, 7.2, 7.1), (6.2, 8.0, 6.5)]),
            (1, [(5.4, 5.9, 8.8), (7.0, 7.4, 9.8), (8.6, 8.3, 10.3)]),
            (None, [(-0.2, 0.4, 5.6), (0.3, 0.7, 8.0), (1.2, 1.0, 10.5), (1.6, 1.6, 13.0)]),
            (None, [(-0.5, -0.5, 5.6), (-1.2, -1.4, 8.0), (-1.6, -2.6, 10.6)]),
            (None, [(0.2, -0.4, 5.6), (1.6, -1.0, 7.8), (3.2, -1.6, 10.0), (4.4, -1.8, 12.0)]),
            (None, [(-0.7, 0.6, 5.6), (-2.2, 1.8, 8.0), (-3.4, 2.8, 10.4)]),
        ]

        def at(r):
            return C(
                [
                    blob(r, (6.6, 5.8, 11.6), (4.4, 3.6, 2.6), 1500),
                    blob(r, (0.6, 0.4, 12.0), (5.6, 5.0, 4.2), 2600),
                    blob(r, (3.2, -1.4, 10.4), (3.2, 3.0, 2.8), 800),
                    blob(r, (0.4, 0.2, 8.7), (3.5, 3.3, 2.0), 1100),
                ]
            )

        make(
            "banyan",
            8,
            limbs,
            at,
            0.215,
            0.007,
            0.27,
            dict(thr=0.032, n_target=165000, size=0.16, kind="broad", rosette=0, upb=0.6, spread=0.2),
            dk=0.5,
        )
    if do("lean"):
        limbs = [(None, [(0, 0, -0.1), (0.0, -0.3, 2.0), (-0.1, -0.85, 4.5), (-0.4, -1.6, 7.0), (-0.8, -2.5, 9.5)])]
        make(
            "lean",
            11,
            limbs,
            lambda r: C([blob(r, (-0.9, -2.6, 10.4), (3.6, 3.8, 2.6), 1300)]),
            0.2,
            0.007,
            0.26,
            dict(thr=0.04, n_target=26000, size=0.17, kind="broad", upb=0.6, spread=0.14),
            flare=(0.6, 0.3),
        )
    if do("round"):
        limbs = [
            (None, [(0, 0, -0.1), (0.1, 0.05, 1.0), (0.05, 0.1, 2.2)]),
            (1, [(0.05, 0.03, 0.5), (-0.35, 0.2, 1.4), (-0.6, 0.3, 2.4)]),
        ]
        make(
            "round",
            12,
            limbs,
            lambda r: blob(r, (0, 0, 3.9), (2.7, 2.7, 2.4), 1700),
            0.17,
            0.007,
            0.2,
            dict(thr=0.03, n_target=42000, size=0.15, kind="lance", upb=0.6, spread=0.12),
            flare=(0.4, 0.3),
        )
    if do("shrub"):  # bare twisted shrub by the motorbike
        limbs = [
            (None, [(0, 0, -0.05), (0.03, 0.1, 0.5), (0.05, 0.16, 0.95)]),
            (1, [(0.05, 0.16, 0.95), (-0.1, -0.25, 1.15), (-0.2, -0.75, 1.45), (-0.15, -0.95, 1.8)]),
            (1, [(0.05, 0.16, 0.95), (0.1, 0.5, 1.05), (0.2, 0.95, 1.2), (0.2, 1.1, 1.6)]),
            (1, [(0.03, 0.13, 0.8), (0.1, 0.3, 1.4), (0.0, 0.4, 2.0)]),
        ]
        make(
            "shrub",
            14,
            limbs,
            lambda r: blob(r, (0, 0.1, 1.75), (1.1, 1.35, 0.75), 160),
            0.075,
            0.006,
            0.13,
            dict(thr=0.02, n_target=60, size=0.07, kind="lance"),
            di=1.5,
            dk=0.25,
            jit=0.55,
        )
    # --- background archetypes (instanced) ---
    if do("bg"):

        def bg(name, seed, h, cr, trunk, n, size, kind, fork=0.35, na=1000, ros=0):
            r = np.random.default_rng(seed)
            z = h * fork
            limbs = [
                (
                    None,
                    [
                        (0, 0, -0.2),
                        (r.normal() * 0.15, r.normal() * 0.15, z * 0.5),
                        (r.normal() * 0.3, r.normal() * 0.3, z),
                        (r.normal() * 0.5, r.normal() * 0.5, h * 0.62),
                    ],
                )
            ]
            for k in range(3):
                a = k * 2.1 + r.random()
                limbs.append(
                    (
                        1,
                        [
                            (limbs[0][1][2][0], limbs[0][1][2][1], z),
                            (np.cos(a) * cr * 0.25, np.sin(a) * cr * 0.25, z + h * 0.13),
                            (np.cos(a) * cr * 0.5, np.sin(a) * cr * 0.5, z + h * 0.27),
                        ],
                    )
                )

            def at(q):
                return C(
                    [blob(q, (0, 0, h * 0.64), (cr * 0.85, cr * 0.85, h * 0.35), na)]
                    + [
                        blob(
                            q,
                            (np.cos(a) * cr * 0.6, np.sin(a) * cr * 0.6, h * (0.40 + 0.16 * q.random())),
                            (cr * 0.5, cr * 0.5, h * 0.2),
                            na // 3,
                        )
                        for a in np.arange(5) * 1.257 + q.random()
                    ]
                )

            make(
                name,
                seed,
                limbs,
                at,
                trunk,
                0.012,
                0.38,
                dict(thr=0.06, n_target=n, size=size, kind=kind, upb=0.55, spread=0.24, rosette=ros),
                di=4,
                dk=0.8,
                flare=(0.5, 0.4),
            )

        bg("bgA", 21, 12, 5.0, 0.24, 52000, 0.27, "broad", fork=0.26)
        bg("bgB", 22, 14, 4.6, 0.26, 50000, 0.30, "lance", fork=0.28)
        bg("bgC", 23, 8.5, 4.2, 0.18, 46000, 0.24, "broad", fork=0.16)
        bg("teakA", 24, 17, 3.9, 0.2, 30000, 0.40, "broad", fork=0.3)
        bg("teakB", 25, 15, 3.5, 0.17, 25000, 0.40, "broad", fork=0.3)
        bg("bush", 26, 3.4, 2.1, 0.05, 20000, 0.18, "lance", fork=0.05, na=700)
