"""Turns the grown trees into meshes: every leaf modelled (for Nanite) and leaf cards for the lower detail levels.
python export_trees.py <tree names>"""

import json, math, os, sys, time, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths, jtm
from scipy.ndimage import map_coordinates, gaussian_filter

nrm = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
a_, e_ = math.radians(188), math.radians(43)
SUN = np.array([math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)])
#        bark        leaf         sprig      cards per LOD      wood rmin per LOD   LOD screen sizes
T = dict(
    near=("bark_near", "leaf_near", "obovate", (9500, 3600, 1200), (0.012, 0.03, 0.06), (1, 0.55, 0.25)),
    right=("bark_right", "leaf_right", "lance", (9000, 3400, 1100), (0.012, 0.03, 0.06), (1, 0.55, 0.25)),
    banyan=("bark_banyan", "leaf_banyan", "broad", (9000, 3400, 1100), (0.014, 0.035, 0.07), (1, 0.55, 0.25)),
    lean=("bark_right", "leaf_mid", "broad", (1900, 700, 220), (0.016, 0.04, 0.08), (1, 0.4, 0.16)),
    round=("bark_near", "leaf_round", "lance", (1900, 700, 220), (0.016, 0.04, 0.08), (1, 0.4, 0.16)),
    shrub=("bark_shrub", "leaf_mid", "lance", (0, 0, 0), (0, 0.008, 0.016), (1, 0.3, 0.12)),
    bgA=("bark_bg", "leaf_dark", "broad", (6000, 2400, 850, 270), (0.03, 0.05, 0.08, 0.12), (1, 0.42, 0.2, 0.085)),
    bgB=("bark_bg", "leaf_mid", "lance", (5600, 2200, 780, 250), (0.03, 0.05, 0.08, 0.12), (1, 0.42, 0.2, 0.085)),
    bgC=("bark_bg", "leaf_dark", "broad", (4600, 1850, 660, 210), (0.03, 0.05, 0.08, 0.12), (1, 0.42, 0.2, 0.085)),
    teakA=("bark_bg", "leaf_teak", "broad", (3600, 1500, 540, 170), (0.03, 0.05, 0.08, 0.12), (1, 0.42, 0.2, 0.085)),
    teakB=("bark_bg", "leaf_teak", "broad", (3300, 1400, 500, 160), (0.03, 0.05, 0.08, 0.12), (1, 0.42, 0.2, 0.085)),
    bush=("bark_bg", "leaf_mid", "lance", (1450, 560, 200, 66), (0.02, 0.05, 9, 9), (1, 0.36, 0.16, 0.07)),
)
FILL = json.load(open(paths.TEXTURES + "sprig_fill.json"))  # how much of a leaf card is leaf


class Grid:
    """voxel leaf density -> soft sky visibility and sun visibility anywhere in/below the crown"""

    def __init__(s, c, area, h=0.4, ground=True):
        s.h = h
        s.lo = c.min(0) - 1.2
        dim = np.ceil((c.max(0) + 1.2 - s.lo) / h).astype(int)
        s.D = np.zeros(dim)
        i = ((c - s.lo) / h).astype(int)
        np.add.at(s.D, tuple(i.T), area)
        s.D = gaussian_filter(s.D / h**3, 0.7)
        g = np.stack(np.meshgrid(*[np.arange(d) for d in dim], indexing="ij"), -1).reshape(-1, 3).astype(float)
        k = 18
        ph = np.arange(k) * 2.399
        z = np.sqrt((np.arange(k) + 0.5) / k)
        d = np.c_[np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z]
        s.sky = np.mean([np.exp(-0.5 * s.march(g, v)) for v in d], 0).reshape(dim)
        s.sun = np.exp(-0.5 * s.march(g, SUN)).reshape(dim)

    def march(s, g, v, L=9.0, st=0.45):
        t = np.zeros(len(g))
        for q in np.arange(st * 0.8, L, st):
            t += map_coordinates(s.D, (g + v * q / s.h).T, order=1, mode="constant") * st
        return t

    def at(s, f, P):
        return map_coordinates(f, ((P - s.lo) / s.h - 0.5).T, order=1, mode="nearest")


