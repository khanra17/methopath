"""Tileable wall patterns for the home lanes: R tone per piece, G joint/gap, B wear, A height (+ normal map)."""

import numpy as np
import textures as T
from textures import spec, ss, normal, save

n = 1024
u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
R = np.random.default_rng


def out(name, tone, gap, wear, h, depth, size):
    h = (h - h.min()) / (h.max() - h.min())
    save("T_Pat" + name, np.stack([tone, gap, wear, h], -1))
    save("T_Pat" + name + "N", normal(h * depth, size / n, 1.0))


w1 = spec(n, beta=2.4, lo=4, seed=71) - 0.5
w2 = spec(n, beta=2.4, lo=4, seed=72) - 0.5
g = spec(n, beta=1.2, lo=20, hi=300, seed=73)
wear = spec(n, beta=2.5, lo=2, seed=74)


def bricks(cols, rows, j, seed, off=0.5, wob=0.006):
    a = (u + w1 * wob) % 1
    b = (v + w2 * wob * 0.6) % 1
    r = np.floor(b * rows).astype(int) % rows
    x = (a * cols + off * (r % 2)) % cols
    c = np.floor(x).astype(int)
    fx = x - c
    fy = b * rows - np.floor(b * rows)
    dx = np.minimum(fx, 1 - fx) / cols
    dy = np.minimum(fy, 1 - fy) / rows
    d = np.minimum(dx, dy)
    t = R(seed).random((rows, cols))[r, c % cols]
    tilt = (R(seed + 1).random((rows, cols))[r, c % cols] - 0.5) * (fx - 0.5) + (
        R(seed + 2).random((rows, cols))[r, c % cols] - 0.5
    ) * 0.6
    return t, d, tilt


def brick():  # 1 m x 1 m : 4 bricks x 12 courses
    t, d, tl = bricks(4, 12, 0, 1)
    m = ss(0.0065, 0.0025, d + (g - 0.5) * 0.004)
    chip = ss(0.62, 0.8, spec(n, beta=1.8, lo=14, seed=75))
    h = (1 - m) * (0.7 + 0.12 * tl + 0.25 * (g - 0.5)) - 0.25 * chip * (1 - m)
    out("Brick", np.clip(t * 0.8 + 0.2 * g, 0, 1), m, np.clip(wear, 0, 1), h, 0.012, 1.0)


def paver():  # 1 m x 1 m : brick-on-edge paving / interlocking blocks
    t, d, tl = bricks(5, 10, 0, 11)
    m = ss(0.006, 0.002, d + (g - 0.5) * 0.003)
    h = (1 - m) * (0.8 + 0.10 * tl + 0.2 * (g - 0.5))
    out("Paver", np.clip(t * 0.8 + 0.2 * g, 0, 1), m, np.clip(wear, 0, 1), h, 0.009, 1.0)


def weave():  # split bamboo matting, diagonal twill, 1 m
    k = 20
    a = (u + v) * k
    b = (u - v) * k
    ia, ib = np.floor(a).astype(int), np.floor(b).astype(int)
    fa, fb = a - ia, b - ib
    over = ((ia + ib) // 2) % 2 == 0
    t = np.where(over, R(5).random(80)[ia % k], R(6).random(80)[ib % k])
    e = np.where(over, np.minimum(fa, 1 - fa), np.minimum(fb, 1 - fb))
    el = np.where(over, fb, fa)
    h = ss(0, 0.22, e) * (0.7 + 0.3 * np.sin(el * np.pi))
    st = spec(n, beta=1.6, lo=30, seed=76)
    out(
        "Weave",
        np.clip(t * 0.7 + 0.3 * st, 0, 1),
        1 - ss(0.02, 0.12, e),
        np.clip(wear, 0, 1),
        h + 0.08 * (st - 0.5),
        0.006,
        1.0,
    )


def thatch():  # straw / jute sticks hanging down, layered every 0.25 m
    s = spec(n, beta=1.2, lo=20, ax=0.25, ay=14.0, seed=77)
    s2 = spec(n, beta=1.0, lo=60, ax=0.4, ay=10.0, seed=78)
    y = (v * 4 + (spec(n, beta=2.2, lo=6, seed=79) - 0.5) * 0.25) % 1
    lay = y
    h = 0.45 * (s - 0.5) * 2 + 0.35 * (s2 - 0.5) * 2 + 0.55 * lay
    out(
        "Thatch",
        np.clip(0.5 + (s - 0.5) * 1.7 + (s2 - 0.5) * 0.8, 0, 1),
        ss(0.16, 0.0, y),
        np.clip(wear, 0, 1),
        h,
        0.03,
        1.0,
    )


def slab():  # cast concrete lane: fine cracks, joints every 3 m across (texture covers 3 m)
    c = T.cells(n, n, 26, 81, warp=np.stack([w1, w2], -1) * 0.35)
    e = c[0][..., 1] - c[0][..., 0]
    ck = ss(0.0045, 0.0008, e) * ss(0.45, 0.6, wear)
    jt = ss(0.0028, 0.0012, np.minimum(v, 1 - v))
    fine = spec(n, beta=0.9, lo=60, seed=82)
    m = np.maximum(ck, jt)
    out(
        "Slab",
        np.clip(g * 0.6 + 0.4 * fine, 0, 1),
        m,
        np.clip(wear, 0, 1),
        0.5 + 0.3 * (fine - 0.5) - 0.6 * m,
        0.010,
        3.0,
    )


for f in (brick, paver, weave, thatch, slab):
    f()
