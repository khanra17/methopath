"""Tileable textures shared by the whole scene (all periodic, generated from scratch)."""

import os, sys, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

R = np.random.default_rng(5)


def spec(n, m=None, beta=2.2, lo=1, hi=None, ax=1.0, ay=1.0, seed=0):
    """periodic coloured noise, mean .5 std .125"""
    m = m or n
    r = np.random.default_rng(seed)
    w = np.fft.rfft2(r.normal(size=(m, n)))
    fy = np.fft.fftfreq(m) * m * ay
    fx = np.fft.rfftfreq(n) * n * ax
    f = np.hypot(fy[:, None], fx[None])
    a = np.where(f >= lo, np.maximum(f, 1e-6) ** (-beta / 2), 0)
    if hi:
        a = a * np.exp(-((f / hi) ** 2))
    x = np.fft.irfft2(w * a, (m, n))
    return 0.5 + 0.125 * (x - x.mean()) / x.std()


def cells(n, m, k, seed=0, q=2, asp=1.0, warp=None):
    r = np.random.default_rng(seed)
    P = r.random((k, 2))
    P[:, 1] *= asp
    t = cKDTree(P, boxsize=(1.0, asp))
    g = np.stack(np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(m) + 0.5) / m * asp), -1).reshape(-1, 2)
    if warp is not None:
        g = np.mod(g + warp.reshape(-1, 2), (1.0, asp))
    d, i = t.query(g, k=q, workers=-1)
    return d.reshape(m, n, q), i.reshape(m, n, q), P


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def normal(h, px, strength=1.0):
    """h in metres, px metres per pixel -> DirectX style normal (UE: green down)"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def save(name, a):
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255 + 0.5).astype("u1")).save(paths.TEXTURES + name + ".png")
    print(
        name,
        a.shape,
        [round(float(x), 3) for x in a.reshape(-1, a.shape[-1] if a.ndim == 3 else 1).mean(0)],
        flush=True,
    )


srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def lin8(c):
    c = np.array(c) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def surf():
    n = 2048
    blot = spec(n, beta=2.7, lo=3, seed=1)
    grain = spec(n, beta=1.6, lo=10, hi=420, seed=2)
    st = spec(n, beta=2.3, lo=3, ax=0.35, ay=9.0, seed=3)
    d, i, P = cells(n, n, 2600, 4)
    r = np.random.default_rng(9).random(2600)
    pit = np.where(r[i[..., 0]] > 0.72, ss(0.0065, 0.0015, d[..., 0]), 0)
    h = 0.55 * grain + 0.45 * spec(n, beta=0.9, lo=60, hi=700, seed=6) - 0.16 * pit
    h = (h - h.min()) / (h.max() - h.min())
    save("T_SurfMasks", np.stack([blot, grain, st, h], -1))
    save("T_SurfN", normal(h * 0.010, 1 / n, 1.15))


def sand():
    n = 2048
    W = 2.5
    px = W / n
    big = spec(n, beta=2.8, lo=2, seed=11)
    mid = spec(n, beta=2.0, lo=10, hi=300, seed=12)
    fine = spec(n, beta=0.6, lo=150, seed=13)
    h = (big - 0.5) * 0.035 + (mid - 0.5) * 0.018 + (fine - 0.5) * 0.0022
    wp = np.stack([spec(n, beta=2.4, lo=6, seed=15) - 0.5, spec(n, beta=2.4, lo=6, seed=16) - 0.5], -1)
    wq = (
        np.stack([spec(n, beta=1.6, lo=40, hi=260, seed=17) - 0.5, spec(n, beta=1.6, lo=40, hi=260, seed=18) - 0.5], -1)
        * 0.0045
    )
    # grit + pebbles half sunk in the dust
    peb = np.zeros((n, n))
    pid = np.zeros((n, n))
    for k, rad, frac, hh, sd in (
        (7000, 0.0036, 0.42, 0.0018, 21),
        (900, 0.0075, 0.40, 0.0042, 22),
        (70, 0.015, 0.5, 0.009, 23),
    ):
        d, i, P = cells(n, n, k, sd, warp=wq)
        r = np.random.default_rng(sd + 50)
        rr = r.uniform(0.55, 1.2, k) * rad / W * (r.random(k) < frac)
        q = d[..., 0] / np.maximum(rr[i[..., 0]], 1e-6) * (1 + 0.5 * (mid - 0.5))
        dome = np.sqrt(np.clip(1 - q**2, 0, 1))
        m = (rr[i[..., 0]] > 0) & (q < 1)
        h = np.where(m, np.maximum(h, h + dome * hh), h)
        peb = np.where(m, np.maximum(peb, ss(0, 0.35, dome)), peb)
        pid = np.where(m, r.random(k)[i[..., 0]], pid)
    # scuffs / footprints : soft shallow dents
    d, i, P = cells(n, n, 46, 31)
    h = h - 0.006 * ss(0.035, 0.012, d[..., 0] * (1 + 0.8 * (big - 0.5)))
    crack = cells(n, n, 300, 33, warp=wp * 0.10 + wq * 0.5)
    e = crack[0][..., 1] - crack[0][..., 0]
    ck = ss(0.0014, 0.0002, e * (1 + 2.5 * (mid - 0.5))) * ss(0.62, 0.8, big) * 0.55
    h = h - 0.003 * ck
    base = lin8((226, 204, 168))
    dark = lin8((192, 166, 130))
    q_ = ss(0.34, 0.78, 0.55 * mid + 0.45 * big)[..., None]
    c = base[None, None] * (1 - q_) + dark * q_
    c = c * (1 - 0.20 * ss(0.5, 0.72, fine)[..., None])
    c = c * (0.80 + 0.4 * big[..., None])
    pc = np.stack([lin8((196, 176, 150)), lin8((132, 112, 92)), lin8((168, 120, 92)), lin8((206, 192, 170))])[
        (pid * 3.99).astype(int)
    ]
    c = c * (1 - peb[..., None] * 0.7) + pc * peb[..., None] * 0.7
    cav = np.clip(0.5 + (h - gaussian_filter(h, 9, mode="wrap")) / 0.0035, 0, 1)
    c = c * (0.76 + 0.34 * cav[..., None])
    c = c * (1 - 0.5 * ck[..., None])
    hh = (h - h.min()) / (h.max() - h.min())
    save("T_SandC", np.concatenate([srgb(c), hh[..., None]], -1))
    save("T_SandN", normal(h, px, 1.0))


def bark():
    n, m = 1024, 2048
    # u 1 m , v 2 m
    warp = spec(n, m, beta=2.6, lo=3, seed=41) - 0.5
    d, i, P = cells(n, m, 900, 42, 2, 0.62)  # vertically stretched plates
    e = d[..., 1] - d[..., 0]
    pl = ss(0.0, 0.022, e * (1 + 1.6 * warp * 4))
    f = spec(n, m, beta=1.7, lo=6, ax=1.0, ay=3.2, seed=43)
    f2 = spec(n, m, beta=1.0, lo=40, hi=500, ax=1, ay=2.0, seed=44)
    h = 0.55 * pl + 0.30 * (f - 0.5) * 3 + 0.12 * (f2 - 0.5) * 3
    h = (h - np.percentile(h, 0.2)) / (np.percentile(h, 99.8) - np.percentile(h, 0.2))
    h = np.clip(h, 0, 1)
    moss = spec(n, m, beta=2.6, lo=3, seed=45)
    tone = np.clip(0.25 + 0.75 * ss(0.05, 0.8, h) * (0.7 + 0.6 * (f - 0.2)), 0, 1)
    save("T_BarkM", np.stack([tone, h, moss, np.random.default_rng(3).random((m, n)) * 0.15 + 0.8], -1))
    save("T_BarkN", normal(h * 0.018, 1 / n, 1.0))


def smoke():
    n = 512
    a = spec(n, beta=3.2, lo=2, seed=51)
    b = spec(n, beta=2.6, lo=3, seed=52)
    save("T_Noise", np.stack([ss(0.3, 0.75, a), ss(0.3, 0.75, b), spec(n, beta=1.0, lo=8, seed=53)], -1))


def sky():
    w, h = 2048, 1024
    c = spec(w, h, beta=3.1, lo=3, ax=1, ay=3.0, seed=61)
    c2 = spec(w, h, beta=2.6, lo=6, ax=1, ay=2.0, seed=62)
    a = ss(0.45, 0.85, c * 0.65 + c2 * 0.35)
    save("T_Clouds", a)


if __name__ == "__main__":
    for f in (surf, sand, bark, smoke, sky):
        f()
