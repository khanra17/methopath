"""chartuv.py in.npz out.npz <size>: lightmap coordinates for many flat pieces.
Faces of one object that look the same way and lie in about the same plane share one chart, so a whole tiled roof slope or a wall with all its window bars is one rectangle.
"""

import sys, numpy as np, time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

T0 = time.time()
d = np.load(sys.argv[1])
V, F, part, FN, AR = d["V"], d["F"], d["part"], d["FN"], d["AR"]
S = int(sys.argv[3])
PAD = 2
n = len(F)
q = np.round(FN * 2.6).astype(int) + 3
key = part.astype("i8") * 512 + q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
u, g = np.unique(key, return_inverse=True)
mean = np.stack([np.bincount(g, FN[:, k] * np.maximum(AR, 1e-7)) for k in range(3)], 1)
mean /= np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-9)
h = np.cross([0, 0, 1.0], mean)
l = np.linalg.norm(h, axis=1)
fl = l < 0.17
h = np.where(fl[:, None], [1.0, 0, 0], h / np.maximum(l, 1e-6)[:, None])
w = np.where(fl[:, None], np.cross(mean, [1.0, 0, 0]), np.cross(mean, h))
w /= np.linalg.norm(w, axis=1, keepdims=True)
P = V[F]
pu = (P * h[g][:, None]).sum(-1)
pv = (P * w[g][:, None]).sum(-1)
off = (P.mean(1) * mean[g]).sum(-1)
# split by depth: new layer where the gap is large or the layer gets thick
o = np.lexsort((off, g))
go, oo = g[o], off[o]
brk = np.r_[True, (np.diff(go) != 0) | (np.diff(oo) > 0.10)]
st = np.maximum.accumulate(np.where(brk, np.arange(n), 0))
thick = np.floor((oo - oo[st]) / 0.32).astype(int)
lay = np.cumsum(brk) * 64 + np.clip(thick, 0, 63)
gl = np.empty(n, "i8")
gl[o] = np.unique(lay, return_inverse=True)[1]
# connected neighbourhoods on a 0.4 m grid
c = 0.4
a0, a1 = np.floor(pu.min(1) / c).astype(int), np.floor(pu.max(1) / c).astype(int)
b0, b1 = np.floor(pv.min(1) / c).astype(int), np.floor(pv.max(1) / c).astype(int)
nu, nv = a1 - a0 + 1, b1 - b0 + 1
k = nu * nv
fi = np.repeat(np.arange(n), k)
r = np.arange(len(fi)) - np.repeat(np.cumsum(k) - k, k)
cu = a0[fi] + r % nu[fi]
cv = b0[fi] + r // nu[fi]
cell = np.unique(np.c_[gl[fi], cu, cv], axis=0, return_inverse=True)[1].ravel()
m = cell.max() + 1
_, lab = connected_components(
    coo_matrix((np.ones(len(fi), "i1"), (fi, n + cell)), shape=(n + m, n + m)), directed=False
)
ch = np.unique(lab[:n], return_inverse=True)[1]
C = ch.max() + 1
lo_u = np.full(C, 1e9)
lo_v = lo_u.copy()
hi_u = -lo_u
hi_v = -lo_v
np.minimum.at(lo_u, ch, pu.min(1))
np.minimum.at(lo_v, ch, pv.min(1))
np.maximum.at(hi_u, ch, pu.max(1))
np.maximum.at(hi_v, ch, pv.max(1))
W_, H_ = hi_u - lo_u, hi_v - lo_v
rot = H_ > W_


def pack(s):
    rw = np.ceil(np.where(rot, H_, W_) * s).astype(int) + 1 + 2 * PAD
    rh = np.ceil(np.where(rot, W_, H_) * s).astype(int) + 1 + 2 * PAD
    if rw.max() > S:
        return None
    od = np.lexsort((-rw, -rh))
    X = np.empty(C, int)
    Y = np.empty(C, int)
    x = y = 0
    hh = 0
    for i in od:
        if x + rw[i] > S:
            y += hh
            x = 0
            hh = 0
        if hh == 0:
            hh = rh[i]
        if y + hh > S:
            return None
        X[i], Y[i] = x, y
        x += rw[i]
    return X, Y


lo, hi = 0.4, 64.0
best = None
for _ in range(13):
    s = (lo + hi) / 2
    p = pack(s)
    if p is None:
        hi = s
    else:
        lo = s
        best = (s, p)
s, (X, Y) = best
au, av = (pu - lo_u[ch][:, None]) * s, (pv - lo_v[ch][:, None]) * s
r = rot[ch][:, None]
uu = np.where(r, av, au) + X[ch][:, None] + PAD + 0.5
vv = np.where(r, au, av) + Y[ch][:, None] + PAD + 0.5
uv = np.stack([uu / S, vv / S], -1)
assert uv.min() >= 0 and uv.max() <= 1
np.savez(sys.argv[2], uv1=uv.astype("f4"))
used = (W_ * H_).sum() * s * s / S / S
print(f"charts {C} texels/m {s:.1f} filled {used:.2f} in {time.time()-T0:.1f}s", flush=True)
