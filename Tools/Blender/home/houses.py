"""Every house, wall and shed around the lane loop, placed from the satellite picture and matched to the street photos."""

import numpy as np, math
import kit
from kit import *
from lib import coll
from locality import zh

FOOT = []  # (cx,cy,w,d,rot) of everything built: keeps plants out of the houses


def H(col, name, cx, cy, w, d, rot=0.0, **k):
    FOOT.append((cx, cy, w, d, rot))
    return kit.house(col, name, cx, cy, w, d, rot, **k)


R = lambda a: math.radians(a)


def wl(b, cx, cy, rot, z=None):
    b.frame(rotz(R(rot)), (cx, cy, zh(cx, cy) if z is None else z))


def quad(b, F, s0, s1, z0, z1, m, o=0.004):
    b.add(np.array([F(s0, o, z0), F(s1, o, z0), F(s1, o, z1), F(s0, o, z1)]), [(0, 1, 2, 3)], m)


def poly(b, F, P, m, o=0.006):
    b.add(np.array([F(s, o, z) for s, z in P]), [tuple(range(len(P)))], m)


def arch_poly(b, F, c, z, w, h, m, o=0.008, n=12):
    t = np.linspace(0, math.pi, n + 1)
    poly(b, F, [(c + w / 2 * math.cos(a), z + h * math.sin(a)) for a in t], m, o)


def band_quoins(b, F, s, z0, z1, m1, m2, w=0.26, h=0.17, o=0.03):
    for i, q in enumerate(np.arange(z0, z1 - 0.02, h)):
        fb(b, F, s - w / 2, s + w / 2, -0.01, o, q, min(q + h, z1), m1 if i % 2 else m2)


def bamboo_heap(b, x, y, L, rot, n, h=0.5, seed=0, m="bamboo"):
    g = np.random.default_rng(seed)
    d = np.array([math.cos(R(rot)), math.sin(R(rot))])
    nn = np.array([-d[1], d[0]])
    for i in range(n):
        o = g.normal() * 0.45
        zz = zh(x, y) + 0.04 + h * g.random() * max(0, 1 - abs(o))
        a = np.array([x, y]) + nn * o - d * L / 2 * g.uniform(0.8, 1.05) + g.normal(0, 0.05, 2)
        c = np.array([x, y]) + nn * (o + g.normal() * 0.18) + d * L / 2 * g.uniform(0.8, 1.05)
        b.q = g.random()
        b.tube([(*a, zz), (*((a + c) / 2), zz + 0.02), (*c, zz + g.normal() * 0.06)], g.uniform(0.022, 0.04), M[m], 6)
    b.q = 0.5


def gate_leaf(b, F, s0, s1, z0, z1, m, bar="iron", kind="solid"):
    """grille gate: solid sheet below, bars and sun-ray arcs above"""
    zm = z0 + (z1 - z0) * 0.52
    if kind != "bars":
        fb(b, F, s0, s1, -0.02, 0.01, z0, zm, m)
    for a in np.arange(s0, s1 + 0.01, 0.13):
        fb(b, F, a - 0.008, a + 0.008, -0.012, 0.004, z0 if kind == "bars" else zm, z1, bar)
    for q in (z0, zm, z1):
        fb(b, F, s0, s1, -0.02, 0.012, q - 0.02, q + 0.02, bar)
    if kind == "sun":
        c = (s0 + s1) / 2
        for a in np.linspace(0.2, math.pi - 0.2, 7):
            b.tube(
                [
                    F(c, 0.01, zm + 0.05),
                    F(c + (s1 - s0) * 0.42 * math.cos(a), 0.01, zm + 0.05 + (z1 - zm - 0.1) * math.sin(a)),
                ],
                0.010,
                M[bar],
                4,
            )


def gate(b, p, q, h, m, kind="solid", bar="iron", pier="plaster_grey", pw=0.35, ph=None, lintel=None, z=None):
    """gate between two points, seen from the side to the right of p->q"""
    p, q = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(q - p)
    d = (q - p) / L
    an = math.atan2(d[1], d[0])
    c = (p + q) / 2
    zz = zh(*c) if z is None else z
    b.frame(rotz(an), (*c, zz))
    F = lambda s, o, zz_: (s, -o, zz_)
    ph = ph or h + 0.25
    for s in (-L / 2 - pw / 2, L / 2 + pw / 2):
        b.box((s, 0, ph / 2 - 0.15), (pw, pw, ph + 0.3), M[pier])
        b.box((s, 0, ph + 0.04), (pw + 0.12, pw + 0.12, 0.08), M["cement"])
    if L > 1.3:
        gate_leaf(b, F, -L / 2 + 0.02, -0.01, 0.06, h, m, bar, kind)
        gate_leaf(b, F, 0.01, L / 2 - 0.02, 0.06, h, m, bar, kind)
    else:
        gate_leaf(b, F, -L / 2 + 0.02, L / 2 - 0.02, 0.06, h, m, bar, kind)
    if lintel:
        b.box((0, 0, ph + lintel[0] / 2), (L + 2 * pw + 0.3, pw + 0.35, lintel[0]), M[lintel[1]])
    return F, L


def steps(b, x, y, rot, w, n, rise, run, m, z=None):
    wl(b, x, y, rot, z)
    for i in range(n):
        b.b2((-w / 2, -run * (n - i), -0.2), (w / 2, 0.02, rise * (i + 1)), M[m])
    b.frame()


def heap(b, x, y, rx, ry, h, m, seed=0, rough=0.03):
    g = np.random.default_rng(seed)
    k, q = 26, 9
    V = []
    for j in range(q + 1):
        u = j / q
        for i in range(k):
            a = i / k * 2 * math.pi
            e = 1 + 0.10 * math.sin(a * 3 + seed) + 0.05 * math.sin(a * 7 + seed * 2)
            X, Y = x + rx * u * e * math.cos(a), y + ry * u * e * math.sin(a)
            V.append(
                (
                    X,
                    Y,
                    zh(X, Y)
                    - 0.05
                    + (h * (math.cos(u * math.pi) * 0.5 + 0.5) ** 0.9 if u < 1 else 0)
                    + g.normal() * rough * (1 - u),
                )
            )
    b.add(
        np.array(V),
        [
            (j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k, j * k + (i + 1) % k)
            for j in range(q)
            for i in range(k)
        ],
        m,
        True,
    )


def ghat(b, x, y, rot, w, n, m="cement"):
    wl(b, x, y, rot, 0.06)
    for i in range(n):
        b.b2((-w / 2, -0.02 + i * 0.34, -3), (w / 2, 0.36 + i * 0.34, -0.02 - i * 0.17), M[m])
    for s in (-1, 1):
        b.b2((s * w / 2 - 0.12, -0.1, -1.5), (s * w / 2 + 0.12, 1.9, 0.42), M[m])
    b.frame()


BR = "brick_wall"
BO = "brick_old"