def wood(pos, par, rad, rmin, skip, flare, rmul=1.0):
    n = len(par)
    ch = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0:
            ch[p].append(i)
    V = []
    UV = []
    NN = []
    I = []
    FL = []
    k0 = 0
    starts = [i for i, p in enumerate(par) if p < 0]
    st = [(s, -1) for s in starts]
    top = pos[:, 2].max()
    while st:
        s, p0 = st.pop()
        c = s
        chain = [] if p0 < 0 else [p0]
        while True:
            chain.append(c)
            if not ch[c]:
                break
            k = max(ch[c], key=lambda q: rad[q])
            st += [(o, c) for o in ch[c] if o != k]
            c = k
        ch_ = np.array(chain)
        P = pos[ch_]
        r = rad[ch_].copy()
        if p0 >= 0 and len(r) > 1:
            r[0] = min(r[0], r[1] * 1.25)
        if r.max() < rmin or len(P) < 2:
            continue
        keep = r >= rmin * 0.55
        keep[:2] = True
        m_ = np.cumprod(keep).astype(bool)
        P = P[m_]
        r = r[m_]
        r[-1] *= 0.35
        if skip > 1 and len(P) > 3:
            q = np.unique(np.r_[np.arange(0, len(P) - 1, skip), len(P) - 1])
            P, r = P[q], r[q]
        R = r.max()
        m = max(
            3, int(round((20 if R > 0.18 else 12 if R > 0.09 else 8 if R > 0.04 else 5 if R > 0.015 else 3) * rmul))
        )
        Tn = nrm(np.gradient(P, axis=0))
        a = np.array([1.0, 0, 0]) if abs(Tn[0][0]) < 0.8 else np.array([0, 1.0, 0])
        N = nrm(np.cross(Tn[0], a))
        th = np.arange(m + 1) / m * 2 * np.pi
        L = 0
        circ = max(1, round(2 * np.pi * R / 0.5)) * 0.5
        for j in range(len(P)):
            N = nrm(N - Tn[j] * (N @ Tn[j]))
            B = np.cross(Tn[j], N)
            rr = np.full(m + 1, r[j])
            if m >= 10:
                rr = rr * (1 + 0.07 * np.sin(3 * th + j * 0.21 * skip + s) + 0.05 * np.sin(5 * th - j * 0.33 * skip))
            if flare[0] and p0 < 0 and s == starts[0]:
                h = P[j][2] - P[0][2]
                rr = rr * (1 + np.exp(-h / flare[1]) * (flare[0] * (0.45 + 0.55 * np.abs(np.sin(2.5 * th + 1)))))
            d = np.cos(th)[:, None] * N + np.sin(th)[:, None] * B
            if j:
                L += np.linalg.norm(P[j] - P[j - 1])
            V.append(P[j] + d * rr[:, None])
            NN.append(d)
            UV.append(np.c_[np.arange(m + 1) / m * circ, np.full(m + 1, L / 2.0)])
            FL.append(
                np.full(
                    m + 1, np.clip((max(P[j][2], 0) / max(top, 1)) ** 1.5 * 0.5 + ss(0.09, 0.01, r[j]) * 0.45, 0, 1)
                )
            )
        k = np.arange(m)
        for j in range(len(P) - 1):
            a0 = k0 + j * (m + 1)
            b0 = a0 + m + 1
            I.append(np.stack([a0 + k, a0 + k + 1, b0 + k + 1, a0 + k, b0 + k + 1, b0 + k], 1).reshape(-1, 3))
        k0 += (m + 1) * len(P)
    return np.concatenate(V), np.concatenate(NN), np.concatenate(UV), np.concatenate(I), np.concatenate(FL)


