"""orient.py <files...>: turn inside-out pieces the right way round in the exported meshes that people walk on.
Two-sided materials hide wrong winding, but physics only stops visitors at front faces."""

import sys, json, struct, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import breadth_first_order, connected_components

T = [("f4", 3), ("f4", 3), ("f4", 2), ("f4", 2), ("u1", 4)]


def fix(P, N, I, void):
    _, w = np.unique(np.round(P / 0.02).astype("i8"), axis=0, return_inverse=True)
    w = w.ravel()
    F = w[I]
    n = len(I)
    a, b, c = P[I[:, 0]].astype("f8"), P[I[:, 1]].astype("f8"), P[I[:, 2]].astype("f8")
    g = -np.cross(b - a, c - a) / 2
    ar = np.linalg.norm(g, axis=1)
    mid = (a + b + c) / 3
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    t = np.tile(np.arange(n), 3)
    up = e[:, 0] < e[:, 1]
    key = np.where(up, e[:, 0], e[:, 1]).astype("i8") * (w.max() + 1) + np.where(up, e[:, 1], e[:, 0])
    ok = e[:, 0] != e[:, 1]
    o = np.argsort(key, kind="stable")
    o = o[ok[o]]
    k = key[o]
    st = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    cnt = np.diff(np.r_[st, len(k)])
    p = st[cnt == 2]
    t0, t1 = t[o[p]], t[o[p + 1]]
    same = up[o[p]] == up[o[p + 1]]  # same direction = the two triangles disagree
    m = t0 != t1
    t0, t1, same = t0[m], t1[m], same[m]
    G = coo_matrix((np.where(same, 2, 1).astype("i1"), (t0, t1)), shape=(n, n)).tocsr()
    G.data = np.clip(G.data, 1, 2)
    G = G.maximum(G.T).tocsr()
    C, lab = connected_components(G, directed=False)
    flip = np.zeros(n, bool)
    inc = np.zeros(C)
    allE = np.bincount(lab[t[ok]], minlength=C)
    np.add.at(inc, lab[t0], 2)
    # make each piece consistent, only where neighbours disagree
    bad = np.unique(lab[t0[same]])
    for q in bad:
        s = np.flatnonzero(lab == q)
        r_, pr = breadth_first_order(G, s[0], directed=False, return_predecessors=True)
        for v in r_[1:]:
            u = pr[v]
            flip[v] = flip[u] ^ (G[u, v] == 2)
        if ar[s][flip[s]].sum() > ar[s].sum() / 2:
            flip[s] = ~flip[s]
    # outward test: compare every face with the middle of its piece; works for thin slabs too, flat sheets are left alone
    g2 = np.where(flip[:, None], -g, g)
    A = np.maximum(np.bincount(lab, ar, C), 1e-9)
    lo = np.full((C, 3), 1e9)
    hi = -lo
    tl = np.repeat(lab, 3)
    q3 = P[I].reshape(-1, 3).astype("f8")
    np.minimum.at(lo, tl, q3)
    np.maximum.at(hi, tl, q3)
    h_ = (g2 * (mid - ((lo + hi) / 2)[lab])).sum(1)
    r = np.bincount(lab, h_, C) / np.maximum(np.bincount(lab, np.abs(h_), C), 1e-9)
    thick = np.bincount(lab, np.abs(h_), C) / A
    closed = inc / np.maximum(allE, 1)
    inv = (
        (r < -0.5) & (closed > 0.6) & (thick > 0.4) & ((closed > 0.98) | ((hi - lo).min(1) < 100))
    )  # big open shells that face inwards are rooms
    # separate flat caps (floors, slabs): they must face away from the sides they sit on
    nz = np.bincount(lab, g2[:, 2], C) / A
    cap = np.flatnonzero((thick < 0.4) & (np.abs(nz) > 0.9) & (A > 2500))
    vt = coo_matrix((np.ones(3 * n), (F.ravel(), np.repeat(np.arange(n), 3))), shape=(w.max() + 1, n)).tocsr()
    UP = np.zeros((w.max() + 1, 3))
    UP[w] = P
    tree = cKDTree(UP)
    for q in cap:
        tq = np.flatnonzero(lab == q)
        nb = np.unique(
            vt[np.unique(np.concatenate(tree.query_ball_point(UP[np.unique(F[tq])], 2.0)).astype(int))].indices
        )
        nb = nb[(lab[nb] != q) & (np.abs(mid[nb, 2] - mid[tq[0], 2]) > 0.4)]
        if len(nb) > 3 and np.mean(np.sign(mid[nb, 2] - mid[tq[0], 2]) * np.sign(nz[q])) > 0.6:
            inv[q] = True
    v = np.zeros(C, bool)
    v[np.unique(lab[void])] = True
    inv &= ~v
    flip ^= inv[lab]
    I2 = I.copy()
    I2[flip] = I[flip][:, [0, 2, 1]]
    g3 = np.where(flip[:, None], -g, g)
    S = np.zeros((len(P), 3))
    [np.add.at(S, I[:, k], g3) for k in range(3)]
    q = (S * N).sum(1) < -0.2 * np.linalg.norm(S, axis=1)
    N2 = np.where(q[:, None], -N, N)
    return I2, N2.astype("f4"), flip.sum(), ar[flip].sum() / 1e4, ar.sum() / 1e4, len(bad), int(inv.sum())


def run(f):
    b = bytearray(open(f, "rb").read())
    L = struct.unpack("<I", b[4:8])[0]
    h = json.loads(b[8 : 8 + L].decode())
    if h.get("collision") != "complex":
        return f"{os.path.basename(f)} skipped"
    p = 8 + L
    out = []
    for nv, nt in h["lods"] + ([h["hires"]] if h.get("hires") else []):
        at = []
        for ty, k in T:
            at.append(p)
            p += nv * k * np.dtype(ty).itemsize
        iI = p
        p += nt * 12
        iM = p
        p += nt * 4
        P = np.frombuffer(b, "f4", nv * 3, at[0]).reshape(-1, 3).copy()
        N = np.frombuffer(b, "f4", nv * 3, at[1]).reshape(-1, 3).copy()
        I = np.frombuffer(b, "i4", nt * 3, iI).reshape(-1, 3).copy()
        M = np.frombuffer(b, "i4", nt, iM)
        vo = np.isin(M, [i for i, s in enumerate(h["slots"]) if s == "void"])
        I2, N2, k, a, A, nb, ni = fix(P, N, I, vo)
        b[at[1] : at[1] + nv * 12] = N2.tobytes()
        b[iI : iI + nt * 12] = I2.astype("i4").tobytes()
        out.append(f"{k}/{nt} tris {a:.0f}/{A:.0f} m2 (mixed {nb}, inside out {ni})")
    assert p == len(b), (p, len(b))
    open(f, "wb").write(b)
    return f"{os.path.basename(f)[:-4]}: " + " | ".join(out)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as X:
        for s in X.map(run, sys.argv[1:]):
            print(s, flush=True)
