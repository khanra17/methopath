"""Tiny mesh container read by the Unreal importer. Input is Blender space (m, right handed); written in Unreal space (cm, Y flipped)."""

import numpy as np, json, struct


def mesh(P, N, UV0, UV1, C, I, M):
    n = len(P)
    f = lambda a, k: np.broadcast_to(np.asarray(a, "f4"), (n, k)).copy()
    P = f(P, 3) * 100
    P[:, 1] *= -1
    N = f(N, 3)
    N[:, 1] *= -1
    u = f(UV0, 2)
    u[:, 1] = 1 - u[:, 1]
    w = f(UV1, 2)
    C = np.asarray(C)
    C = (np.clip(np.broadcast_to(C, (n, 4)), 0, 1) * 255 + 0.5).astype("u1") if C.dtype != np.uint8 else C
    I = np.asarray(I, "i4").reshape(-1, 3)
    M = np.broadcast_to(np.asarray(M, "i4"), (len(I),)).copy()
    assert np.isfinite(P).all() and np.isfinite(N).all() and np.isfinite(u).all() and I.max() < n and I.min() >= 0
    return (P, N, u, w, C, I, M)


def join(L):
    o = 0
    R = [[] for _ in range(7)]
    for m in L:
        for k in range(7):
            R[k].append(m[k] + o if k == 5 else m[k])
        o += len(m[0])
    return tuple(np.concatenate(r) for r in R)


def save(path, slots, lods, hires=None, **meta):
    ms = list(lods) + ([hires] if hires is not None else [])
    h = dict(
        slots=slots,
        lods=[[len(m[0]), len(m[5])] for m in lods],
        hires=[len(hires[0]), len(hires[5])] if hires is not None else [],
        **meta
    )
    j = json.dumps(h).encode()
    with open(path, "wb") as f:
        f.write(b"JTM1")
        f.write(struct.pack("<I", len(j)))
        f.write(j)
        for m in ms:
            for a in m:
                f.write(np.ascontiguousarray(a).tobytes())
    return h