def build(name):
    t0 = time.time()
    bark, leaf, kind, cards, rm, scr = T[name]
    d = np.load(paths.TREES + name + ".npz")
    LV, LF, LR = d["LV"].astype(float), d["LF"], d["LR"]
    nv = 8 if str(d["kind"]) == "obovate" else 5
    L = LV.reshape(-1, nv, 3)
    n = len(L)
    A = L[:, 0]
    D = nrm(L[:, (3 if nv == 8 else 2)] - A)
    q = (4, 6) if nv == 8 else (3, 4)
    S = nrm(L[:, q[0]] - L[:, q[1]])
    Nn = nrm(np.cross(D, S))
    Nn *= np.sign(Nn[:, 2:] + 1e-6)
    c = L.mean(1)
    tri = LV[LF]
    ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    area = np.bincount(LF[:, 0] // nv, ar, n)
    g = Grid(c, area) if n > 500 else None
    zmax = c[:, 2].max()
    ctr = np.array([np.median(c[:, 0]), np.median(c[:, 1]), np.percentile(c[:, 2], 38)])
    ext = np.percentile(np.abs(c - ctr), 92, axis=0)
    puff = lambda P: nrm((P - ctr) / ext * np.array([1, 1, 0.9]) + np.array([0, 0, 0.35]))
    ao = lambda P, lo: np.clip(lo + (1 - lo) * g.at(g.sky, P) ** 0.75, 0, 1) if g else np.ones(len(P))
    sun = lambda P: np.clip(g.at(g.sun, P) * 1.25, 0, 1) if g else np.ones(len(P))
    flex = lambda P: np.clip(
        (np.maximum(P[:, 2], 0) / zmax) ** 1.3 * 0.55
        + 0.3 * np.linalg.norm(P[:, :2] - ctr[:2], axis=1) / ext[:2].max(),
        0,
        1,
    )
    slots = [bark, leaf] + ([leaf + "_card"] if cards[0] else [])

    def W(rmin, skip, mul):
        P, N, UV, I, F = wood(d["pos"].astype(float), d["par"], d["rad"], rmin, skip, d["flare"], mul)
        return jtm.mesh(
            P, N, UV, np.c_[sun(P), np.zeros(len(P))], np.c_[np.zeros(len(P)), np.zeros(len(P)), F, ao(P, 0.30)], I, 0
        )

    # real leaves (Nanite)
    fn = np.zeros_like(LV)
    w = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    [np.add.at(fn, LF[:, k], w) for k in range(3)]
    fn = nrm(fn)
    base = (
        np.array([[0, 0], [0.38, 0], [0.72, 0], [1, 0], [0.38, 0.17], [0.72, 0.24], [0.38, -0.17], [0.72, -0.24]])
        if nv == 8
        else np.array([[0, 0], [0.45, 0], [1, 0], [0.42, 0.25], [0.42, -0.25]])
    )
    sg = np.sign((fn.reshape(-1, nv, 3) * Nn[:, None]).sum(-1).mean(1))
    fl = np.repeat(sg < 0, nv)
    fn = nrm(fn * np.repeat(sg, nv)[:, None] * 0.72 + puff(LV) * 0.28)
    LF2 = LF.copy()
    b = fl[LF[:, 0]]
    LF2[b] = LF2[b][:, ::-1]
    uv = np.tile(base + [0, 0.5], (n, 1))
    HL = jtm.mesh(
        LV, fn, uv, np.c_[sun(LV), np.zeros(len(LV))], np.c_[LR, np.tile(base[:, 0], n), flex(LV), ao(LV, 0.22)], LF2, 1
    )
    hi = jtm.join([W(0, 1, 1.0), HL])
    lods = []
    r = np.random.default_rng(3)
    for li, (K, rmin) in enumerate(zip(cards, rm)):
        parts = [W(rmin, 1 + li, (1.0, 0.75, 0.5, 0.4)[li])] if rmin < 5 else []
        if not K:
            parts.append(HL)
            lods.append(jtm.join(parts))
            continue
        i = r.choice(n, K, replace=False)
        s = math.sqrt(area.sum() * (1.12, 1.16, 1.22, 1.28)[li] / (K * FILL[kind]))
        sz = s * r.uniform(0.8, 1.22, K)
        rn = r.random(K) < 0.45
        nn = np.where(rn[:, None], nrm(r.normal(size=(K, 3))), nrm(Nn[i] + r.normal(size=(K, 3)) * 0.45))
        out_ = puff(c[i])
        dd = nrm(D[i] * 0.8 + out_ * 0.7 + r.normal(size=(K, 3)) * 0.35)
        sx = nrm(np.cross(nn, dd))
        nn = np.cross(dd, sx)
        nn *= np.sign((nn * out_).sum(1) + 1e-9)[:, None]
        sx = nrm(np.cross(nn, dd))
        cc = c[i]
        cell = r.integers(0, 4, K)
        u0 = (cell % 2) * 0.5
        v0 = (cell // 2) * 0.5
        fx = r.integers(0, 2, K)
        if li == 0 and K > 7000 or name in ("lean", "round") and li == 0:
            gx, gy = np.array([-0.5, 0, 0.5]), np.array([-0.5, 0.5])
            bow = np.array([-0.10, 0.05, -0.10])
        else:
            gx, gy = np.array([-0.5, 0.5]), np.array([-0.5, 0.5])
            bow = np.array([0, 0])
        V = []
        U = []
        for y in gy:
            for k, x in enumerate(gx):
                V.append(cc + sx * (x * sz)[:, None] + dd * (y * sz)[:, None] + nn * (bow[k] * sz)[:, None])
                xx = np.where(fx, -x, x) + 0.5
                U.append(np.c_[u0 + (0.004 + 0.492 * xx), v0 + (0.004 + 0.492 * (y + 0.5))])
        k = len(gx)
        V = np.stack(V, 1).reshape(-1, 3)
        U = np.stack(U, 1).reshape(-1, 2)
        f = np.array([[a, a + 1, k + a + 1, a, k + a + 1, k + a] for a in range(k - 1)]).reshape(-1, 3)
        I = (f[None] + np.arange(K)[:, None, None] * 2 * k).reshape(-1, 3)
        q = 2 * k
        N = nrm(np.repeat(nn, q, 0) * 0.30 + puff(V) * 0.85)
        rr = np.repeat(r.random(K), q)
        # face winding should follow the card normal
        parts.append(
            jtm.mesh(
                V,
                N,
                U,
                np.c_[sun(V), np.zeros(len(V))],
                np.c_[rr, np.tile(np.repeat([0, 1.0], k), K), flex(V), ao(V, 0.22)],
                I,
                2,
            )
        )
        lods.append(jtm.join(parts))
    p = d["pos"]
    r_ = d["rad"]
    caps = []
    if name not in ("bush", "shrub"):
        roots = [i for i, q in enumerate(d["par"]) if q < 0 and p[i][2] < 0.5]
        for i in roots:
            caps.append([float(p[i][0] * 100), float(-p[i][1] * 100), 150.0, float(max(r_[i] * 110, 14)), 260.0])
    h = jtm.save(
        paths.TEMPLE + f"SM_Tree_{name}.jtm",
        slots,
        lods,
        hi,
        screens=list(scr),
        nanite=dict(foliage=True),
        capsules=caps,
    )
    print(name, "lods", h["lods"], "hires", h["hires"], f"{time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        build(n)