def square(c):
    """A: the square with the Durga temple, the banyan seat, the club house and the houses west of it"""
    # --- Barail Baroyari Durga temple
    cx, cy, rot = 17.7, 82.5, -20
    FOOT.append((cx, cy, 15.4, 6.6, rot))
    b = MB()
    wl(b, cx, cy, rot)
    w, d, Hh = 14.7, 6.0, 3.5
    Y = "dalan_yellow"
    WT = "dalan_white"
    ops = [
        D_(-5.6, 1.5, 0.42, 2.35, st="open", arch=0.75, sh="", steps=0, fr="green_paint"),
        D_(-3.25, 1.7, 0.42, 2.55, st="open", arch=0.85, sh="", steps=0, fr="green_paint"),
        D_(-0.8, 1.5, 0.42, 2.35, st="open", arch=0.75, sh="", steps=0, fr="green_paint"),
        D_(3.0, 1.5, 0.42, 2.0, st="panel", leaf="green_light", fr="green_paint", sh="", steps=0),
    ]
    for k, L in (("S", w), ("N", w), ("E", d), ("W", d)):
        F = side(w, d, k)
        o = ops if k == "S" else [W_(0, 1.1, 1.15, 1.35, st="slats", fr="win_grey", sh="")] if k == "W" else []
        facade(b, F, L, Hh, [dict(x) for x in o], Y if k == "S" else WT, -0.5)
        fb(b, F, -L / 2 - 0.1, L / 2 + 0.1, -0.02, 0.10, -0.5, 0.40, "plinth_blue")
        fb(b, F, -L / 2 - 0.3, L / 2 + 0.3, -0.05, 0.34, Hh, Hh + 0.13, "cement")
        fb(b, F, -L / 2 - 0.12, L / 2 + 0.12, -0.02, 0.14, Hh - 0.16, Hh, WT)
        for s in np.arange(-L / 2 + 0.1, L / 2, 0.34):
            fb(b, F, s, s + 0.15, 0.0, 0.20, Hh - 0.34, Hh - 0.16, "panel_orange")  # little corbels
    b.b2((-w / 2, -d / 2, Hh), (w / 2, d / 2, Hh + 0.14), M["roof_top"])
    F = side(w, d, "S")
    for c_, aw, z1 in (
        (-5.6, 1.5, 2.77),
        (-3.25, 1.7, 2.97),
        (-0.8, 1.5, 2.77),
    ):  # green grilles in the arches, painted rings
        for s in np.arange(c_ - aw / 2 + 0.12, c_ + aw / 2 - 0.05, 0.17):
            hh = z1 - aw / 2 + math.sqrt(max(0, (aw / 2) ** 2 - (s - c_) ** 2))
            fb(b, F, s - 0.014, s + 0.014, -0.06, -0.03, 0.42, hh, "green_paint")
        for q in np.arange(0.62, z1 - aw / 2 + 0.1, 0.36):
            fb(b, F, c_ - aw / 2, c_ + aw / 2, -0.058, -0.03, q - 0.014, q + 0.014, "green_paint")
        t = np.linspace(0, math.pi, 15)
        b.tube(
            [F(c_ - (aw / 2 + 0.10) * math.cos(a), 0.02, z1 - aw / 2 + (aw / 2 + 0.10) * math.sin(a)) for a in t],
            0.07,
            M[WT],
            5,
            smooth=False,
        )
        b.tube(
            [F(c_ - (aw / 2 + 0.22) * math.cos(a), 0.015, z1 - aw / 2 + (aw / 2 + 0.22) * math.sin(a)) for a in t],
            0.05,
            M["panel_orange"],
            5,
            smooth=False,
        )
    for s in (-6.95, -4.5, -2.0, 0.45, 1.0, 5.0):
        band_quoins(b, F, s, 0.42, Hh - 0.35, "panel_orange" if s < 0.8 else "tower_grey", WT, 0.28)
    band_quoins(b, F, 7.2, 0.42, Hh - 0.35, "tower_grey", WT, 0.3)
    arch_poly(b, F, 3.0, 2.62, 1.5, 0.55, WT)
    arch_poly(b, F, 6.05, 2.62, 1.5, 0.55, WT)
    quad(b, F, 5.4, 6.75, 1.75, 2.4, "sign_white", 0.03)
    quad(b, F, 5.5, 6.65, 2.12, 2.32, "poster2", 0.034)
    quad(b, F, 5.5, 6.65, 1.82, 2.05, "sign_blue", 0.034)
    t = np.linspace(0, 1, 25)
    P = (
        [(-6.2, Hh + 0.1)]
        + [
            (
                -6.2 + 5.9 * u,
                Hh + 0.22 + 0.95 * math.exp(-(((u - 0.5) / 0.17) ** 2)) + 0.16 * abs(math.sin(u * math.pi * 6)),
            )
            for u in t
        ]
        + [(-0.3, Hh + 0.1)]
    )
    n = len(P)
    V = np.array([F(s, o, z) for o in (0.10, -0.12) for s, z in P])
    b.add(
        V,
        [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
        WT,
    )
    b.ell(F(-3.25, 0.10, Hh + 0.72), (0.34, 0.05, 0.34), M["plinth_blue"], 14, 8)
    arch_poly(b, F, -3.25, Hh + 0.62, 0.4, 0.3, "panel_orange", 0.17)
    b.b2((-7.4, -d / 2 - 0.75, -0.3), (0.6, -d / 2, 0.20), M["step_red"])
    b.b2((-7.0, -d / 2 - 0.4, -0.3), (0.2, -d / 2, 0.38), M["step_red"])
    b.b2((2.0, -d / 2 - 0.7, -0.3), (4.0, -d / 2, 0.22), M["step_red"])
    b.b2((-6.9, -d / 2 + 0.2, 0.1), (0.4, d / 2 - 0.6, 0.43), M["hall_floor"])
    b.frame()
    b.obj("Barail Baroyari Durga temple", c, bevel=0.008)
    b = MB()
    for i in range(4):  # long green benches in front
        x, y = 13.7 + i * 2.1, 78.6 - i * 0.76
        wl(b, x, y, -20 + i * 2)
        [b.b2((-0.9, o, 0.42), (0.9, o + 0.10, 0.46), M["green_paint"]) for o in (-0.2, -0.06, 0.08)]
        [b.b2((s, -0.2, -0.05), (s + 0.05, 0.18, 0.42), M["iron"]) for s in (-0.7, 0.65)]
    b.frame()
    heap(b, 26.0, 78.6, 1.25, 1.0, 1.15, "hay", 3, 0.06)
    heap(b, 26.6, 79.9, 0.9, 0.8, 0.8, "hay", 5, 0.06)
    b.obj("Benches and hay", c)
    # --- round banyan seat
    b = MB()
    wl(b, 18.3, 62.4, 0)
    b.lathe(
        [(2.55, -0.3), (2.55, 0.46), (2.75, 0.50), (2.75, 0.60), (2.05, 0.60), (2.05, 0.35), (0.01, 0.35)],
        M["cement"],
        40,
        smooth=False,
        caps=False,
    )
    [
        b.box((2.6 * math.cos(a), 2.6 * math.sin(a), 0.15), (0.35, 0.35, 0.75), M["cement"], a)
        for a in np.arange(8) * math.pi / 4
    ]
    b.box((-1.6, -2.13, 0.24), (0.3, 0.02, 0.42), M["sign_yellow"], 0.64)
    b.frame()
    b.obj("Banyan seat", c, bevel=0.02)
    # --- club house, yellow with green grille doors
    H(
        c,
        "Yellow club house",
        19.4,
        55.8,
        7.4,
        5.0,
        -14,
        wall="club_yellow",
        base=(0.95, "plaster_dark"),
        ops=dict(
            N=[
                D_(-2.0, 1.5, 0.4, 2.1, st="bars", leaf="green_paint", fr="green_paint", sh=""),
                D_(0.3, 1.5, 0.4, 2.1, leaf="green_paint", fr="green_paint", sh=""),
                D_(2.4, 1.4, 0.4, 2.1, leaf="green_paint", fr="green_paint", sh=""),
            ],
            E=[W_(0, 1.1, fr="green_paint")],
            W=[W_(0, 1.1, fr="green_paint")],
        ),
        par=0.3,
        cop="cement",
        over=0.7,
        extra=lambda b, w, d, h: [
            b.box((s, d / 2 + 0.65, h / 2), (0.24, 0.24, h), M["club_yellow"]) for s in (-3.5, -1.2, 1.2, 3.5)
        ]
        + [b.b2((-w / 2, d / 2, -0.3), (w / 2, d / 2 + 1.0, 0.36), M["cement"])],
    )
    # --- long grey house with the yellow door
    H(
        c,
        "Grey house with yellow door",
        7.9,
        69.4,
        4.3,
        9.6,
        -15,
        wall="plaster_grey",
        ops=dict(
            E=[
                D_(-3.7, 1.05, 0.55, 2.05, leaf="door_yellow", fr="wood_brown", shz=0.25, shd=0.7),
                W_(-0.4, 1.0, 1.25, 1.3, st="bars", fr="wood_brown", shd=0.6),
                W_(1.0, 1.0, 1.25, 1.3, fr="wood_brown", shd=0.6),
                W_(3.6, 1.0, 1.25, 1.3, fr="wood_brown", shd=0.6),
            ],
            N=[W_(0, 1.0, 1.2, 1.2)],
            S=[W_(0, 1.0, 1.2, 1.2)],
        ),
        par=0.25,
        over=0.35,
        cop="plaster_dark",
    )
    # --- pink and yellow striped house, two storeys at the square
    sn = [
        W_(s, 1.05, 1.05, 1.45, st="bars", fr="wood_brown", sh="arc", shm="stripe_yellow", shz=0.12, bar="wood_brown")
        for s in (-4.1, -1.9, -0.2, 2.2, 3.9)
    ]

    def stripes(b, w, d, h):
        for k, L in (("N", w), ("E", d), ("S", w)):
            F = side(w, d, k)
            for z0, z1 in ((0.42, 1.0), (2.95, 3.75)):
                for i, s in enumerate(np.arange(-L / 2 + 0.05, L / 2 - 0.1, 0.21)):
                    if i % 2 == 0 and not (z0 < 1 and k == "N" and False):
                        quad(b, F, s, s + 0.21, z0, z1, "stripe_yellow", 0.005)
            fb(b, F, -L / 2 - 0.02, L / 2 + 0.02, 0, 0.04, 2.88, 2.95, "stripe_yellow")
            fb(b, F, -L / 2 - 0.02, L / 2 + 0.02, 0, 0.05, 3.75, 3.84, "stripe_yellow")
        x0 = w / 2 - 3.6
        zz = h + 0.13  # upper floor at the square end
        for k, L in (("S", 3.6), ("N", 3.6), ("E", 4.5), ("W", 4.5)):
            FF = side(3.6, 4.5, k, x0 + 1.8, 0)
            o = (
                [W_(0, 1.5, 0.9, 1.5, st="grid", fr="pink_deep", sh="", in_="void")]
                if k in "NE"
                else [W_(0, 1.0, 1.0, 1.2)]
            )
            facade(b, lambda s, o_, z, FF=FF: FF(s, o_, z + zz), L, 3.0, [dict(x) for x in o], "pink_house", -0.05)
            [
                fb(b, FF, s - 0.16, s + 0.16, -0.02, 0.05, zz, zz + 3.0, "stripe_yellow")
                for s in (-L / 2 + 0.16, L / 2 - 0.16)
            ]
            fb(b, FF, -L / 2, L / 2, 0, 0.10, zz + 0.0, zz + 0.12, "stripe_yellow")
        b.b2((x0 - 0.4, -d / 2 - 0.4, zz + 3.0), (w / 2 + 0.4, d / 2 + 0.4, zz + 3.14), M["cement"])
        [b.box((x0 + s, o, zz + 3.6), (0.2, 0.2, 1.0), M["plaster_dark"]) for s in (0.1, 3.5) for o in (-2.1, 2.1)]
        balusters(b, (x0 - 6.2, d / 2 - 0.1), (x0, d / 2 - 0.1), h + 0.1, 0.5, "stripe_yellow", "pink_house")

    H(
        c,
        "Pink and yellow striped house",
        1.1,
        73.4,
        10.0,
        4.8,
        -15,
        wall="pink_house",
        ops=dict(
            N=sn,
            E=[
                W_(-1.0, 1.1, 1.05, 1.45, fr="wood_brown", sh="arc", shm="stripe_yellow"),
                W_(1.2, 1.1, 1.05, 1.45, fr="wood_brown", sh="arc", shm="stripe_yellow"),
            ],
            S=[W_(-2, 1.1), D_(1, 1.0)],
        ),
        fh=3.55,
        plinth=0.4,
        pm="plaster_dark",
        par=0.0,
        extra=stripes,
        over=0.12,
        slab="plaster_dark",
        pipes=[("N", -3.1)],
    )
    b = MB()
    F, L = gate(
        b,
        (-3.6, 79.05),
        (-5.8, 79.65),
        2.45,
        "door_yellow",
        "solid",
        pier="club_yellow",
        ph=2.6,
        lintel=(0.42, "club_yellow"),
    )
    quad(b, F, -L / 2, L / 2, 1.2, 2.45, "door_yellow", 0.012)
    b.frame()
    for i in range(9):  # bamboo frames for the pandal, leaning in front of the striped house
        x, y = 5.4 - i * 0.95, 78.4 + i * 0.27
        g = np.random.default_rng(i)
        b.q = g.random()
        zz = zh(x, y)
        [
            b.tube(
                [
                    (x + dx, y - 0.25 + 0.9 * k, zz + 0.05 + 0.0 * k),
                    (x + dx * 0.9, y - 0.25 + 0.55 * k, zz + 1.0 + 0.3 * g.random()),
                ],
                0.026,
                M["bamboo"],
                6,
            )
            for dx in (-0.4, 0.4)
            for k in (0, 1)
        ]
        [
            b.tube([(x - 0.45, y + 0.2, zz + q), (x + 0.45, y + 0.2, zz + q + 0.02)], 0.022, M["bamboo"], 6)
            for q in (0.35, 0.7, 1.0)
        ]
    b.q = 0.5
    bamboo_heap(b, 1.5, 77.6, 7.5, -15, 34, 0.55, 4)
    b.obj("Yellow gate and bamboo", c)


def north(c):
    """B: north lane"""
    H(
        c,
        "Grey plaster house",
        -8.4,
        79.9,
        6.0,
        5.0,
        -15,
        wall="plaster_grey",
        ops=dict(
            N=[
                W_(-1.5, 1.05, 1.1, 1.4, fr="win_white", st="grid", sh="flat"),
                W_(1.7, 1.05, 1.1, 1.4, fr="win_white", st="grid"),
            ],
            E=[W_(0, 1.0, 1.2, 1.2, st="grid", fr="win_white")],
        ),
        fh=3.3,
        par=0.5,
        parm="plaster_dark",
        cop="plaster_dark",
        pipes=[("N", 0.3)],
        extra=lambda b, w, d, h: quad(b, side(w, d, "N"), 2.4, 3.0, 0.3, 3.2, "club_yellow", 0.006),
    )
    H(
        c,
        "White-grey house",
        -15.4,
        82.2,
        7.2,
        4.3,
        -13,
        wall="plaster_grey",
        ops=dict(N=[W_(-1.8, 0.8, 1.1, 1.1, fr="wood_brown", sh=""), W_(1.7, 0.8, 1.1, 1.1, fr="wood_brown", sh="")]),
        fh=2.9,
        roof="shed",
        axis="S",
        pitch=0.7,
        rm="tin:tin_rust",
    )
    H(
        c,
        "Brown tile house north",
        14.4,
        98.4,
        7.0,
        4.6,
        -16,
        wall="mud_wall",
        ops=dict(S=[W_(-1.8, 0.9, 1.0, 0.9, sh=""), D_(0.6, 0.9, 0.15, 1.8, sh="")]),
        fh=2.3,
        roof="gable",
        pitch=1.4,
    )
    b = MB()
    cone_stack(b, -7.0, 93.2, 2.9, 1.75, 1.75, seed=1)
    cone_stack(b, -1.2, 96.6, 2.2, 1.6, 1.45, seed=2)
    wall_run(b, [(-1.5, 88.6), (-9.0, 90.2), (-12.2, 91.0)], 0.75, "plaster_dark", cap="cement", t=0.2)
    wall_run(b, [(-12.2, 91.0), (-12.6, 97)], 1.0, BO)
    b.obj("Granaries with tin hats", c)
    FOOT.extend([(-7, 93.2, 7, 7, 0), (-1.2, 96.6, 5.4, 5.4, 0)])
    # yellow and red school-like building behind
    H(
        c,
        "Yellow building behind",
        -3.5,
        110,
        16,
        8,
        -10,
        st=2,
        wall=[(2.9, "yellow_house"), (3.5, "terracotta"), (1e9, "yellow_house")],
        ops=dict(
            S=[
                W_(s, 1.3, z, 1.3, st="slats", fr="win_white", sh="flat") for s in (-6, -3, 0, 3, 6) for z in (1.1, 4.2)
            ],
            W=[W_(0, 1.0, 4.2, 1.6, st="glass")],
        ),
        par=1.0,
        parm="terracotta",
        over=0.5,
    )

    # pink painted brick house with the turquoise trim
    def trim(b, w, d, h):
        for k, L in (("S", w), ("E", d), ("W", d)):
            F = side(w, d, k)
            fb(b, F, -L / 2 - 0.03, L / 2 + 0.03, 0, 0.05, 1.55, 1.75, "turq_deep")
            fb(b, F, -L / 2 - 0.03, L / 2 + 0.03, 0, 0.055, -0.3, 0.35, "blue_trim")
        for sg in (-1, 1):
            for x in (-w / 2 - 0.03, w / 2 + 0.03):
                b.hexa(
                    [
                        (x - 0.08, sg * (d / 2 + 0.4), h - 0.32),
                        (x + 0.08, sg * (d / 2 + 0.4), h - 0.32),
                        (x + 0.08, sg * (d / 2 + 0.4), h - 0.12),
                        (x - 0.08, sg * (d / 2 + 0.4), h - 0.12),
                        (x - 0.08, 0, h + 1.12),
                        (x + 0.08, 0, h + 1.12),
                        (x + 0.08, 0, h + 1.32),
                        (x - 0.08, 0, h + 1.32),
                    ],
                    "turq_deep",
                )

    H(
        c,
        "Pink brick house",
        -25.4,
        94.9,
        9.0,
        5.6,
        -7,
        wall="brick_pink",
        ops=dict(
            S=[
                W_(-2.2, 0.9, 1.35, 1.0, st="shut", leaf="door_blue", fr="door_blue", sh=""),
                W_(2.0, 0.9, 1.35, 1.0, st="shut", leaf="door_blue", fr="door_blue", sh=""),
            ],
            E=[W_(0, 0.9, 1.4, 1.0, st="shut", leaf="door_blue", fr="door_blue", sh="")],
        ),
        fh=2.75,
        roof="gable",
        pitch=1.25,
        rm="tin:tin_grey",
        extra=trim,
    )
    b = MB()
    W1 = [(-16.6, 89.3), (-20, 90.0), (-25, 90.9), (-30.0, 91.5), (-34.2, 92.0), (-35.8, 97.5)]
    wall_run(b, W1, 1.35, "pink_house", cap="turq_deep", t=0.18, base=(0.22, "blue_trim"), capw=0.03)
    gate(b, (-13.0, 89.0), (-15.2, 89.6), 2.0, "door_blue", "solid", pier="pink_house", pw=0.55, ph=2.15, z=0.05)
    b.frame(rotz(R(165)), (-14.1, 89.35, 0.05))
    cover(b, "tile:tile_new", (1.95, 0.95, 2.15), (-3.9, 0, 0), (0, -0.95, 0.95))
    cover(b, "tile:tile_new", (-1.95, -0.95, 2.15), (3.9, 0, 0), (0, 0.95, 0.95))
    b.add(
        np.array([(sx * 1.65, s * 0.7, 2.2) for sx in (-1, 1) for s in (-1, 1)] + [(-1.65, 0, 3.05), (1.65, 0, 3.05)]),
        [(0, 4, 1), (2, 3, 5)],
        "pink_house",
    )
    [b.b2((s * 1.66 - 0.07, -0.31, 1.55), (s * 1.66 + 0.07, 0.31, 1.75), M["turq_deep"]) for s in (-1, 1)]
    b.frame()
    b.obj("Pink wall and tiled gate", c)
    FOOT.append((-14.1, 89.4, 4, 2, -15))
    b = MB()
    x, y = -46.5, 95.6
    wl(b, x, y, 35)
    b.box((0, 0, 1.0), (1.35, 0.06, 0.75), M["plaster_grey"])
    [b.box((s, 0, 0.35), (0.07, 0.07, 0.9), M["iron"]) for s in (-0.55, 0.55)]
    b.frame()
    wall_run(b, [(-20.5, 85.2), (-24.2, 86.1)], 0.8, BO, cap=None, t=0.3)
    wall_run(b, [(-24.2, 86.1), (-28.4, 86.3)], 1.0, BO, cap=None, t=0.26)
    bricks_pile(b, -20.3, 84.2, 1.8, 1.0, 1.1, -12, 4, "brick_new")
    [bamboo_heap(b, -42 + i * 2.5, 99 + i * 0.8, 5, 20 + i * 14, 4, 0.1, i, "wood_old") for i in range(2)]
    for i in range(3):
        X = [(-61 + i * 2.4, 104.5 + i * 1.9), (-58 + i * 2.4, 107.4 + i * 1.9)]
        P0 = np.array(X[0])
        P1 = np.array(X[1])
        t = np.linspace(0, 1, 9)
        d = P1 - P0
        u = d / np.linalg.norm(d)
        n_ = np.array([-u[1], u[0]])
        G = np.array(
            [
                (
                    *(P0 + d * a + n_ * o * 0.55 * math.sin(math.pi * min(1, max(0, 0.06 + a * 0.88)))),
                    -1.62 + 0.42 * abs(o) ** 2 + 0.35 * (2 * a - 1) ** 4,
                )
                for a in t
                for o in np.linspace(-1, 1, 5)
            ]
        )
        b.grid(G, 9, 5, M["wood_old"])
        b.grid(G + [0, 0, 0.03], 9, 5, M["wood_brown"], flip=True)
    b.obj("River bank things", c)


def nw(c):
    """C: north-west corner"""
    BH = [(3.75, "cream_house"), (1e9, BO)]

    def big(b, w, d, h):
        F = side(w, d, "W")
        fb(b, F, -3.0, 1.05, -0.02, 0.75, 0.75, 0.95, "door_red")
        fb(b, F, -3.0, 1.05, -0.02, 0.95, 3.05, 3.17, "plaster_dark")
        [fb(b, F, s - 0.05, s + 0.05, 0.62, 0.72, 0.95, 3.05, "win_white") for s in np.arange(-2.95, 1.05, 0.44)]
        [fb(b, F, s0, s1, 0.63, 0.70, q - 0.02, q + 0.02, "win_white") for s0, s1 in ((-3, 1.0),) for q in (1.55, 2.3)]
        quad(b, F, -2.95, 1.0, 0.95, 3.05, "glass_dark", 0.60)
        [
            b.add(
                np.array([F(s, 0, 0.95), F(s, 0.7, 0.95), F(s, 0.7, 3.05), F(s, 0, 3.05)]),
                [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)],
                "glass_dark",
            )
            for s in (-2.98, 1.02)
        ]
        fb(b, F, -3.4, 2.0, -0.02, 0.10, 3.62, 3.8, "plinth_blue")
        fb(b, F, -0.65, -0.25, 0, 0.05, 4.35 - 0.9, 4.75 - 0.9, "door_red")
        fb(b, F, -1.0, 1.8, -0.02, 0.95, 3.95 + 0.35, 4.08 + 0.35, "cement")
        [fb(b, F, s - 0.012, s + 0.012, 0.88, 0.91, 4.43, 5.3, "iron") for s in np.arange(-1, 1.8, 0.13)]
        fb(b, F, -1.0, 1.8, 0.86, 0.93, 5.28, 5.34, "wood_brown")
        b.add(
            np.array([F(-0.1, 0.95, 5.34), F(0.55, 0.95, 5.34), F(0.55, 0.97, 4.5), F(-0.1, 0.97, 4.45)]),
            [(3, 2, 1, 0)],
            "cloth_red",
        )
        b.add(
            np.array([F(0.7, 0.95, 5.34), F(1.6, 0.95, 5.34), F(1.6, 0.97, 4.7), F(0.7, 0.97, 4.75)]),
            [(3, 2, 1, 0)],
            "cloth_blue",
        )
        band_quoins(b, F, 2.72, 3.0, 5.2, "door_red", "white_trim", 0.12, 0.10, 0.03)
        band_quoins(b, F, 3.58, 3.0, 5.2, "door_red", "white_trim", 0.12, 0.10, 0.03)
        t = np.linspace(0, math.pi, 11)
        [
            b.box(
                F(3.15 + 0.43 * math.cos(a), 0.0, 5.2 + 0.43 * math.sin(a)),
                (0.06, 0.12, 0.12),
                M["door_red" if i % 2 else "white_trim"],
            )
            for i, a in enumerate(t)
        ]
        FN = side(w, d, "N")
        fb(b, FN, -w / 2, w / 2, -0.02, 0.30, 3.45, 3.56, "plaster_dark")
        [fb(b, FN, s - 0.2, s + 0.2, 0, 0.03, 3.1, 3.35, "door_red") for s in (-2.6, 2.4)]

    H(
        c,
        "Big brick and cream house",
        -33.4,
        75.2,
        9.6,
        7.2,
        -3,
        st=2,
        fh=3.35,
        wall=BH,
        ops=dict(
            N=[
                W_(-3.6, 1.3, 1.2, 1.35, st="shut", leaf="door_red", fr="door_red", shd=0.5),
                W_(-1.4, 1.3, 1.2, 1.35, st="shut", leaf="door_red", fr="door_red", shd=0.5),
                W_(0.9, 1.0, 1.2, 1.35, fr="door_red", shd=0.5),
                W_(3.2, 1.0, 1.2, 1.35, fr="door_red", shd=0.5),
                W_(-3.2, 1.5, 4.3, 1.2, st="shut", leaf="door_red", fr="door_red", sh=""),
                W_(-0.6, 0.7, 4.5, 0.7, fr="door_red", sh=""),
                W_(2.6, 0.7, 4.5, 0.7, fr="door_red", sh=""),
            ],
            W=[
                D_(1.6, 0.85, 0.5, 2.1, leaf="door_grey", fr="win_white", sh=""),
                W_(3.15, 0.75, 3.0, 2.62, st="bars", fr="wood_brown", arch=0.36, sh="", sill=0),
                D_(0.4, 0.9, 4.42, 2.0, leaf="wood_brown", sh="", steps=0),
            ],
            S=[W_(-2, 1.1), W_(2, 1.1), W_(-2, 1.1, 4.3), W_(2, 1.1, 4.3)],
            E=[W_(0, 1.2), W_(0, 1.2, 4.3)],
        ),
        par=0.35,
        parm=BO,
        cop=BO,
        over=0.10,
        slab="cement",
        plinth=0.45,
        pm="plinth_blue",
        extra=big,
        room=(1.5, 1.0, 3.2, 3.0, 1.6, BO),
        pipes=[("W", 2.1)],
    )
    b = MB()
    wall_run(b, [(-29.5, 79.3), (-37.6, 79.6)], 1.6, "plaster_dark", t=0.16)
    wall_run(b, [(-37.6, 79.6), (-38.4, 79.0)], 1.5, "plaster_dark")
    b.obj("Grey yard wall", c)
    H(
        c,
        "Brick tile hut",
        -24.0,
        82.4,
        5.4,
        3.8,
        -10,
        wall=[(1.2, BO), (1e9, BO)],
        ops=dict(
            N=[W_(-0.4, 1.5, 1.0, 1.1, st="shut", leaf="door_black", fr="door_black", sh="")],
            W=[W_(0, 0.7, 1.3, 0.7, sh="")],
        ),
        fh=2.25,
        plinth=0.1,
        roof="gable",
        pitch=1.05,
        rm="tile:tile_red",
    )
    H(
        c,
        "Long tile house",
        -36.75,
        66.9,
        3.4,
        8.0,
        0,
        wall=[(1e9, BO)],
        ops=dict(W=[W_(3.0, 0.8, 1.1, 0.9, st="shut", sh="")], S=[D_(0, 0.9, 0.15, 1.8, sh="", leaf="wood_old")]),
        fh=2.15,
        plinth=0.15,
        roof="gable",
        axis="y",
        pitch=1.15,
    )
    # bamboo mat hut with tin doors
    H(
        c,
        "Bamboo mat hut",
        -46.8,
        79.6,
        6.2,
        6.6,
        -4,
        wall="mat_weave",
        ops=dict(
            E=[D_(-1.3, 2.3, 0.1, 2.0, st="tin", leaf="tin_grey", fr="wood_old", sh="", steps=0)],
            S=[D_(-1.2, 2.6, 0.1, 2.0, st="tin", leaf="tin_grey", fr="wood_old", sh="", steps=0)],
        ),
        fh=2.4,
        plinth=0.08,
        roof="gable",
        axis="y",
        pitch=1.5,
        gablem="mat_weave",
        extra=lambda b, w, d, h: [
            b.box((sx * w / 2, sy * d / 2, h / 2), (0.22, 0.22, h + 0.2), M[BO]) for sx in (-1, 1) for sy in (-1, 1)
        ],
    )
    H(
        c,
        "Small brick house",
        -57.5,
        80.5,
        6.4,
        5.4,
        -4,
        wall="brick_wall",
        ops=dict(
            E=[D_(1.2, 0.95, 0.4, 2.05, leaf="door_grey", sh="flat"), W_(-1.2, 1.0, 1.2, 1.1)],
            S=[W_(-1.4, 1.0, 1.2, 1.2), W_(1.6, 1.0, 1.2, 1.2)],
        ),
        par=0.3,
        parm="brick_wall",
        cop="brick_wall",
        room=(1.4, 0.6, 2.8, 3.2, 2.4, "brick_wall"),
        rooms_ops=dict(E=[W_(0, 0.8, 1.0, 1.0, sh="")], S=[W_(0, 0.8, 1.0, 1.0, sh="")]),
    )
    H(
        c,
        "Tin kitchen hut",
        -52.8,
        83.2,
        2.6,
        2.6,
        0,
        wall="mat_weave",
        ops=dict(E=[D_(0, 0.9, 0.1, 1.7, st="open", sh="", steps=0)]),
        fh=1.9,
        plinth=0.05,
        roof="gable",
        pitch=0.8,
    )
    H(
        c,
        "Long tile shed",
        -51.4,
        71.6,
        8.6,
        4.4,
        0,
        wall=BO,
        ops=dict(
            S=[
                W_(-2.6, 1.0, 1.0, 0.9, st="slats", sh=""),
                D_(0.4, 0.9, 0.15, 1.75, sh="", leaf="wood_old", steps=0),
                W_(2.8, 1.0, 1.0, 0.9, st="slats", sh=""),
            ],
            E=[W_(0, 0.9, 1.1, 0.9, st="shut", sh="")],
        ),
        fh=2.05,
        plinth=0.15,
        roof="gable",
        pitch=1.25,
    )
    # brick house with the arched tower window
    H(
        c,
        "Brick house with tower",
        -55.6,
        61.6,
        8.4,
        8.0,
        0,
        wall="brick_wall",
        ops=dict(
            N=[
                W_(-2.4, 1.2, 1.2, 1.3, st="slats", fr="win_white", sh=""),
                W_(1.2, 1.2, 1.2, 1.3, st="slats", fr="win_white", sh=""),
            ],
            E=[D_(2.4, 0.95, 0.4, 2.05, sh="flat", leaf="door_grey"), W_(-1.6, 1.1, 1.2, 1.2)],
        ),
        plinth=0.45,
        pm="white_trim",
        par=0.35,
        parm="brick_wall",
        cop="brick_wall",
        room=(1.8, 1.6, 4.4, 4.4, 2.9, "brick_wall"),
        rooms_ops=dict(
            E=[W_(0, 1.0, 0.9, 1.5, st="bars", arch=0.5, sh="", ring="white_trim")],
            N=[W_(0, 1.0, 0.9, 1.5, st="bars", arch=0.5, sh="", ring="white_trim")],
        ),
        extra=lambda b, w, d, h: [
            cover(b, "tin:tin_rust", (-0.7, 3.95 + 0.2, h + 3.02), (5.0, 0, 0), (0, -5.0, 0.35), 7)
        ],
    )
    b = MB()
    gate(
        b,
        (-46.6, 61.6),
        (-46.6, 63.0),
        2.35,
        "door_grey",
        "solid",
        pier="plaster_grey",
        pw=0.7,
        ph=2.6,
        lintel=(0.14, "cement"),
    )
    b.frame()
    wall_run(b, [(-46.6, 65.2), (-46.4, 63.9)], 2.3, "plaster_grey", t=0.18)
    wall_run(b, [(-46.6, 65.3), (-50.2, 65.4)], 2.3, "plaster_grey", t=0.18, cap="cement")
    wall_run(b, [(-42.4, 61.4), (-42.2, 57.2), (-41.8, 53.0)], 0.95, BO, cap=None, t=0.25)
    wall_run(b, [(-42.4, 61.4), (-46.4, 61.0)], 0.9, BO, cap=None, t=0.25)
    wall_run(b, [(-42.2, 57.2), (-49.5, 56.6)], 0.75, BO, cap=None, t=0.25)
    fence(b, [(-42.6, 62.4), (-46.2, 62.3)], 0.8, step=0.9, rails=2)
    straw_wall(b, [(-44.0, 66.1), (-46.6, 66.2)], 1.6, 0.9, "jute", 5)
    bricks_pile(b, -43.9, 68.6 + 0.9, 2.2, 1.4, 1.15, 4, 2)
    bricks_pile(b, -44.6, 74.6, 1.6, 1.3, 1.2, 0, 6)
    bricks_pile(b, -45.2, 71.8, 2.6, 1.0, 1.0, 2, 8)
    b.box((-43.0, 75.8, 0.8), (0.4, 0.4, 1.7), M["plaster_dark"])
    wl(b, -46.2, 69.1, 2)
    cover(b, "thatch:thatch", (-1.1, -0.9, 1.55), (2.3, 0, 0), (0, 1.7, 0.35))
    [
        b.tube([(sx * 1.0, sy * 0.75, -0.1), (sx * 1.0, sy * 0.75, 1.6 + 0.15 * sy)], 0.04, M["bamboo"], 6)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    b.frame()
    b.obj("Garden walls and grey gate", c)
    # a green three-wheeler parked on the side lane
    b = MB()
    wl(b, -55.0, 68.0, 0)
    b.b2((-1.4, -0.55, 0.45), (0.7, 0.55, 0.62), M["iron"])
    b.b2((-1.35, -0.5, 0.62), (-0.1, 0.5, 1.15), M["green_paint"])
    b.b2((-1.4, -0.55, 1.15), (0, 0.55, 1.22), M["green_light"])
    [b.torus((x, y, 0.32), 0.27, 0.055, M["blk"], 20, 6) for x, y in ((-1.0, -0.52), (-1.0, 0.52), (1.1, 0))]
    b.tube([(0.7, 0, 0.55), (1.1, 0, 0.9), (1.0, 0, 1.15)], 0.03, M["iron"], 6)
    b.tube([(1.0, -0.35, 1.15), (1.0, 0.35, 1.15)], 0.018, M["iron"], 6)
    b.frame()
    b.obj("Green cart", c)
    # inner houses seen over the walls
    H(
        c,
        "Inner house with grey roof",
        -23.4,
        61.8,
        6.8,
        7.4,
        2,
        wall="plaster_grey",
        ops=dict(W=[W_(-1.8), W_(1.6)], N=[W_(-1.4), D_(1.4, sh="flat")]),
        st=1,
    )
    H(
        c,
        "Inner white house",
        -16.2,
        61,
        5,
        8,
        2,
        wall="white_house",
        ops=dict(N=[W_(0)], E=[D_(0, sh="flat"), W_(2.4)]),
        st=1,
    )
    H(
        c,
        "Inner tile house",
        -15.6,
        52.4,
        7,
        4.6,
        4,
        wall="mud_wall",
        ops=dict(E=[W_(0, 0.8, 1.0, 0.9, sh="")], S=[D_(0, 0.9, 0.2, 1.8, sh="")]),
        fh=2.2,
        roof="gable",
    )
    H(
        c,
        "Tile house north",
        -11.6,
        70.0,
        8.0,
        5.0,
        -12,
        wall="white_house",
        ops=dict(N=[W_(-2, 0.9), W_(2, 0.9)], E=[D_(0, 0.9)]),
        fh=2.4,
        roof="gable",
        pitch=1.4,
    )


def west(c):
    """D: the west lane"""

    def brickhouse(b, w, d, h):
        F = side(w, d, "W")
        zz = h + 0.13
        for k, L in (("S", 3.6), ("N", 3.6), ("W", 4.0), ("E", 4.0)):
            FF = side(3.6, 4.0, k, -w / 2 + 1.8, -d / 2 + 2.2)
            facade(
                b,
                lambda s, o, z, FF=FF: FF(s, o, z + zz - 0.13),
                L,
                2.7,
                [dict(W_(0, 1.0, 0.9, 1.4, st="bars", arch=0.5, sh=""))] if k in "WS" else [],
                BR,
                -0.05,
            )
        cover(b, "tin:tin_rust", (-w / 2 - 0.35, -d / 2 - 0.1, zz + 2.62), (0, 4.6, 0), (4.3, 0, 0.35), 3)
        fb(b, F, -1.2, 2.6, 0.02, 0.30, 3.0, 3.08, "cement")

    H(
        c,
        "Unplastered brick house",
        -31.6,
        45.0,
        7.6,
        11.2,
        1,
        wall=BR,
        ops=dict(
            W=[
                W_(-4.0, 1.35, 1.15, 1.35, st="grid", fr="wood_old", sh="arc", shd=0.75, bar="iron"),
                W_(-1.6, 1.35, 1.15, 1.35, st="grid", fr="wood_old", sh="arc", shd=0.75),
                D_(1.4, 1.15, 0.5, 2.15, leaf="door_yellow", fr="wood_old", sh=""),
                W_(3.9, 1.35, 1.2, 1.3, st="slats", fr="win_white", bar="win_white", sh="arc", shd=0.7),
            ],
            N=[
                W_(-1.7, 1.35, 1.15, 1.35, st="grid", fr="wood_old", sh="arc", shd=0.75),
                W_(1.6, 1.35, 1.15, 1.35, st="grid", fr="wood_old", sh="arc", shd=0.75),
            ],
            S=[
                W_(-2.3, 1.4, 1.2, 1.3, st="slats", fr="win_white", bar="win_white", sh="arc", shd=0.7),
                W_(0.4, 1.4, 1.2, 1.3, st="slats", fr="win_white", bar="win_white", sh="arc", shd=0.7),
            ],
        ),
        fh=3.2,
        plinth=0.4,
        pm=BR,
        par=0.35,
        parm=BR,
        cop="cement",
        over=0.06,
        pipes=[("N", 2.9), ("S", 2.9)],
        extra=brickhouse,
    )
    b = MB()
    steps(b, -35.6, 43.8, -90, 1.6, 2, 0.22, 0.4, "cement")
    for a, h in (((-35.9, 38.0), 1.9), ((-34.0, 38.2), 2.3)):
        pass
    wall_run(b, [(-36.2, 37.8), (-36.8, 35.6)], 1.75, BR, cap=None, t=0.26)
    wall_run(b, [(-36.8, 34.6), (-38.6, 32.8)], 2.05, BR, cap=None, t=0.26)
    wall_run(b, [(-38.6, 32.8), (-42.2, 29.6)], 1.55, BR, cap=None, t=0.26)
    wall_run(b, [(-36.2, 37.8), (-31, 37.9)], 2.2, BR, cap=None, t=0.26)
    wall_run(b, [(-42.2, 29.6), (-38.8, 25.6)], 1.5, BR, cap=None, t=0.26)
    wl(b, -37.0, 40.4, 90)
    for r_ in range(2):  # roof tiles stacked upright against the wall
        for i in range(13):
            b.q = np.random.default_rng(i + r_ * 40).random()
            b.add(
                np.array(
                    [
                        (i * 0.2 - 1.3, -0.35 - r_ * 0.3, 0.02),
                        (i * 0.2 - 1.13, -0.35 - r_ * 0.3, 0.02),
                        (i * 0.2 - 1.13, -0.12 - r_ * 0.3, 0.46),
                        (i * 0.2 - 1.3, -0.12 - r_ * 0.3, 0.46),
                    ]
                ),
                [(0, 1, 2, 3), (3, 2, 1, 0)],
                "tile_red",
            )
    b.q = 0.5
    b.frame()
    heap(b, -33.6, 53.2, 1.9, 1.4, 0.75, "clay", 2)
    wall_run(b, [(-36.0, 51.3), (-36.2, 54.2)], 0.25, "cement", cap=None, t=0.4)
    [bricks_pile(b, -36.9 - 0.1 * i, 51.6 + i * 0.7, 0.5, 0.25, 0.18, 80 + i * 7, i + 20, mess=0.2) for i in range(4)]
    H(
        c,
        "Yellow-stained outhouse",
        -31.6,
        56.0,
        3.4,
        2.6,
        0,
        wall="cream_house",
        ops={},
        fh=1.9,
        plinth=0.05,
        par=0,
        over=0.1,
    )
    b.obj("Broken brick walls", c)
    H(
        c,
        "Mud and brick tile house",
        -45.0,
        46.8,
        6.0,
        8.2,
        2,
        wall=[(1.75, "mud_base"), (1e9, BO)],
        ops=dict(
            N=[],
            E=[
                W_(-1.8, 0.7, 0.9, 0.9, st="bars", fr="wood_old", sh=""),
                D_(1.4, 0.9, 0.1, 1.75, sh="", leaf="wood_old", steps=0),
            ],
        ),
        fh=2.3,
        plinth=0.1,
        roof="gable",
        axis="y",
        pitch=1.7,
    )
    H(
        c,
        "Mud tile house",
        -44.5,
        38.2,
        4.6,
        7.2,
        -3,
        wall="mud_wall",
        ops=dict(
            E=[
                W_(-1.6, 0.75, 1.0, 1.0, st="bars", fr="wood_old", sh=""),
                D_(1.7, 0.95, 0.1, 1.8, st="open", in_="void", sh="", steps=0),
                W_(3.0, 0.6, 1.0, 0.8, sh=""),
            ]
        ),
        fh=2.1,
        plinth=0.12,
        roof="gable",
        axis="y",
        pitch=1.2,
    )
    b = MB()
    cover(b, "tile:tile_red", (-41.7, 35.0, 1.75), (0, 3.4, 0), (-1.4, 0, 0.5), 9)
    [b.tube([(-41.7, 35.2 + i * 1.5, -0.1), (-41.7, 35.2 + i * 1.5, 1.75)], 0.06, M["wood_old"], 6) for i in range(3)]
    b.obj("Lean-to roof", c)
    H(
        c,
        "Old tile house",
        -55.0,
        31.4,
        7.6,
        4.6,
        -14,
        wall=[(1e9, BO)],
        ops=dict(
            S=[
                W_(-2.7, 0.8, 0.9, 1.0, sh=""),
                D_(-0.6, 1.1, 0.12, 1.8, leaf="door_black", sh="", steps=0),
                W_(1.8, 1.3, 0.9, 1.1, st="grid", fr="door_black", sh=""),
            ],
            E=[],
        ),
        fh=2.05,
        plinth=0.12,
        roof="gable",
        pitch=1.75,
        extra=lambda b, w, d, h: [quad(b, side(w, d, "S"), -3.75, -1.3, 0.1, 2.1, "white_wash", 0.006)],
    )
    b = MB()
    bricks_pile(b, -51.8, 24.4, 2.8, 1.3, 1.35, 20, 3)
    bricks_pile(b, -52.4, 27.4, 3.2, 1.6, 1.15, -10, 5, mess=0.4)
    heap(b, -55.6, 26.6, 1.6, 1.2, 0.9, "clay", 4)
    bamboo_heap(b, -53.4, 28.6, 3.4, -20, 10, 0.25, 8, "wood_old")
    [
        b.tube(
            [
                (-49.2 + 0.18 * (i % 4), 30.4 + 0.2 * (i // 4), zh(-49, 30) + 0.1 + 0.17 * (i // 4)),
                (-47.8 + 0.18 * (i % 4), 31.6 + 0.2 * (i // 4), zh(-49, 30) + 0.1 + 0.17 * (i // 4)),
            ],
            0.08,
            M["terracotta"],
            8,
        )
        for i in range(12)
    ]
    cone_stack(b, -60.8, 37.2, 2.2, 1.4, 1.2, "jute", "thatch", 4)
    cone_stack(b, -64.0, 35.0, 1.7, 1.2, 1.0, "jute", "thatch", 5)
    wall_run(b, [(-60.5, 24), (-60.8, 33)], 1.6, BO, cap=None, t=0.25)
    b.obj("New bricks and granaries", c)
    FOOT.extend([(-52, 26, 4.4, 5, 0), (-61, 36.6, 6, 5, 0)])

    def arcade(b, w, d, h):
        F = side(w, d, "E")
        fb(b, F, -w / 2, w / 2, 0, 1.0, 3.35, 3.5, "cement")
        [
            arch_poly(b, F, s, 5.2, 1.0, 0.5, "void", 0.01) or quad(b, F, s - 0.5, s + 0.5, 4.4, 5.2, "void", 0.01)
            for s in (-3.5, -2.0, -0.5)
        ]

    H(
        c,
        "Old two-storey house",
        -67.5,
        26.5,
        11,
        12,
        0,
        st=2,
        wall=[(3.6, "plaster_dark"), (1e9, "cream_house")],
        ops=dict(
            E=[W_(-3, 1.1, 1.2), D_(0, 1.0), W_(3, 1.1, 1.2), W_(2.5, 1.2, 4.4)], N=[W_(-3, 1.1, 4.4), W_(2, 1.1, 4.4)]
        ),
        par=0.9,
        parm=BO,
        cop=BO,
        over=0.45,
        extra=arcade,
        room=(2.6, 2.5, 4.0, 4.2, 2.6, "cream_house"),
    )
    H(
        c,
        "Old brick block",
        -66,
        41,
        10,
        8.5,
        3,
        st=2,
        wall=BO,
        ops=dict(E=[W_(-2, 1.1, 1.2), W_(2, 1.1, 1.2), W_(-2, 1.1, 4.3), W_(2, 1.1, 4.3)], S=[W_(0, 1.1, 4.3)]),
        par=0.6,
        parm=BO,
        cop=BO,
    )
    H(
        c,
        "Grey two-storey block",
        -66.5,
        14.6,
        10,
        9.5,
        0,
        st=2,
        wall="plaster_grey",
        ops=dict(
            E=[W_(-3, 1.2, 1.2), W_(0, 1.2, 1.2), W_(3, 1.2, 1.2), W_(-3, 1.2, 4.3), W_(0, 1.2, 4.3), W_(3, 1.2, 4.3)],
            N=[W_(-2, 1.1, 4.3), W_(2, 1.1, 4.3)],
        ),
        par=0.8,
        over=0.6,
        tanks=[(1, 2, "tank_black")],
    )

    # cream house with balusters and the grey tower
    def tower(b, w, d, h):
        [
            balusters(b, p, q, h + 0.12, 0.62, "white_trim")
            for p, q in (((-w / 2, -d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (w / 2 - 2.8, d / 2)))
        ]
        F = side(w, d, "W")
        fb(b, F, -d / 2, d / 2, -0.02, 0.65, 3.35, 3.47, "plaster_dark")
        fb(b, F, -d / 2 + 0.2, d / 2 - 0.2, 0, 0.02, 4.05, 4.2, "door_red")

    H(
        c,
        "Cream house with balusters",
        -27.0,
        31.4,
        7.6,
        8.2,
        2,
        st=2,
        fh=3.25,
        wall=[(3.45, "white_house"), (1e9, "cream_house")],
        ops=dict(
            W=[
                D_(-2.6, 0.9, 0.4, 2.0, leaf="door_blue", fr="door_blue", sh=""),
                W_(0, 1.1, 1.2, 1.2, st="shut", leaf="door_blue", fr="door_blue"),
                W_(-1.2, 2.9, 4.35, 1.3, st="grid", fr="win_white", bar="win_white"),
                W_(2.2, 1.4, 4.35, 1.3, st="grid", fr="win_white", bar="win_white"),
            ],
            N=[W_(-1.5, 1.3, 4.35, 1.3, st="grid", fr="win_white", bar="win_white"), W_(1.8, 1.2, 1.2, 1.2)],
        ),
        par=0,
        over=0.55,
        extra=tower,
    )
    H(
        c,
        "Grey stair tower",
        -25.0,
        38.0,
        3.4,
        4.2,
        2,
        st=3,
        fh=3.1,
        wall="tower_grey",
        ops=dict(
            W=[
                W_(0, 0.7, 1.6, 1.1, st="glass", fr="win_grey", sh=""),
                W_(0, 0.7, 5.0, 1.3, st="glass", fr="win_grey", sh=""),
                W_(0, 0.7, 8.0, 1.1, st="glass", fr="win_grey", sh=""),
            ],
            N=[W_(0, 0.7, 5.0, 1.3, st="glass", fr="win_grey", sh="")],
        ),
        par=0.4,
        over=0.15,
    )
    H(c, "Inner brick house", -17.5, 41.0, 6.5, 6.0, 0, wall=BO, ops=dict(E=[W_(-1.4), D_(1.2)], N=[W_(0)]))
    H(
        c,
        "Inner green house",
        -16.6,
        29.5,
        7.0,
        8.0,
        0,
        st=2,
        wall="green_house",
        ops=dict(E=[W_(-2), W_(2), W_(-2, 1.1, 4.3), W_(2, 1.1, 4.3)], S=[W_(0, 1.1, 4.3)]),
        par=0.6,
    )
    H(
        c,
        "Inner tile shed",
        -10.6,
        36.6,
        4.0,
        6.0,
        8,
        wall="mud_wall",
        ops=dict(E=[D_(0, 0.9, 0.15, 1.8, sh="", steps=0)]),
        fh=2.0,
        plinth=0.1,
        roof="gable",
        axis="y",
    )


def southwest(c):
    """E: red building, cream and brown houses, turquoise house, mango garden"""
    # red building and the diamond pattern gate
    b = MB()
    H(
        c,
        "Red small building",
        -43.6,
        23.0,
        4.2,
        5.2,
        6,
        wall="red_wall",
        ops=dict(
            W=[
                W_(1.1, 1.1, 1.0, 1.6, st="louver", fr="wood_old", leaf="wood_old", sh="flat", shd=0.6),
                W_(-1.2, 1.0, 3.0, 0.35, st="slats", fr="red_wall", sh="", sill=0),
                W_(1.0, 0.8, 3.0, 0.35, st="slats", fr="red_wall", sh="", sill=0),
            ],
            N=[],
        ),
        fh=3.4,
        plinth=0.25,
        pm="cement",
        par=0.35,
        parm="red_wall",
        cop="plaster_dark",
        over=0.12,
    )
    p, q = (-46.0, 20.0), (-46.7, 16.2)
    F, L = gate(
        b, p, q, 1.45, "lilac", "solid", bar="steel", pier="red_wall", pw=0.45, ph=2.35, lintel=(0.22, "cement")
    )
    for i in range(3):
        s = -L / 2 + L * (i + 0.5) / 3
        poly(b, F, [(s - L / 6, 0.78), (s, 0.50), (s + L / 6, 0.78), (s, 1.06)], "tower_grey", 0.03)
    fb(b, F, -L / 2, L / 2, 0.0, 0.03, 1.12, 1.42, "lilac")
    quad(b, F, 0.55, 1.05, 1.0, 1.4, "sign_yellow", 0.05)
    b.frame()
    b.obj("Diamond gate", c)

    def creamtop(b, w, d, h):
        F = side(w, d, "W")
        [fb(b, F, -d / 2 - 0.05, d / 2 + 0.05, -0.02, 0.40, q, q + 0.1, "cement") for q in (3.4,)]
        fb(b, F, -d / 2, -0.2, -0.02, 0.4, 9.55, 9.65, "cement")
        [quad(b, F, s, s + 0.3, 5.0, 5.25, "void", 0.008) for s in (-2.2, 2.0)]

    H(
        c,
        "Cream three-storey house",
        -38.8,
        14.6,
        8.4,
        7.6,
        3,
        st=3,
        fh=3.15,
        wall="cream_house",
        ops=dict(
            W=[
                W_(-2.2, 1.2, 1.2, 1.4, st="grid", fr="wood_old", bar="win_white", shd=0.5),
                W_(0.4, 1.1, 1.2, 1.4, st="grid", fr="wood_old", bar="win_white", shd=0.5),
                W_(2.5, 1.1, 1.2, 1.4, st="grid", fr="wood_old", bar="win_white", shd=0.5),
                W_(-2.0, 1.5, 4.4, 1.3, st="grid", fr="blue_trim", bar="win_white", shd=0.5),
                W_(0.6, 1.2, 4.4, 1.3, st="grid", fr="wood_old", bar="win_white", shd=0.5),
                W_(2.6, 1.1, 4.4, 1.3, st="shut", fr="wood_old", leaf="wood_old", shd=0.5),
                W_(-1.8, 2.0, 7.6, 1.2, st="grid", fr="blue_trim", bar="win_white", sh=""),
            ],
            N=[
                W_(-2, 1.2, 1.2, 1.4),
                W_(1.6, 1.2, 1.2, 1.4),
                W_(-2, 1.8, 4.4, 1.3, st="grid", fr="blue_trim", bar="win_white"),
                W_(1.6, 1.8, 4.4, 1.3, st="grid", fr="blue_trim", bar="win_white"),
                W_(-1.8, 2.2, 7.6, 1.2, st="grid", fr="blue_trim", bar="win_white"),
            ],
            S=[W_(-1.6, 1.2, 1.2, 1.4), W_(-1.6, 1.2, 4.4, 1.4), W_(1.8, 1.2, 4.4, 1.4)],
        ),
        par=0.75,
        over=0.35,
        cop="plaster_dark",
        extra=creamtop,
        pipes=[("W", -1.0), ("S", 0.6)],
        tanks=[(2, 1.5, "tank_black")],
    )
    b = MB()
    wall_run(
        b,
        [(-46.9, 15.8), (-47.2, 12.2), (-47.3, 8.4)],
        1.25,
        "red_wall",
        cap="cement",
        t=0.16,
        pier=3.4,
        pierm="red_wall",
    )
    wall_run(
        b,
        [(-47.3, 7.0), (-46.7, 3.2), (-46.4, 0.9)],
        1.25,
        "red_wall",
        cap="cement",
        t=0.16,
        pier=3.2,
        pierm="red_wall",
    )
    F, L = gate(
        b,
        (-47.3, 8.15),
        (-47.3, 7.2),
        1.95,
        "cream_house",
        "solid",
        bar="wood_old",
        pier="red_wall",
        pw=0.35,
        ph=2.35,
        lintel=(0.2, "plinth_blue"),
    )
    quad(b, F, -0.2, 0.3, 1.35, 1.8, "sign_yellow", 0.05)
    b.frame()
    wall_run(b, [(-46.0, 20.6), (-46.0, 20.3)], 1.3, "red_wall")
    b.obj("Red compound wall", c)

    # brown two-storey house: blue bands, green checks towards the lane
    def brown(b, w, d, h):
        F = side(w, d, "W")
        for i, s in enumerate(np.arange(-d / 2 + 0.14, d / 2 - 0.1, 0.30)):
            fb(b, F, s - 0.008, s + 0.008, 0, 0.006, 0.5, h - 0.35, "green_paint")
            for j in range(int((h - 1.2) / 0.52)):
                z = 0.75 + j * 0.52 + (0.26 if i % 2 else 0)
                quad(b, F, s - 0.02, s + 0.13, z, z + 0.13, "green_paint", 0.010)
                quad(b, F, s, s + 0.3, z + 0.05, z + 0.062, "green_paint", 0.007)
        for k, L in (("N", w), ("W", d), ("S", w)):
            FF = side(w, d, k)
            fb(b, FF, -L / 2 - 0.02, L / 2 + 0.02, 0, 0.06, 3.35, 3.55, "blue_band")
            fb(b, FF, -L / 2 - 0.4, L / 2 + 0.4, -0.02, 0.42, h - 0.34, h - 0.18, "blue_band")
            fb(b, FF, -L / 2 - 0.41, L / 2 + 0.41, -0.02, 0.43, h - 0.18, h - 0.04, "white_trim")
        FN = side(w, d, "N")
        [fb(b, FN, s - 0.75, s + 0.75, -0.02, 0.35, 4.20, 4.32, "plaster_dark") for s in (5.0, 1.8, -2.5)]
        [b.box((s, -d / 2 - 1.6, 1.7), (0.34, 0.34, 3.4), M["brown_house"]) for s in (-w / 2 + 0.6, -1.0, w / 2 - 0.6)]
        b.b2((-w / 2, -d / 2 - 1.9, 3.35), (w / 2, -d / 2, 3.5), M["green_house"])
        b.b2((-w / 2, -d / 2 - 1.8, -0.3), (w / 2, -d / 2, 0.35), M["hall_red"])

    g = dict(st="grid", fr="wood_brown", bar="win_white")
    H(
        c,
        "Brown house with blue bands",
        -38.6,
        4.8,
        14.2,
        6.6,
        2,
        st=2,
        fh=3.15,
        wall="brown_house",
        ops=dict(
            N=[
                W_(5.0, 1.5, 4.32, 1.35, sh="flat", **g),
                W_(1.8, 1.1, 4.32, 1.1, sh="flat", **g),
                W_(-2.5, 1.5, 4.32, 1.35, sh="flat", **g),
                W_(4.6, 1.6, 1.2, 1.2, st="louver", fr="win_grey", leaf="win_grey"),
                W_(0.8, 1.3, 1.2, 1.2, **g),
                W_(-3, 1.3, 1.2, 1.2, **g),
            ],
            S=[
                W_(-4, 1.4, 1.1, 1.4, **g),
                D_(-1, 1.1),
                W_(3, 1.4, 1.1, 1.4, **g),
                W_(-4, 1.4, 4.3, 1.4, **g),
                W_(3, 1.4, 4.3, 1.4, **g),
            ],
        ),
        par=0.45,
        parm="brown_house",
        cop="blue_band",
        over=0.35,
        extra=brown,
    )
    # grey-lilac house with the turquoise gate, banana in front
    H(
        c,
        "Grey-lilac house",
        -53.9,
        12.2,
        5.4,
        7.2,
        3,
        wall="lilac",
        ops=dict(
            E=[
                D_(2.3, 2.0, 0.12, 2.25, st="open", sh="flat", shm="plaster_dark", shd=0.55, steps=0),
                W_(-1.0, 0.75, 1.25, 1.1, st="slats", fr="wood_brown", bar="wood_brown", sh=""),
            ],
            S=[],
            N=[W_(0, 1.0)],
        ),
        fh=3.5,
        plinth=0.2,
        par=0.35,
        parm="lilac",
        cop="plaster_dark",
        over=0.08,
    )
    b = MB()
    wl(b, -51.1, 12.4, 3 + 90)
    F = lambda s, o, z: (s, -o, z)
    gate_leaf(b, F, 1.35, 2.3, 0.15, 2.2, "turq_light", "turq_deep", "sun")
    gate_leaf(b, F, 2.32, 3.25, 0.15, 2.2, "turq_light", "turq_deep", "sun")
    b.frame()
    wall_run(b, [(-50.9, 14.4), (-50.4, 17.0)], 0.55, "cement", t=0.2)
    H(
        c,
        "Lean-to garage",
        -53.6,
        17.4,
        5.0,
        3.2,
        3,
        wall="plaster_grey",
        ops=dict(E=[D_(0, 2.0, 0.1, 2.0, st="bars", leaf="wood_old", fr="turq", sh="", steps=0)]),
        fh=2.5,
        plinth=0.12,
        roof="shed",
        axis="S",
        pitch=0.8,
        rm="tin:tin_grey",
    )
    b.obj("Turquoise gate leaves", c)
    # turquoise single-storey house right on the lane
    tw = lambda s, w=1.5, z=1.0, h=1.5: W_(
        s, w, z, h, st="grid", fr="blue_trim", bar="iron", sh="flat", shm="white_trim", sillm="maroon_base"
    )
    H(
        c,
        "Turquoise house",
        -55.4,
        1.7,
        9.6,
        13.0,
        3,
        wall="turq",
        base=(0.42, "maroon_base"),
        ops=dict(
            E=[
                tw(-4.8, 1.3),
                tw(-1.9, 1.6),
                tw(1.2, 1.6),
                tw(4.4, 1.4),
                *[
                    W_(s, 0.35, 3.0, 0.3, st="grid", fr="white_trim", bar="white_trim", sh="", sill=0)
                    for s in (-3.4, -0.4, 2.8, 5.6)
                ],
            ],
            N=[tw(-2), tw(2)],
            S=[tw(2.0), D_(-2, 1.0, 0.4, 2.05, leaf="door_blue", fr="blue_trim")],
        ),
        fh=3.55,
        plinth=0.35,
        pm="maroon_base",
        par=0.75,
        parm="turq",
        cop="turq",
        over=0.10,
        slab="turq",
        room=(-1.5, 3.6, 5.0, 5.4, 2.7, "turq"),
        rooms_ops=dict(E=[W_(0, 1.2, 0.9, 1.2, fr="blue_trim")]),
        tanks=[(3, -3, "tank_blue")],
    )
    # mango garden behind the white and blue wall
    b = MB()
    P = [(-46.3, 0.6), (-45.9, -3.4), (-44.6, -7.4), (-40.4, -8.9), (-33.5, -9.4)]
    wall_run(b, P, 1.0, "white_wash", cap="white_wash", t=0.18, base=(0.2, "cement"))
    for a, q in zip(P[:-1], P[1:]):
        a = np.array(a)
        q = np.array(q)
        n = max(1, int(np.linalg.norm(q - a) / 1.6))
        [
            b.box(
                (*(a + (q - a) * (i + 0.5) / n), zh(*(a + (q - a) * (i + 0.5) / n)) + 0.90),
                (np.linalg.norm(q - a) / n + 0.02, 0.22, 0.12),
                M["blue_band"],
                math.atan2(*(q - a)[::-1]),
            )
            for i in range(n)
        ]
        [b.box((*(a + (q - a) * i / 3), zh(*a) + 1.45), (0.05, 0.05, 0.9), M["turq_deep"]) for i in range(4)]
        [b.tube([(*a, zh(*a) + z), (*q, zh(*q) + z)], 0.006, M["iron"], 3) for z in (1.35, 1.6, 1.82)]
    wl(b, -45.9, -2.6, 95)
    b.frame()
    wl(b, -45.6, -4.6, 102)
    [
        b.hexa(
            [(s * (1.5 - i * 0.38), -0.8 + i * 0.2, 2.05 + i * 0.15) for s in (-1, 1) for _ in (0,)] * 0
            or [
                (-1.5 + i * 0.3, -0.75 + i * 0.15, 2.05 + i * 0.14),
                (1.5 - i * 0.3, -0.75 + i * 0.15, 2.05 + i * 0.14),
                (1.5 - i * 0.3, 0.75 - i * 0.15, 2.05 + i * 0.14),
                (-1.5 + i * 0.3, 0.75 - i * 0.15, 2.05 + i * 0.14),
                (-1.2 + i * 0.3, -0.6 + i * 0.15, 2.19 + i * 0.14),
                (1.2 - i * 0.3, -0.6 + i * 0.15, 2.19 + i * 0.14),
                (1.2 - i * 0.3, 0.6 - i * 0.15, 2.19 + i * 0.14),
                (-1.2 + i * 0.3, 0.6 - i * 0.15, 2.19 + i * 0.14),
            ],
            m,
        )
        for i, m in enumerate(("green_house", "white_trim", "terracotta", "white_trim"))
    ]
    [b.box((s, 0, 1.0), (0.4, 0.4, 2.1), M["white_wash"]) for s in (-1.0, 1.0)]
    F = lambda s, o, z: (s, -o, z)
    quad(b, F, -0.8, 0.8, 0.1, 1.9, "pink_house", 0.0)
    quad(b, F, -0.8, 0.8, 0.1, 1.9, "pink_house", -0.02)
    [poly(b, F, [(s - 0.35, 1.0), (s, 0.4), (s + 0.35, 1.0), (s, 1.6)], "blue_band", 0.012) for s in (-0.4, 0.4)]
    b.frame()
    b.obj("Mango garden wall and gate", c)


def south_west_corner(c):
    """F: mustard house, pink house, turquoise verandah house, patterned-tile house"""

    def must(b, w, d, h):
        F = side(w, d, "S")
        zt = 2.75
        cover(b, "tile:tile_new", (-w / 2 - 0.3, -d / 2 - 1.75, zt - 0.35), (w + 0.6, 0, 0), (0, 1.8, 0.75), 3)
        for i, s in enumerate(np.linspace(-w / 2 + 0.15, w / 2 - 0.15, 7)):
            b.box((s, -d / 2 - 1.5, 1.25), (0.24, 0.24, 2.6), M["mustard"])
        FF = lambda s, o, z: (s, -d / 2 - 1.5 - o, z)
        for i in range(6):
            s0, s1 = -w / 2 + 0.27 + i * (w - 0.3) / 6, -w / 2 + 0.03 + (i + 1) * (w - 0.3) / 6 - 0.0
            if i == 2:
                gate_leaf(b, FF, s0, s1, 0.45, 2.3, "green_paint", "green_paint", "bars")
            else:
                fb(b, FF, s0, s1, -0.05, 0.05, -0.3, 0.95, "plaster_grey")
                [
                    fb(b, FF, x - 0.01, x + 0.01, -0.01, 0.01, 0.95, 2.4, "green_light")
                    for x in np.arange(s0 + 0.1, s1, 0.16)
                ]
                [
                    fb(b, FF, s0, s1, -0.012, 0.012, q - 0.01, q + 0.01, "green_light")
                    for q in np.arange(1.05, 2.4, 0.22)
                ]
            fb(b, FF, s0 - 0.2, s1 + 0.2, -0.06, 0.06, 2.35, 2.5, "mustard")
        b.b2((-w / 2, -d / 2 - 1.6, -0.4), (w / 2, -d / 2, 0.42), M["hall_red"])
        [
            b.b2(
                (-w / 2 + 3.4 - 0.2 * i, -d / 2 - 1.6 - 0.3 * (3 - i), -0.3),
                (-w / 2 + 5.2 + 0.2 * i, -d / 2 - 1.6, 0.12 + 0.12 * i),
                M["step_red"],
            )
            for i in range(3)
        ]
        fb(b, F, -w / 2, w / 2, 0, 0.06, 3.0, 3.15, "terracotta")
        FE = side(w, d, "E")
        quad(b, FE, 0.4, 3.2, 0.05, 2.95, "club_yellow", 0.004)
        fb(b, FE, 1.0, 2.6, 0.0, 0.10, 2.5, 2.85, "shutter_maroon")
        [
            fb(b, FE, 1.0, 2.6, 0.01, 0.03 + 0.015 * (i % 2), q, q + 0.075, "shutter_maroon")
            for i, q in enumerate(np.arange(0.35, 2.5, 0.075))
        ]
        fb(b, FE, 0.2, 3.3, -0.02, 0.75, 3.0, 3.12, "plaster_dark")
        quad(b, FE, 0.4, 3.2, 0.05, 0.85, "maroon_base", 0.006)
        fb(b, FE, 0.3, 3.3, 0, 1.0, -0.3, 0.18, "hall_red")

    H(
        c,
        "Mustard house",
        -54.4,
        -9.6,
        9.6,
        6.4,
        -3,
        wall="mustard",
        base=(0.5, "maroon_base"),
        ops=dict(
            E=[
                W_(-1.6, 1.0, 1.1, 1.5, st="bars", fr="wood_brown", bar="wood_brown", sh="flat", shm="plaster_dark"),
                W_(-2.6, 0.4, 3.05, 0.3, st="slats", fr="terracotta", sh="", sill=0),
            ],
            N=[W_(-2.5), W_(2.0)],
            S=[
                W_(-3.4, 1.0),
                D_(-0.9, 1.05, 0.42, 2.0, leaf="green_paint", steps=0, sh=""),
                W_(1.4, 1.0),
                W_(3.6, 1.0),
            ],
        ),
        fh=3.45,
        plinth=0.4,
        pm="maroon_base",
        par=0.55,
        parm="mustard",
        cop="plaster_dark",
        over=0.18,
        extra=must,
    )
    H(
        c,
        "Grey house with garage",
        -65.0,
        -11.2,
        7.0,
        8.6,
        -3,
        st=2,
        wall="plaster_grey",
        ops=dict(
            E=[
                W_(1.8, 1.2, 1.2, 1.3, st="grid"),
                W_(-2, 1.3, 4.4, 1.3, st="grid", fr="blue_win"),
                W_(1.6, 1.1, 4.4, 1.5, st="bars", arch=0.55, sh=""),
            ],
            S=[W_(-1.5, 1.2, 4.4, 1.3, fr="blue_win", st="grid"), D_(-1.6, 2.6, 0.05, 2.4, st="open", sh="", steps=0)],
            N=[W_(0)],
        ),
        par=0.4,
        over=0.25,
        room=(-1.0, 1.0, 3.6, 4.2, 2.8, "plaster_grey"),
        rooms_ops=dict(E=[W_(0, 0.5, 1.3, 0.6, sh="")]),
    )
    H(
        c,
        "Garage",
        -59.6,
        -15.6,
        3.4,
        4.6,
        -3,
        wall="plaster_grey",
        ops=dict(E=[], S=[D_(0, 2.4, 0.05, 2.35, st="open", sh="", steps=0, fr="cement")]),
        fh=2.75,
        plinth=0.05,
        par=0.2,
        over=0.25,
    )

    # pink house with the blue arched door
    def pinktrim(b, w, d, h):
        for k, L in (("N", w), ("W", d), ("S", w)):
            F = side(w, d, k)
            fb(b, F, -L / 2 - 0.22, L / 2 + 0.22, -0.02, 0.24, h - 0.20, h + 0.0, "blue_trim")
            [
                fb(b, F, s - 0.10, s + 0.10, 0.0, 0.22, h - 0.42, h - 0.2, "white_trim")
                for s in np.arange(-L / 2, L / 2 + 0.1, 1.2)
            ]
        F = side(w, d, "W")
        fb(b, F, -1.05, -0.9, 0.0, 0.06, 0.3, h - 0.2, "terracotta")
        FS = side(w, d, "S")
        [fb(b, FS, s - 0.10, s + 0.10, 0.7, 0.9, 0.3, 2.9, "white_trim") for s in (-3.2, -1.6, 0.0, 1.6)]
        fb(b, FS, -w / 2, 2.2, -0.02, 0.95, 2.85, 3.0, "white_trim")
        fb(b, FS, -w / 2, 2.2, 0, 1.0, -0.3, 0.3, "step_red")

    H(
        c,
        "Pink house with blue door",
        -39.2,
        -14.4,
        8.0,
        6.6,
        14,
        wall="pink_house",
        ops=dict(
            W=[D_(2.0, 1.0, 0.35, 2.55, leaf="door_blue", fr="door_blue", arch=0.5, sh="", shz=0.0)],
            N=[W_(-2.4, 0.3, 2.6, 0.4, st="slats", fr="pink_house", sh="", sill=0)],
            S=[
                D_(-2.2, 1.0, 0.35, 2.1, leaf="door_blue", fr="door_blue", sh="", steps=0),
                W_(0.4, 1.0, 1.2, 1.3, fr="blue_trim", sh=""),
                W_(2.6, 1.0, 1.2, 1.3, fr="blue_trim", sh=""),
            ],
        ),
        fh=3.4,
        plinth=0.3,
        pm="pink_deep",
        par=0.12,
        parm="pink_house",
        cop="cement",
        over=0.2,
        extra=pinktrim,
    )
    H(
        c,
        "Yellow two-storey behind",
        -27.2,
        -13.2,
        11,
        8,
        8,
        st=2,
        wall="yellow_house",
        ops=dict(
            W=[W_(-2, 1.1, 1.2), W_(1.6, 1.1, 1.2), W_(-2, 1.1, 4.4), W_(1.6, 1.1, 4.4)],
            N=[W_(-3, 1.1, 1.2), W_(0, 1.1, 1.2), W_(3, 1.1, 1.2), W_(-3, 1.1, 4.4), W_(1, 1.1, 4.4)],
            S=[W_(-3, 1.1, 4.4), W_(1, 1.1, 4.4)],
        ),
        par=0.7,
        over=0.5,
        cop="turq",
        tanks=[(2, 1, "tank_black")],
    )
    b = MB()
    F, L = gate(
        b,
        (-43.4, -18.1),
        (-42.6, -20.0),
        1.45,
        "door_blue",
        "bars",
        bar="door_blue",
        pier="maroon_base",
        pw=0.42,
        ph=1.55,
    )
    b.frame()
    wall_run(b, [(-43.9, -16.9), (-43.5, -17.8)], 1.1, "maroon_base", t=0.2)
    wall_run(b, [(-42.4, -20.5), (-41.7, -22.0)], 1.3, "maroon_base", t=0.2)
    b.obj("Blue gate", c)
    pk = lambda s: W_(
        s, 1.25, 1.05, 1.35, st="shut", leaf="wood_brown", fr="wood_brown", sh="arc", shm="peak_cream", shd=0.55
    )
    H(
        c,
        "Cream house with curved shades",
        -37.6,
        -20.8,
        5.8,
        4.6,
        -24,
        wall="cream_house",
        base=(0.4, "cement"),
        ops=dict(W=[pk(0)], N=[pk(-1.2)], S=[pk(0.6)]),
        fh=3.0,
        par=0.65,
        parm=BO,
        cop=BO,
        over=0.18,
    )

    # turquoise verandah house
    def veranda(b, w, d, h):
        cx = -w / 2 - 1.1  # rounded front room on the lane side
        for k, L in (("W", 2.7), ("N", 2.2), ("S", 2.2)):
            FF = side(2.2, 2.7, k, cx, d / 2 - 1.5)
            facade(
                b,
                FF,
                L,
                2.75,
                [
                    W_(
                        0,
                        1.45 if k == "W" else 1.2,
                        0.95,
                        1.5,
                        st="bars",
                        fr="white_trim",
                        bar="white_trim",
                        arch=0.62,
                        sh="",
                        sill=0,
                    )
                ],
                "turq",
                -0.4,
            )
        b.b2((cx - 1.35, d / 2 - 3.05, 2.75), (-w / 2 + 0.05, d / 2 + 0.05, 2.87), M["terracotta"])
        b.b2((cx - 1.2, d / 2 - 2.95, 2.87), (-w / 2 + 0.05, d / 2, 2.95), M["turq"])
        [
            b.tube([(x, y, 2.95), (x, y, 3.75)], 0.09, M["turq"], 10)
            for x, y in ((cx - 0.95, d / 2 - 2.7), (cx - 0.95, d / 2 - 0.3))
        ]
        b.b2((cx - 1.3, d / 2 - 3.05, 3.75), (-w / 2 + 0.05, d / 2 + 0.1, 3.9), M["terracotta"])
        b.b2((cx - 1.2, d / 2 - 2.95, 3.9), (-w / 2 + 0.05, d / 2, 4.0), M["turq"])
        b.b2((-w / 2 - 2.6, -d / 2 - 0.3, h - 0.55), (w / 2, -d / 2 + 4.8, h + 0.10), M["turq"])
        b.b2((-w / 2 - 2.5, -d / 2 - 0.2, h - 0.60), (w / 2 - 0.2, -d / 2 + 4.7, h - 0.55), M["stripe_yellow"])
        b.b2((-w / 2 - 2.45, -d / 2 - 0.15, -0.3), (-w / 2, -d / 2 + 2.0, h - 0.55), M["turq"])

    H(
        c,
        "Turquoise verandah house",
        -32.6,
        -26.4,
        6.4,
        8.6,
        -40,
        wall="turq",
        ops=dict(W=[D_(-0.4, 1.0, 0.35, 2.05, leaf="door_grey", sh="", steps=0)], N=[W_(0, 1.1)], S=[]),
        fh=3.35,
        par=0.55,
        parm="turq",
        cop="turq",
        over=0.15,
        slab="turq",
        extra=veranda,
    )
    b = MB()
    Pw = [(-41.3, -23.0), (-39.4, -25.9), (-38.3, -27.5)]
    wall_run(b, Pw, 1.35, "turq", cap=None, t=0.2)
    for i in range(3):
        for a, q in zip(Pw[:-1], Pw[1:]):
            a = np.array(a)
            q = np.array(q)
            m = (a + q) / 2
            b.box(
                (*m, zh(*m) + 1.10 + i * 0.13),
                (np.linalg.norm(q - a) + 0.02, 0.28 + 0.05 * (2 - i), 0.07),
                M["turq_light"],
                math.atan2(*(q - a)[::-1]),
            )
    wall_run(b, [(-37.0, -29.3), (-35.6, -31.2)], 1.35, "turq", cap="terracotta", t=0.22)
    wl(b, -37.7, -28.4, 123 - 180)
    [b.box((s, 0, 1.05), (0.3, 0.6, 2.3), M["turq"]) for s in (-0.75, 0.75)]
    cover(b, "tile:tile_new", (-1.15, -0.72, 2.08), (0, 1.44, 0), (1.15, 0, 0.42), 2)
    cover(b, "tile:tile_new", (1.15, 0.72, 2.08), (0, -1.44, 0), (-1.15, 0, 0.42), 2)
    b.b2((-0.9, -0.6, 2.0), (0.9, 0.6, 2.2), M["turq"])
    F = lambda s, o, z: (s, -o, z)
    fb(b, F, -0.58, -0.02, -0.02, 0.02, 0.05, 1.95, "door_grey")
    fb(b, F, 0.05, 0.58, -0.02, 0.02, 0.05, 1.95, "door_grey")
    b.frame()
    b.obj("Turquoise wall and tiled gate", c)

    # yellow house with the patterned tile front and ornate doors
    def tiles_front(b, w, d, h):
        F = side(w, d, "S")
        s0, s1 = -1.9, 2.6
        for i, s in enumerate(np.arange(s0, s1 - 0.01, 0.25)):
            for j, z in enumerate(np.arange(0.45, h - 0.25, 0.25)):
                if any(abs(s + 0.125 - c_) < hw and z < zt for c_, hw, zt in ((0.1, 1.02, 2.7),)):
                    continue
                quad(b, F, s, s + 0.25, z, z + 0.25, "white_house" if (i + j) % 2 else "plaster_grey", 0.012)
                poly(
                    b,
                    F,
                    [(s + 0.125, z + 0.03), (s + 0.22, z + 0.125), (s + 0.125, z + 0.22), (s + 0.03, z + 0.125)],
                    "maroon_base" if (i * 3 + j) % 2 else "tower_grey",
                    0.016,
                )
        fb(b, F, -w / 2 - 0.1, -1.9, 0, 0.22, -0.3, h, "yellow_house")
        fb(b, F, 2.6, w / 2 + 0.1, 0, 0.22, -0.3, h, "yellow_house")
        fb(b, F, -w / 2 - 0.2, w / 2 + 0.2, -0.02, 1.15, h - 0.22, h + 0.12, "yellow_house")
        z = h + 0.12
        for i, s in enumerate(np.linspace(-w / 2, w / 2, 11)):
            b.box(F(s, 1.05, z + 0.4), (0.07, 0.07, 0.8), M["blue_band" if i % 2 else "yellow_house"])
        fb(b, F, -w / 2 - 0.1, w / 2 + 0.1, 1.0, 1.1, z + 0.8, z + 0.88, "yellow_house")
        fb(b, F, -w / 2 - 0.1, w / 2 + 0.1, 1.0, 1.1, z, z + 0.06, "blue_band")
        for i in range(3):
            fb(
                b,
                F,
                -1.0 - 0.2 * i,
                1.2 + 0.2 * i,
                0.2,
                0.45 + 0.32 * (2 - i),
                -0.3,
                0.14 * (i + 1),
                "panel_orange" if i % 2 else "step_brick",
            )
        b.hexa(
            [
                F(-0.45, 0.2, 0.0),
                F(0.65, 0.2, 0.0),
                F(0.65, 1.6, -0.1),
                F(-0.45, 1.6, -0.1),
                F(-0.45, 0.2, 0.46),
                F(0.65, 0.2, 0.46),
                F(0.65, 1.6, 0.02),
                F(-0.45, 1.6, 0.02),
            ],
            "stripe_yellow",
        )
        [
            quad(b, lambda s, o, z_: F(s, 0.35 + z_ * 1.1, 0.44 - 0.40 * z_), -0.45, 0.65, q, q + 0.07, "tower_grey", 0)
            for q in np.arange(0.05, 1.0, 0.16)
        ]

    H(
        c,
        "Yellow house with patterned tiles",
        -28.0,
        -32.6,
        7.0,
        5.0,
        -13,
        wall="yellow_house",
        ops=dict(
            S=[
                D_(
                    0.1,
                    1.9,
                    0.45,
                    2.2,
                    st="ornate",
                    leaf="door_black",
                    fr="blk",
                    orn="gold",
                    orn2="terracotta",
                    sh="",
                    steps=0,
                )
            ],
            W=[W_(0, 1.1, 1.2, 1.3)],
            E=[W_(0, 1.1, 1.2, 1.3)],
        ),
        fh=3.0,
        par=0.0,
        over=0.05,
        extra=tiles_front,
    )
    b = MB()
    wall_run(b, [(-34.6, -32.4), (-31.4, -35.0)], 1.0, "yellow_house", cap="blue_band", t=0.18)
    b.obj("Yellow wall", c)
    b = MB()
    bricks_pile(b, -47.2, -26.4, 2.4, 1.0, 1.1, 40, 31, mess=0.3)
    cone_stack(b, -43.6, -31.6, 1.7, 1.5, 0.45, "jute", "hay", 9)
    wl(b, -39.0, -33.6, -50)
    b.b2((-1.1, -1.1, -0.1), (1.1, 1.1, 0.14), M["cement"])
    b.b2((-1.1, -1.1, 0.14), (1.1, -0.98, 0.24), M["cement"])
    b.b2((-1.1, 0.98, 0.14), (1.1, 1.1, 0.24), M["cement"])
    b.tube([(0, 0, 0.1), (0, 0, 0.95)], 0.055, M["iron"], 8)
    b.tube([(0, 0, 0.85), (0.32, 0, 0.72)], 0.03, M["iron"], 6)
    b.tube([(-0.05, 0, 0.95), (-0.5, 0, 1.15), (-0.62, 0, 0.7)], 0.018, M["iron"], 6)
    b.frame()
    straw_wall(b, [(-42.6, -35.0), (-39.6, -37.8)], 1.45, 1.2, "jute", 11, "jute")
    b.obj("Tube well and stacks", c)


def south(c):
    """G: south lane"""
    H(
        c,
        "Brick gable house",
        -18.8,
        -28.4,
        5.6,
        12.2,
        2,
        wall=[(1.75, "brick_white"), (1e9, "brick_wall")],
        ops=dict(E=[D_(-3, 0.95, 0.2, 1.85, sh=""), W_(1, 0.8, 1.0, 0.9, sh="")], W=[W_(2.0, 0.8, 1.1, 0.9, sh="")]),
        fh=2.35,
        plinth=0.12,
        roof="gable",
        axis="y",
        pitch=1.7,
    )
    b = MB()
    wall_run(
        b,
        [(-14.4, -34.9), (-6, -34.6), (1.9, -33.9), (2.7, -32.6), (2.9, -28.0)],
        1.35,
        "brick_white",
        cap="brick_old",
        t=0.22,
        capw=0.04,
    )
    cone_stack(b, -10.4, -30.6, 2.0, 1.35, 1.15, "jute", "tin_rust", 12)
    wl(b, -2.4, -31.2, 5)
    g = np.random.default_rng(5)
    for i in range(90):
        b.q = g.random()
        y = g.uniform(-1, 1)
        b.tube(
            [
                (-2.4, y, 0.1 + 0.8 * (1 - abs(y)) * g.random()),
                (2.3 + 0.4 * g.random(), y * 0.8, 0.2 + 1.0 * (1 - abs(y)) * g.random()),
            ],
            0.018,
            M["jute" if i % 3 else "bamboo"],
            4,
        )
    b.q = 0.5
    b.frame()
    bamboo_heap(b, -8.5, -35.2 - 0.2, 8, 3, 16, 0.18, 3)
    bamboo_heap(b, -4, -39.6, 6, 2, 9, 0.15, 6)
    b.obj("Compound wall and granary", c)
    FOOT.extend([(-10.4, -30.6, 5, 5, 0), (-2.4, -31.2, 5, 2.4, 5)])
    H(
        c,
        "Tin cowshed",
        -7.8,
        -22.6,
        6.2,
        4.4,
        4,
        wall=[(1.0, BO), (1e9, "tin_grey")],
        ops=dict(S=[D_(0, 1.4, 0.1, 1.9, st="open", sh="", steps=0)]),
        fh=2.2,
        plinth=0.1,
        roof="gable",
        pitch=1.1,
        rm="tin:tin_grey",
    )
    H(
        c,
        "Tile hut",
        -1.2,
        -24.2,
        3.4,
        3.0,
        2,
        wall="tin_grey",
        ops=dict(S=[D_(0, 1.0, 0.1, 1.8, st="open", sh="", steps=0)]),
        fh=1.9,
        plinth=0.1,
        roof="gable",
        pitch=0.9,
    )
    H(
        c,
        "Cream inner house with verandah",
        -1.0,
        -14.6,
        9.0,
        6.0,
        3,
        wall="cream_house",
        ops=dict(S=[W_(-3, 1.1), D_(0, 1.1), W_(3, 1.1)], W=[W_(0)]),
        fh=3.3,
        par=0.7,
        over=0.7,
        parm="cream_house",
        extra=lambda b, w, d, h: [
            b.box((s, -d / 2 - 0.6, h / 2), (0.28, 0.28, h), M["cream_house"]) for s in (-4, -1.6, 1.6, 4)
        ],
    )
    H(
        c,
        "Yellow painted house",
        -14.8,
        -14.4,
        8.0,
        7.0,
        3,
        st=2,
        wall="mustard",
        ops=dict(
            S=[
                W_(-2, 1.2, 1.2, 1.3, fr="blue_win"),
                W_(1.6, 1.2, 1.2, 1.3, fr="blue_win"),
                W_(-2, 1.2, 4.3, 1.3, fr="blue_win"),
                W_(1.6, 1.2, 4.3, 1.3, fr="blue_win"),
            ],
            E=[W_(0, 1.2, 4.3, 1.3, fr="blue_win")],
        ),
        par=0.7,
        cop="turq",
        parm="mustard",
    )
    H(
        c,
        "Tile house by the court",
        10.0,
        -20.4,
        6.8,
        10.6,
        3,
        wall=[(1.1, BO), (1e9, "mud_wall")],
        ops=dict(
            W=[
                D_(2.4, 1.0, 0.25, 1.85, sh="", leaf="tin_grey", st="tin"),
                W_(-0.8, 0.9, 1.0, 0.9, sh=""),
                W_(-3.4, 0.9, 1.0, 0.9, sh=""),
            ],
            S=[W_(0, 0.9, 1.0, 0.9, sh="")],
        ),
        fh=2.25,
        plinth=0.2,
        roof="gable",
        axis="y",
        pitch=1.7,
        extra=lambda b, w, d, h: cover(
            b, "tile:tile_red", (-w / 2 - 1.5, d / 2 + 0.2, 1.75), (0, -d - 0.4, 0), (1.55, 0, 0.75), 8
        ),
    )
    H(
        c,
        "Tile cook house",
        9.6,
        -29.6,
        5.4,
        3.4,
        2,
        wall=[(0.8, BO), (1e9, "mud_wall")],
        ops=dict(W=[D_(0, 0.9, 0.1, 1.7, st="open", sh="", steps=0)], S=[W_(-1, 0.8, 0.95, 0.7, sh="")]),
        fh=1.95,
        plinth=0.1,
        roof="gable",
        pitch=0.95,
    )
    b = MB()
    for x0, y0, x1, y1 in (
        (6.8, -34.0, 6.6, -31.6),
        (6.6, -31.6, 12.2, -31.8),
        (12.2, -31.8, 12.4, -33.9),
        (12.4, -33.9, 6.8, -34.0),
    ):
        wall_run(b, [(x0, y0), (x1, y1)], 0.30, BO, cap=None, t=0.24)
    wall_run(b, [(12.6, -33.6), (18.4, -33.4)], 1.15, BO, cap=None, t=0.24)
    wl(b, 20.8, -31.6, 12)
    cover(b, "thatch:thatch", (-1.9, -1.2, 1.0), (3.8, 0, 0), (0, 1.7, 0.75))
    [
        b.tube([(x, y, -0.1), (x, y, 1.0 + 0.5 * (y > 0))], 0.045, M["bamboo"], 6)
        for x in (-1.6, 1.6)
        for y in (-1.0, 0.4)
    ]
    b.frame()
    b.obj("Vegetable bed and shed", c)
    ow = lambda s, **k: W_(
        s,
        0.95,
        1.25,
        1.05,
        st="louver",
        fr="blue_win",
        leaf="blue_win",
        sh="arc",
        shm="orange_house",
        shd=0.5,
        sill=1,
        sillm="orange_house",
    )
    H(
        c,
        "Orange house with blue windows",
        -15.6,
        -43.2,
        10.6,
        6.6,
        2,
        wall="orange_house",
        base=(0.12, "cement"),
        ops=dict(
            N=[
                ow(-4.0),
                ow(-1.4),
                W_(
                    1.3,
                    1.0,
                    1.25,
                    1.05,
                    st="slats",
                    fr="blue_win",
                    bar="blue_win",
                    sh="arc",
                    shm="orange_house",
                    shd=0.5,
                ),
                ow(4.0),
            ],
            W=[W_(0, 1.0)],
        ),
        fh=3.0,
        par=0.35,
        parm="orange_house",
        cop="plaster_dark",
        over=0.06,
    )
    H(
        c,
        "Grey upper floor behind",
        -13.2,
        -47.6,
        6.0,
        3.2,
        2,
        st=2,
        wall="plaster_grey",
        ops=dict(
            N=[W_(-1.6, 1.1, 4.4, 1.3, st="grid", fr="wood_brown"), W_(1.4, 1.1, 4.4, 1.3, st="grid", fr="wood_brown")]
        ),
        par=0.5,
    )
    b = MB()
    wl(b, -24.0, -42.2, 0)
    for i in range(3):
        tin(b, (-2.6 + 0 * i, 2.2 - 0.02 * i, 0.05 + 0.85 * i), (5.4, 0, 0), (0, -0.02, 0.95), "tin_rust", seed=i)
        tin(b, (2.8, 2.2, 0.05 + 0.85 * i), (0, -4.4, 0), (-0.02, 0, 0.95), "tin_rust", seed=i + 5)
    tin(b, (-2.9, 2.6, 2.55), (6.0, 0, 0), (0, -5.0, 0.5), "tin_rust", seed=9)
    b.frame()
    wl(b, -29.6, -43.0, 20)
    cover(b, "thatch:jute", (-1.9, 1.5, 0.9), (3.8, 0, 0), (0, -2.6, 1.1))
    [b.tube([(x, y, -0.1), (x, y, 1.1)], 0.05, M["bamboo"], 6) for x in (-1.7, 1.7) for y in (1.3, -1.0)]
    b.frame()
    b.obj("Tin shed under the mango", c)
    FOOT.append((-24, -42.4, 6, 5, 0))
    H(
        c,
        "Small tile hut south",
        -31.8,
        -41.4,
        3.6,
        3.2,
        -20,
        wall="plaster_grey",
        ops=dict(N=[D_(0, 1.0, 0.2, 1.8, st="open", sh="")]),
        fh=2.1,
        plinth=0.15,
        roof="shed",
        axis="S",
        pitch=0.7,
        rm="tile:tile_red",
    )
    dw = lambda s, st="bars", **k: W_(
        s,
        1.0,
        1.15,
        1.15,
        st=st,
        fr="wood_brown",
        bar="win_white" if st == "bars" else "wood_brown",
        shm="white_trim",
        shd=0.5,
        sillm="white_trim",
        **k,
    )
    H(
        c,
        "Deep turquoise house",
        -4.6,
        -43.4,
        11.0,
        6.4,
        2,
        wall="turq_deep",
        base=(0.18, "cement"),
        ops=dict(N=[dw(-4.2), dw(-1.6, "slats"), dw(1.0, "slats"), dw(3.8, "grid")], E=[W_(1.0, 1.0, 1.2, 1.2)]),
        fh=3.4,
        par=0.35,
        parm="turq_deep",
        cop="cement",
        over=0.05,
        extra=lambda b, w, d, h: [
            b.tube([side(w, d, "N")(s, -0.05, h - 0.1), side(w, d, "N")(s, 0.4, h - 0.16)], 0.05, M["pvc"], 7)
            for s in (-3, 0, 3)
        ]
        + [
            b.b2((w / 2, -d / 2, 2.9), (w / 2 + 2.2, d / 2 - 0.6, 3.05), M["turq_deep"]),
            b.b2((w / 2, d / 2 - 2.4, 2.0), (w / 2 + 1.5, d / 2 - 0.7, 2.06), M["blue_trim"]),
        ],
    )
    b = MB()
    g = np.random.default_rng(3)
    for x0, y0, n in ((13.0, -39.6, 3), (2.2, -40.6, 1)):
        for k in range(3):
            for i in range(5 if n == 3 else 2):
                for j in range(n):
                    b.q = g.random()
                    b.ell(
                        (
                            x0 + i * 0.95 - 1.8 + 0.2 * k + g.normal() * 0.06,
                            y0 - j * 0.62 + g.normal() * 0.05,
                            zh(x0, y0) + 0.22 + k * 0.34,
                        ),
                        (0.50, 0.30, 0.21),
                        M["sack_red"],
                        12,
                        7,
                        p=0.75,
                    )
    b.q = 0.5
    b.obj("Red onion sacks", c)
    FOOT.append((13, -40.2, 6, 2.6, 0))
    gw = lambda s: W_(s, 1.05, 1.2, 1.1, st="slats", fr="wood_brown", bar="door_yellow", shm="plaster_dark", shd=0.45)
    H(
        c,
        "Long grey plaster house",
        21.8,
        -41.0,
        14.4,
        6.8,
        -2,
        wall="lilac",
        base=(0.3, "cement"),
        ops=dict(N=[gw(-5.6), gw(-2.4), gw(1.0), gw(4.6)], W=[gw(-1.6), gw(1.6)], E=[gw(0)]),
        fh=3.0,
        par=0.18,
        parm="plaster_dark",
        cop="plaster_dark",
        over=0.10,
        pipes=[("N", 2.8), ("E", 2.2)],
    )


def east(c):
    """H: shops, turquoise houses, stacks and the yellow corner house"""
    b = MB()
    wl(b, 26.6, -22.4, 0)  # tin roofed shop: open to the lane
    b.b2((-2.2, -1.7, -0.3), (2.6, 1.7, 0.30), M["cement"])
    b.b2((-2.2, -1.7, 0.3), (-2.06, 1.7, 2.5), M["brick_wall"])
    b.b2((-2.2, -1.7, 0.3), (2.0, -1.56, 2.5), M["brick_wall"])
    b.b2((1.4, -1.75, 0.3), (2.1, -1.5, 2.4), M["brick_white"])
    cover(b, "tin:tin_grey", (2.9, -1.9, 2.42), (0, 3.8, 0), (-5.3, 0, 0.45), 4)
    [b.box((2.2, y, 1.4), (0.16, 0.16, 2.3), M["plaster_grey"]) for y in (-1.6, 1.5)]
    g = np.random.default_rng(12)
    cs = ["sack_red", "sign_yellow", "door_blue", "green_light", "cloth_white", "panel_orange", "pink_deep", "turq"]
    for sh in (0.62, 1.02, 1.42, 1.82):
        b.b2((-2.0, -1.5, sh), (-1.6, 1.5, sh + 0.03), M["wood_brown"])
        [
            b.b2((-1.95, y, sh + 0.03), (-1.7, y + 0.15, sh + 0.03 + g.uniform(0.12, 0.3)), M[cs[int(g.integers(8))]])
            for y in np.arange(-1.45, 1.4, 0.17)
        ]
    for y in np.arange(-1.3, 1.35, 0.16):
        b.tube([(1.9, y, 2.36), (1.9, y, 2.2)], 0.004, M["blk"], 3)
        [
            b.b2(
                (1.86, y - 0.05, 2.2 - 0.17 * (k + 1)),
                (1.90, y + 0.05, 2.2 - 0.17 * k - 0.02),
                M[cs[int(g.integers(8))]],
            )
            for k in range(int(g.integers(1, 5)))
        ]
    b.b2((0.2, -0.9, 0.3), (0.8, 1.1, 1.05), M["wood_brown"])
    [
        b.b2((0.25, y, 1.05), (0.7, y + 0.22, 1.05 + g.uniform(0.1, 0.3)), M[cs[int(g.integers(8))]])
        for y in np.arange(-0.85, 1.0, 0.27)
    ]
    b.frame()
    wl(b, 26.6, -18.7, 0)
    b.b2((-2.2, -1.75, -0.3), (2.7, 1.75, 0.35), M["cement"])
    [b.b2((-2.2, y0, 0.35), (2.4, y0 + 0.2, 3.1), M["plaster_grey"]) for y0 in (-1.75, 1.55)]
    b.b2((-2.2, -1.75, 0.35), (-2.0, 1.75, 3.1), M["turq_light"])
    b.b2((-2.5, -2.0, 3.1), (2.9, 2.0, 3.3), M["plaster_dark"])
    b.b2((2.55, -2.0, 2.8), (2.75, 2.0, 3.65), M["plaster_grey"])
    b.b2((-1.9, -1.45, 0.35), (2.0, -1.0, 0.36), M["cement"])
    b.b2((-0.6, 1.05, 0.35), (2.1, 1.5, 0.80), M["cement"])
    quad(b, (lambda s, o, z: (s, 1.54 - o, z)), -2.0, 2.4, 0.36, 1.5, "cement", 0.0)
    quad(b, (lambda s, o, z: (s, 1.545 - o, z)), -2.0, 2.4, 1.5, 3.1, "turq_light", 0.002)
    for sh in (0.75, 1.15, 1.55, 1.95):
        b.b2((-1.98, -1.5, sh), (-1.6, 1.5, sh + 0.03), M["wood_brown"])
        [
            b.b2((-1.95, y, sh + 0.03), (-1.7, y + 0.15, sh + 0.03 + g.uniform(0.12, 0.3)), M[cs[int(g.integers(8))]])
            for y in np.arange(-1.45, 1.4, 0.17)
        ]
    b.b2((-0.6, -1.1, 0.35), (-0.1, 0.9, 1.15), M["door_blue"])
    [
        b.b2((-0.55, y, 1.15), (-0.2, y + 0.2, 1.15 + g.uniform(0.1, 0.35)), M[cs[int(g.integers(8))]])
        for y in np.arange(-1.05, 0.8, 0.24)
    ]
    b.frame()
    bricks_pile(b, 27.1, -26.0, 1.0, 2.6, 1.9, 2, 15, mess=0.02)
    wall_run(b, [(27.0, -28.2), (20.4, -28.0)], 1.7, "brick_wall", cap=None, t=0.25)
    b.obj("Village shops", c)
    FOOT.extend([(26.6, -20.6, 6, 8, 0), (27.4, -26, 2, 4, 0)])
    H(
        c,
        "Whitewashed tile house",
        26.0,
        -11.8,
        8.0,
        7.6,
        -12,
        wall="plaster_grey",
        ops=dict(E=[W_(-1.6, 0.9, 1.1, 1.0, sh="", st="shut"), D_(1.4, 0.95, 0.35, 1.9, leaf="door_grey", sh="")]),
        fh=2.5,
        plinth=0.3,
        roof="gable",
        axis="y",
        pitch=1.6,
        rm="tile:tile_new",
        extra=lambda b, w, d, h: quad(b, side(w, d, "E"), -3.7, -0.2, 0.4, 1.6, "white_wash", 0.006),
    )
    mb = "maroon_base"

    def orange_line(b, w, d, h):
        for sg in (-1, 1):
            b.hexa(
                [
                    (-w / 2 - 0.12, sg * (d / 2 + 0.3), h - 0.10),
                    (w / 2 + 0.12, sg * (d / 2 + 0.3), h - 0.10),
                    (w / 2 + 0.12, sg * (d / 2 + 0.3), h + 0.06),
                    (-w / 2 - 0.12, sg * (d / 2 + 0.3), h + 0.06),
                    (-w / 2 - 0.12, 0, h + 1.15),
                    (w / 2 + 0.12, 0, h + 1.15),
                    (w / 2 + 0.12, 0, h + 1.31),
                    (-w / 2 - 0.12, 0, h + 1.31),
                ],
                "turq",
            )

    H(
        c,
        "Turquoise gable house",
        29.4,
        -7.8,
        4.4,
        3.6,
        -22,
        wall="turq",
        base=(0.3, mb),
        ops=dict(
            E=[
                D_(
                    -0.3,
                    1.15,
                    0.12,
                    2.1,
                    leaf="door_purple",
                    fr="door_purple",
                    st="plain",
                    shm="terracotta",
                    shd=0.4,
                    steps=0,
                )
            ]
        ),
        fh=2.55,
        plinth=0.2,
        pm=mb,
        roof="gable",
        axis="x",
        pitch=1.1,
        rm="tile:tile_new",
        extra=orange_line,
    )
    H(
        c,
        "Turquoise link room",
        30.6,
        -4.3,
        3.2,
        3.6,
        -24,
        wall="turq",
        base=(0.3, mb),
        ops=dict(E=[W_(0, 0.75, 1.05, 0.95, st="grid", fr=mb, bar="iron", sh="", sillm=mb)]),
        fh=2.3,
        plinth=0.2,
        pm=mb,
        roof="shed",
        axis="S",
        pitch=0.7,
        rm="tin:tin_rust",
    )
    tq = lambda s, w, z, sh="peak": W_(
        s, w, z, 1.35, st="grid", fr=mb, bar="iron", sh=sh, shm="terracotta", shd=0.55, sillm=mb
    )

    def tqx(b, w, d, h):
        for k, L in (("E", d), ("S", w), ("N", w)):
            F = side(w, d, k)
            fb(b, F, -L / 2 - 0.16, L / 2 + 0.16, -0.02, 0.17, h - 0.05, h + 0.06, "terracotta")
            fb(b, F, -L / 2 - 0.5, L / 2 + 0.5, -0.02, 0.62 if k == "E" else 0.3, 3.25, 3.42, "turq")
            fb(
                b,
                F,
                -L / 2 - 0.52,
                L / 2 + 0.52,
                0.56 if k == "E" else 0.26,
                0.66 if k == "E" else 0.32,
                3.24,
                3.34,
                "terracotta",
            )
        F = side(w, d, "E")
        [
            fb(b, F, s0, s1, 0, 0.10 + 0.09 * (2 - i), -0.3, 0.12 + 0.12 * i, mb)
            for s0, s1 in ((-0.4, d / 2),)
            for i in range(3)
        ]
        b.b2((w / 2, 0.8, 0.38), (w / 2 + 0.55, 2.6, 0.46), M[mb])

    H(
        c,
        "Turquoise two-storey house",
        34.0,
        4.8,
        6.4,
        7.4,
        -28,
        st=2,
        fh=3.05,
        wall="turq",
        base=(0.42, mb),
        ops=dict(
            E=[tq(-1.9, 1.1, 1.1), tq(1.3, 1.7, 1.1), tq(-1.4, 1.0, 4.3), tq(1.6, 1.2, 4.3, "flat")],
            N=[tq(0, 1.6, 1.1), tq(0, 1.2, 4.3)],
            S=[tq(0.6, 1.2, 4.3)],
        ),
        plinth=0.42,
        pm=mb,
        par=0.5,
        parm="turq",
        cop="terracotta",
        over=0.12,
        slab="turq",
        extra=tqx,
        tanks=[(-1.6, 1.6, "tank_blue")],
    )
    b = MB()
    p, q = np.array((32.7, -1.6)), np.array((33.6, 0.5))
    F, L = gate(b, p, q, 2.05, "door_black", "solid", bar="gold", pier="turq", pw=0.5, ph=2.35)
    for sg in (-1, 1):
        cx = sg * L / 4
        [b.torus(F(cx, 0.03, z), r_, 0.018, M["gold"], 18, 4) for z, r_ in ((0.75, 0.18), (1.35, 0.22))]
        [
            b.ell(F(cx + dx, 0.03, z), (0.05, 0.02, 0.05), M[m], 8, 5)
            for dx, z, m in (
                (-0.25, 1.75, "panel_orange"),
                (0.25, 1.75, "gold"),
                (-0.25, 0.4, "gold"),
                (0.25, 0.4, "panel_orange"),
                (0, 1.35, "panel_orange"),
                (-0.3, 1.1, "green_light"),
                (0.3, 1.1, "green_light"),
            )
        ]
    [
        b.lathe([(0.015, 2.05), (0.04, 2.12), (0.005, 2.32)], M["gold"], 6, (s, 0, 0))
        for s in np.linspace(-L / 2 + 0.15, L / 2 - 0.15, 9)
    ]
    t = np.linspace(0, math.pi, 13)
    W2 = L / 2 + 0.75
    V = np.array(
        [
            (W2 * math.cos(a) * (1.0 if 0 < i < 12 else 1.35), o, 2.42 + 0.62 * math.sin(a) + e)
            for i, a in enumerate(t)
            for o, e in ((-0.75, 0), (0.75, 0), (0.75, 0.12), (-0.75, 0.12))
        ]
    )
    b.add(
        V,
        [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(12) for k in range(4)],
        "turq",
    )
    [
        b.tube(
            [(W2 * math.cos(a) * (1.0 if 0 < i < 12 else 1.4), o, 2.48 + 0.62 * math.sin(a)) for i, a in enumerate(t)],
            0.085,
            M["terracotta"],
            5,
            smooth=False,
        )
        for o in (-0.76, 0.76)
    ]
    b.frame()
    wall_run(b, [(31.9, -3.0), (32.5, -2.0)], 1.75, "turq", t=0.2, cap="terracotta")
    b.obj("Ornate gate with arched canopy", c)
    b = MB()
    straw_wall(b, [(35.6, 8.8), (37.5, 11.8)], 2.2, 1.3, "jute", 21, "jute")
    straw_wall(b, [(38.1, 12.3), (39.8, 14.8)], 2.45, 1.4, "jute", 22, "jute")
    [
        b.tube(
            [(36.6 + 0.25 * i, 8.0 + 0.2 * i, zh(36, 8)), (35.9 + 0.25 * i, 9.0 + 0.2 * i, 2.5)], 0.05, M["wood_old"], 6
        )
        for i in range(4)
    ]
    b.obj("Dung-cake stacks", c)
    FOOT.append((37.8, 11.8, 3, 8, -32))
    H(
        c,
        "Tile hut with cloth sides",
        40.2,
        15.9,
        4.6,
        4.0,
        -33,
        wall=[(0.6, "mud_wall"), (1e9, "cloth_white")],
        ops=dict(E=[D_(0.6, 1.2, 0.12, 1.7, st="open", sh="", steps=0)], S=[]),
        fh=1.95,
        plinth=0.1,
        roof="gable",
        axis="x",
        pitch=0.9,
        rm="tile:tile_new",
    )

    def shutters(b, w, d, h):
        for k, L in (("N", w), ("E", d)):
            F = side(w, d, k)
            b.q = 0.5
            for i in range(3):
                tin(
                    b,
                    F(-L / 2 + 0.05, 0.05, 0.12 + 0.72 * i),
                    np.array(F(L / 2 - 0.05, 0.05, 0)) - np.array(F(-L / 2 + 0.05, 0.05, 0)),
                    (0, 0, 0.74),
                    "tin_rust",
                    seed=i + int(L * 7),
                )
            quad(b, F, -1.2, -0.7, 1.0, 1.4, "sign_white", 0.09)
            quad(b, F, -0.5, -0.05, 1.0, 1.4, "cloth_white", 0.09)
            quad(b, F, 0.7, 0.95, 0.7, 1.4, "sign_yellow", 0.09)

    H(
        c,
        "Corner shop with tin shutters",
        44.8,
        18.9,
        5.2,
        4.6,
        -42,
        wall=BO,
        ops={},
        fh=2.35,
        plinth=0.15,
        roof="gable",
        axis="x",
        pitch=1.05,
        extra=shutters,
    )
    # yellow house along the paver road
    yw = lambda s, w=1.0, sh="flat": W_(
        s, w, 1.2, 1.1, st="grid", fr="wood_brown", bar="iron", sh=sh, shm="par_grey", shd=0.6
    )
    H(
        c,
        "Yellow corner house",
        37.6,
        25.1,
        11.0,
        5.4,
        -49,
        wall="yellow_house",
        base=(0.62, "plaster_dark"),
        ops=dict(
            N=[
                yw(4.0),
                yw(1.9),
                W_(-0.1, 0.9, 2.55, 1.35, st="shut", leaf="win_grey", fr="wood_old", arch=0.42, sh=""),
                yw(-1.7, 1.05, "peak"),
                yw(-3.9, 1.0, "peak"),
            ],
            W=[yw(0)],
            E=[yw(0)],
            S=[yw(-3), D_(0, 1.0), yw(3)],
        ),
        fh=3.3,
        plinth=0.5,
        pm="plaster_dark",
        par=0.75,
        parm="par_grey",
        cop="par_grey",
        over=0.06,
        slab="par_grey",
        pipes=[("N", 2.95), ("N", -2.7)],
        extra=lambda b, w, d, h: [
            quad(b, side(w, d, "N"), s0, s1, z0, z1, "plaster_grey", 0.005)
            for s0, s1, z0, z1 in ((0.9, 5.2, 2.55, 2.95), (-0.8, 0.55, 3.0, 3.75))
        ],
    )
    b = MB()
    straw_wall(b, [(30.2, 38.6), (28.2, 43.4)], 2.1, 1.5, "hay", 31, "hay")
    [
        b.tube([(x, y, zh(x, y) - 0.1), (x + 0.05, y, 2.5)], 0.045, M["bamboo"], 6)
        for x, y in ((31.3, 38.6), (29.5, 43.6), (29.2, 38.0))
    ]
    fence(b, [(29.0, 44.4), (28.4, 48.6), (28.2, 52.6)], 1.0, step=0.45, rails=2, seed=7)
    b.obj("Hay stack by the road", c)
    FOOT.append((29.2, 41, 2.4, 6, -22))


def field(c):
    """I: open field with sand, the unfinished house, and the houses along the north-east road"""
    b = MB()
    heap(b, 46.6, 36.4, 2.7, 2.0, 0.75, "sand_heap", 1, 0.05)
    heap(b, 51.6, 31.6, 2.4, 1.8, 0.70, "sand_heap", 2, 0.05)
    heap(b, 46.4, 43.8, 1.7, 1.4, 0.45, "sand_heap", 7, 0.05)
    heap(b, 41.4, 51.8, 3.4, 2.3, 1.35, "gravel", 3, 0.09)
    for i in range(5):
        a = np.array((36.6, 44.8)) + [0.25 * i, 0.38 * i]
        b.q = 0.5
        m = a + [3.8, 2.4]
        wl(b, *m, 33)
        b.box((0, 0, 0.42 if i < 3 else 0.12), (9.0, 0.22, 0.2), M["pole_conc"], taper=0.95)
        b.frame()
    [b.box((x, y, 0.15), (0.5, 0.4, 0.4), M["pole_conc"], 0.6) for x, y in ((38.2, 46.4), (43.4, 49.6))]
    b.b2((55.5, 43.2, -0.1), (56.1, 43.8, 0.35), M["cement"])
    for x, y in ((53.4, 38.6), (49.4, 40.6)):
        wl(b, x, y, 30)
        [b.tube([(s, -0.4, 0.05), (s, 0.4, 0.35)], 0.03, M["iron"], 5) for s in np.arange(-0.7, 0.8, 0.2)]
        b.tube([(-0.8, 0, 0.3), (0.8, 0, 0.3)], 0.05, M["iron"], 6)
        b.tube([(0, 0, 0.3), (1.6, 0.1, 0.4)], 0.04, M["iron"], 6)
        b.frame()
    b.obj("Sand, gravel and concrete poles", c)
    b = MB()
    wall_run(b, [(57.4, 46.0), (56.6, 38), (55.2, 26.6)], 1.35, "par_grey", cap="par_grey", t=0.15, pier=4.0)

    def wavy(a, q):
        a = np.array(a)
        q = np.array(q)
        L = np.linalg.norm(q - a)
        n = max(1, round(L / 3.4))
        for i in range(n):
            p0 = a + (q - a) * i / n
            p1 = a + (q - a) * (i + 1) / n
            l = L / n
            m = (p0 + p1) / 2
            wl(b, *m, math.degrees(math.atan2(*(p1 - p0)[::-1])))
            s = np.linspace(-l / 2 + 0.18, l / 2 - 0.18, 13)
            top = 1.05 + 0.32 * np.cos(s / (l / 2) * math.pi * 0.5) ** 2
            P = [(s[0], -0.3)] + [(x, z) for x, z in zip(s, top)] + [(s[-1], -0.3)]
            k = len(P)
            V = np.array([(x, o, z) for o in (-0.07, 0.07) for x, z in P])
            b.add(
                V,
                [tuple(range(k))[::-1], tuple(range(k, 2 * k))]
                + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)],
                "par_grey",
            )
            b.tube([(x, 0, z + 0.03) for x, z in zip(s, top)], 0.09, M["par_grey"], 5, smooth=False)
            [b.b2((x - 0.07, -0.085, 0.40), (x + 0.07, 0.085, 0.78), M["void"]) for x in (-0.3, 0, 0.3)]
            [b.b2((x - 0.10, -0.09, 0.36), (x + 0.10, -0.07, 0.40), M["par_grey"]) for x in (-0.3, 0, 0.3)]
            b.box((-l / 2, 0, 0.65), (0.36, 0.36, 1.75), M["par_grey"])
            b.box((-l / 2, 0, 1.55), (0.48, 0.48, 0.09), M["par_grey"])
            b.frame()
        wl(b, *q, 0)
        b.box((0, 0, 0.65), (0.36, 0.36, 1.75), M["par_grey"])
        b.box((0, 0, 1.55), (0.48, 0.48, 0.09), M["par_grey"])
        b.frame()

    wavy((55.2, 24.4), (62.6, 20.6))
    wavy((62.6, 20.6), (76, 18.4))
    wavy((79, 18.2), (92, 18.2))
    x, y = 59.9, 21.9
    wl(b, x, y, -27)
    [
        b.add(
            np.array([(s, -0.13, 1.42), (s + 0.55, -0.13, 1.40), (s + 0.55, -0.16, 0.72), (s, -0.15, 0.80)]),
            [(0, 1, 2, 3), (3, 2, 1, 0)],
            m,
        )
        for s, m in ((-0.8, "cloth_blue"), (-0.25, "cloth_blue"), (0.3, "cloth_blue"))
    ]
    b.frame()
    b.obj("Boundary wall with waves", c)

    # unfinished grey house with arches
    def unfinished(b, w, d, h):
        G = "par_grey"
        for lv in (0, 1):
            z0 = 0.5 + lv * 3.3
            for x in (-w / 2 - 0.2, -w / 2 + 2.6, -w / 2 + 5.4):
                b.box((x, -d / 2 - 2.6, z0 + 1.35), (0.34, 0.34, 2.9), M[G])
                b.box((x, -d / 2 - 2.6, z0 + 2.45), (0.5, 0.5, 0.2), M[G])
            for x0, x1 in ((-w / 2 - 0.2, -w / 2 + 2.6), (-w / 2 + 2.6, -w / 2 + 5.4)):
                m = (x0 + x1) / 2
                r_ = (x1 - x0) / 2 - 0.17
                t = np.linspace(0, math.pi, 13)
                V = np.array(
                    [
                        (m + r_ * math.cos(a), yy, zz)
                        for yy in (-d / 2 - 2.72, -d / 2 - 2.48)
                        for a in t
                        for zz in (z0 + 2.0 + 0.62 * math.sin(a), z0 + 2.85)
                    ]
                )
                n = 26
                F = (
                    [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(12)]
                    + [(n + i * 2 + 1, n + i * 2 + 3, n + i * 2 + 2, n + i * 2) for i in range(12)]
                    + [(i * 2 + 2, i * 2, n + i * 2, n + i * 2 + 2) for i in range(12)]
                )
                b.add(V, F, G)
            b.b2((-w / 2 - 0.7, -d / 2 - 3.1, z0 + 2.8), (-w / 2 + 6.0, -d / 2, z0 + 3.0), M[G])
            b.b2((-w / 2 - 0.5, -d / 2 - 2.9, z0 - 0.5 if lv == 0 else z0 - 0.3), (-w / 2 + 5.8, -d / 2, z0), M[G])
        [
            b.tube([(x, -d / 2 - 2.7, 4.75), (x, -d / 2 - 2.7, 4.0)], 0.02, M["iron"], 4)
            for x in np.arange(-w / 2, -w / 2 + 5.4, 0.25)
        ]
        b.tube([(-w / 2, -d / 2 - 2.7, 4.75), (-w / 2 + 5.4, -d / 2 - 2.7, 4.75)], 0.03, M["iron"], 5)
        for i in range(4):
            b.b2(
                (-w / 2 - 0.5 - 0.3 * i, -d / 2 - 2.9 - 0.35 * i, -0.4),
                (-w / 2 + 5.8 + 0.3 * i, -d / 2 - 2.5 - 0.35 * i + 0.0, 0.38 - 0.12 * i),
                M[G],
            )

    e_ = dict(st="bars", fr="par_grey", bar="iron", sh="flat", shm="par_grey")
    H(
        c,
        "Unfinished house with arches",
        76.5,
        39.0,
        11.5,
        12.5,
        -6,
        st=2,
        fh=3.35,
        wall="par_grey",
        ops=dict(
            S=[
                D_(-3.4, 1.2, 0.5, 2.1, st="open", sh="", steps=0),
                W_(3.4, 1.6, 1.4, 1.5, **e_),
                D_(-3.4, 1.2, 3.95, 2.1, st="open", sh="", steps=0),
                W_(3.4, 1.6, 4.7, 1.5, **e_),
            ],
            W=[
                W_(-3.5, 1.3, 1.4, 1.4, **e_),
                W_(0, 1.3, 1.4, 1.4, **e_),
                W_(3.5, 1.3, 1.4, 1.4, **e_),
                W_(-3.5, 1.3, 4.7, 1.4, **e_),
                W_(1.5, 1.3, 4.7, 1.4, **e_),
            ],
            E=[W_(0, 1.3, 1.4, 1.4, **e_), W_(0, 1.3, 4.7, 1.4, **e_)],
        ),
        plinth=0.5,
        pm="par_grey",
        par=0.5,
        parm="par_grey",
        cop="par_grey",
        slab="par_grey",
        over=0.5,
        extra=unfinished,
        room=(2.5, 2.5, 4.5, 5.5, 2.7, "par_grey"),
    )
    H(
        c,
        "Old cream house with arches",
        62.5,
        58.0,
        8.5,
        8,
        -8,
        st=2,
        wall="cream_house",
        ops=dict(
            S=[
                W_(-2.4, 1.2, 1.2, 1.5, st="open", arch=0.6, sh=""),
                W_(0, 1.2, 1.2, 1.5, arch=0.6, sh=""),
                W_(2.4, 1.2, 1.2, 1.5, arch=0.6, sh=""),
                W_(-2.4, 1.2, 4.3, 1.5, arch=0.6, sh=""),
                W_(0, 1.2, 4.3, 1.5, arch=0.6, sh=""),
                W_(2.4, 1.2, 4.3, 1.5, arch=0.6, sh=""),
            ],
            W=[W_(-2), W_(2), W_(-2, 1.1, 4.3), W_(2, 1.1, 4.3)],
        ),
        par=0.9,
        over=0.6,
    )
    H(
        c,
        "White-washed house",
        50.0,
        61.6,
        8.0,
        5.4,
        -6,
        wall="white_house",
        ops=dict(S=[W_(-2.4, 1.1), D_(0, 1.0), W_(2.4, 1.1)], W=[W_(0)]),
        par=0.5,
        over=0.5,
    )
    H(
        c,
        "Tile house beyond the field",
        41.6,
        64.2,
        8.4,
        5.0,
        -4,
        wall="plaster_grey",
        ops=dict(S=[W_(-2.4, 0.9), D_(0.2, 1.0), W_(2.6, 0.9)], W=[W_(0, 0.9)]),
        fh=2.4,
        roof="gable",
        pitch=1.5,
    )
    H(
        c,
        "Brick outhouse",
        46.8,
        57.0,
        3.4,
        2.8,
        -6,
        wall="brick_wall",
        ops=dict(S=[D_(0, 0.9, 0.1, 1.8, sh="", leaf="door_grey", steps=0)]),
        fh=2.1,
        plinth=0.1,
        par=0.1,
    )
    H(
        c,
        "Tile house by the square",
        34.0,
        70.0,
        5.4,
        7.2,
        -6,
        wall=[(1e9, "plaster_grey")],
        ops=dict(
            W=[W_(-1.8, 0.8, 1.1, 0.9, sh="", st="grid"), D_(1.4, 0.9, 0.2, 1.8, sh="", leaf="red_wall")],
            S=[W_(-1.2, 1.2, 1.0, 1.0, st="grid", fr="cement", bar="cement", sh="")],
        ),
        fh=2.2,
        plinth=0.2,
        roof="gable",
        axis="y",
        pitch=1.35,
        extra=lambda b, w, d, h: quad(b, side(w, d, "S"), -2.6, -0.4, 0.1, 2.2, "brick_wall", 0.006),
    )
    b = MB()
    heap(b, 33.6, 63.6, 2.2, 1.3, 1.35, "hay", 8, 0.07)
    b.obj("Straw heap", c)
    FOOT.append((33.6, 63.6, 4.6, 2.8, 0))
    H(
        c,
        "House with crenellated roof",
        36.8,
        82.3,
        6.4,
        8.0,
        14,
        st=2,
        wall="plaster_grey",
        ops=dict(W=[W_(-2, 1.1), W_(1.8, 1.1), W_(-2, 1.1, 4.3), W_(1.8, 1.1, 4.3)], S=[W_(-1, 1.2), W_(-1, 1.2, 4.3)]),
        par=0.5,
        over=0.2,
        extra=lambda b, w, d, h: [
            b.box((x, y, h + 0.95), (0.45, 0.16, 0.4), M["plaster_grey"], r_)
            for r_, L in ((0, w),)
            for x in np.arange(-w / 2 + 0.3, w / 2, 0.85)
            for y in (-d / 2 + 0.07, d / 2 - 0.07)
        ]
        + [
            b.box((x, y, h + 0.95), (0.16, 0.45, 0.4), M["plaster_grey"])
            for y in np.arange(-d / 2 + 0.3, d / 2, 0.85)
            for x in (-w / 2 + 0.07, w / 2 - 0.07)
        ],
    )
    H(
        c,
        "Pond-side house",
        84.1,
        9.35,
        12,
        4.6,
        -7,
        st=2,
        wall="plaster_dark",
        ops=dict(
            N=[W_(-3), D_(0), W_(3), W_(-3, 1.1, 4.3), W_(2, 1.1, 4.3)],
            S=[W_(-3, 1.2), W_(0, 1.2), W_(3, 1.2), W_(-3, 1.2, 4.3, fr="blue_win"), W_(2, 1.2, 4.3, fr="blue_win")],
            W=[W_(0)],
        ),
        par=0.6,
        over=0.4,
    )
    b = MB()
    x, y = 58.4, 30.2
    b.tube([(x, y, -0.3), (x, y, 9.5)], np.array([0.13, 0.07]), M["steel"], 10)
    wl(b, x, y, 20)
    b.box((0, 0, 9.45), (1.5, 0.08, 0.08), M["steel"])
    [b.box((s, -0.12, 9.6), (0.34, 0.12, 0.30), M["blk"], 0) for s in (-0.65, -0.22, 0.22, 0.65)]
    [b.box((s, -0.19, 9.6), (0.28, 0.02, 0.24), M["white_pl"], 0) for s in (-0.65, -0.22, 0.22, 0.65)]
    b.frame()
    b.obj("Flood light mast", c)


def around(c):
    """J: simpler houses that close the view beyond the loop"""
    g = np.random.default_rng(9)
    W1 = [
        "white_house",
        "cream_house",
        "plaster_grey",
        "yellow_house",
        "pink_house",
        "green_house",
        "turq_light",
        "brick_wall",
        "lilac",
        "plaster_dark",
    ]
    L = [
        (-8, 122, 11, 8, 1),
        (12, 118, 9, 8, 2),
        (27, 117, 8, 9, 2),
        (3, 101, 8, 6, 1),
        (21, 103, 9, 7, 2),
        (44, 83, 9, 7, 2),
        (55, 82, 8, 7, 1),
        (67, 84, 9, 8, 2),
        (47, 95, 8, 8, 2),
        (60, 97, 9, 7, 1),
        (76, 95, 8, 8, 2),
        (74, 68, 8, 7, 1),
        (85, 62, 9, 8, 2),
        (88, 84, 8, 8, 1),
        (96, 44, 10, 8, 2),
        (100, 26, 9, 7, 1),
        (-72, 96, 7, 6, 0),
        (-73, 78, 8, 6, 1),
        (-74, 61, 8, 7, 2),
        (-83, 38, 9, 9, 2),
        (-84, 22, 9, 8, 1),
        (-82, 4, 9, 9, 2),
        (-78, -14, 8, 7, 2),
        (-79, -29, 8, 6, 1),
        (-86, -46, 9, 8, 1),
        (-65, -56, 9, 7, 2),
        (-50, -55, 8, 7, 1),
        (-41, -51, 8, 7, 2),
        (-33, -60, 8, 8, 1),
        (-20, -57, 9, 7, 2),
        (-8, -55, 9, 7, 1),
        (5, -59, 10, 7, 2),
        (19, -55, 9, 8, 2),
        (37, -46, 8, 7, 1),
        (49, -48, 9, 7, 2),
        (41, -60, 9, 8, 1),
        (57, -64, 10, 8, 2),
        (72, -62, 9, 7, 1),
        (133, -12, 9, 8, 2),
        (130, 6, 9, 8, 1),
        (118, 14, 10, 7, 2),
        (-7, 2, 9, 7, 1),
        (4, -3, 8, 6, 0),
        (-18, 14, 8, 8, 1),
        (-14, 3.5, 6, 5, 0),
        (14, 1.5, 7, 6, 1),
        (-22, 3, 5, 5, 0),
        (22, 1.5, 6, 6, 1),
        (-2, 57.5, 8, 6, 0),
        (7, 60, 5, 6, 0),
    ]
    for i, (x, y, w, d, s) in enumerate(L):
        wm = W1[int(g.integers(len(W1)))]
        o = {
            k: [
                W_(q, 1.1, z, 1.2, st="bars", fr="wood_brown", sh="flat")
                for q in ((-w / 4, w / 4) if k in "SN" else (-d / 4, d / 4))
                for z in ([1.15, 4.3] if s == 2 else [1.15])
            ]
            for k in "SNEW"
        }
        rot = g.uniform(-9, 9)
        if s == 0:
            H(
                c,
                f"Village tile house {i+1}",
                x,
                y,
                w,
                d,
                rot,
                wall=["mud_wall", BO, "plaster_grey"][i % 3],
                ops={k: [W_(0, 0.9, 1.0, 0.9, sh="")] for k in "SEW"},
                fh=2.3,
                plinth=0.15,
                roof="gable",
                pitch=1.4,
                rm="tin:tin_grey" if i % 4 == 0 else "tile:tile_red",
            )
        else:
            H(
                c,
                f"Village house {i+1}",
                x,
                y,
                w,
                d,
                rot,
                st=s,
                wall=wm,
                ops=o,
                par=g.choice([0.5, 0.8, 1.0]),
                over=g.choice([0.2, 0.5]),
                tanks=[(w / 4, d / 5, "tank_black")] if i % 3 == 0 else (),
                room=(-w / 5, d / 8, w * 0.4, d * 0.45, 2.5, wm) if i % 4 == 1 else None,
            )


def poles(c):
    """K: electricity poles with cables, the transformer, the pond steps"""
    b = MB()
    P = [
        (31.0, 74.4),
        (-4.6, 87.0),
        (-22.6, 85.0),
        (-38.9, 89.4),
        (-43.3, 81.6),
        (-38.9, 72.6),
        (-42.6, 65.6),
        (-41.2, 53.4),
        (-40.1, 43.6),
        (-36.6, 37.2),
        (-48.6, 27.9),
        (-50.9, 18.6),
        (-51.2, 8.9),
        (-46.6, 0.2),
        (-49.2, -7.2),
        (-46.9, -20.0),
        (-42.9, -28.6),
        (-35.0, -38.4),
        (-24, -36.2),
        (-10.4, -39.0),
        (3.4, -34.9),
        (15.4, -33.9),
        (26.4, -36.5),
    ]
    T = [
        pole(
            b,
            x,
            y,
            h=7.6 + 0.5 * math.sin(i * 2.1),
            lean=(0.02 * math.sin(i * 3.3), 0.02 * math.cos(i * 1.9)),
            arm=1,
            an=i * 0.7,
            lamp=i % 3 == 1,
        )
        for i, (x, y) in enumerate(P)
    ]
    P2 = [(32.3, -29.6), (32.7, -20.6), (35.0, -10.2), (39.4, -1.2), (43.9, 6.6), (48.9, 14.6), (49.3, 25.3)]
    T2 = [
        pole(b, x, y, h=8.2, lean=(0.015 * math.sin(i * 2.7), 0.02 * math.cos(i * 1.3)), arm=2, an=1.1, lamp=i % 2 == 0)
        for i, (x, y) in enumerate(P2)
    ]
    P3 = [(37.4, 38.6), (33.9, 49.2), (33.4, 58.4)]
    T3 = [pole(b, x, y, h=8, lean=(0.02 * (-1) ** i, 0.03), arm=1, an=0.3, lamp=i == 1) for i, (x, y) in enumerate(P3)]
    P4 = [(61.5, 14.4), (78, 12.2)]
    T4 = [pole(b, x, y, h=8, arm=2, an=1.6) for x, y in P4]

    def run(T, n=3):
        for a, q in zip(T[:-1], T[1:]):
            for k in range(n):
                o = np.array([(k - 1) * 0.16, (k - 1) * 0.12, 0.12 - 0.0 * k])
                cable(b, a + o, q + o, 0.55 + 0.12 * k)

    run(T)
    run([T[-1]] + T2)
    run([T2[-1]] + T3 + [T[0]])
    run([T2[-1]] + T4)
    for i, t in enumerate(T + T2):  # service wires to the nearest houses
        near = sorted(FOOT, key=lambda f: (f[0] - t[0]) ** 2 + (f[1] - t[1]) ** 2)[:3]
        for f in near[:2]:
            if f[2] > 3 and f[3] > 3:
                cable(
                    b, t - [0, 0, 0.5], (f[0] + (t[0] - f[0]) * 0.3, f[1] + (t[1] - f[1]) * 0.3, 3.4), 0.35, 0.007, 10
                )
    for dx in (-0.9, 0.9):
        pole(b, 32.6 + dx * 0.5, -25.6 + dx, h=8.4, arm=2, an=1.1)
    wl(b, 32.6, -25.6, 62)
    b.box((0, 0, 5.0), (2.3, 0.14, 0.10), M["iron"])
    b.box((0, 0, 3.4), (2.3, 0.14, 0.10), M["iron"])
    b.b2((-0.55, -0.38, 3.45), (0.55, 0.38, 4.5), M["tower_grey"])
    [b.b2((x - 0.03, -0.50, 3.6), (x + 0.03, 0.50, 4.35), M["tower_grey"]) for x in np.arange(-0.5, 0.55, 0.14)]
    [
        b.lathe([(0.05, 4.5), (0.08, 4.58), (0.05, 4.66), (0.07, 4.74), (0.02, 4.82)], M["terracotta"], 8, (x, 0, 0))
        for x in (-0.3, 0, 0.3)
    ]
    b.b2((-0.3, -0.42, 1.1), (0.4, -0.12, 2.1), M["green_light"])
    [
        b.tube(bez([(x, -0.2, 2.1), (x * 1.5, -0.3, 2.8), (x, -0.1, 3.5)], 8), 0.022, M["blk"], 5)
        for x in (-0.15, 0, 0.2)
    ]
    b.frame()
    b.obj("Electric poles and wires", c)
    b = MB()
    ghat(b, 46.0, 2.4, -120, 2.4, 9)
    ghat(b, 57.5, 12.0, 180 + 8, 3.0, 9)
    ghat(b, 24.0, 38.6, 115, 2.2, 9)
    b.tube([(44.2, 1.0, -1.8), (43.0, 4.0, 3.2)], 0.045, M["steel"], 7)
    b.tube([(41.8, -5.2, -1.8), (39.9, -7.0, 3.0)], 0.045, M["steel"], 7)
    wl(b, 37.0, -13.0, 60)
    b.box((0, 0, 0.25), (1.3, 0.4, 0.12), M["cement"])
    b.frame()
    P = [(36.6, -15.5), (39.6, -6.2), (41.2, -3.0)]
    b.obj("Pond steps", c)


def build(root):
    G = [
        ("L01 Square", square),
        ("L02 North lane", north),
        ("L03 North-west corner", nw),
        ("L04 West lane", west),
        ("L05 South-west lane", southwest),
        ("L06 South-west corner", south_west_corner),
        ("L07 South lane", south),
        ("L08 East lane and shops", east),
        ("L09 Field and road", field),
        ("L10 Houses around", around),
        ("L11 Poles and wires", poles),
    ]
    for n, f in G:
        f(coll(n, root))
        print(n, "done", flush=True)


def free_(P, m):
    from locality import free

    return free(P, FOOT, m)
