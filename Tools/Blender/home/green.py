"""Trees, palms and garden plants of the home lanes (positions read from the satellite picture and the street photos)."""

import bpy, math, numpy as np
import paths
from lib import coll, objm
import veg, plants, props
from kit import MB
from mats import M
from locality import *
import houses

zz = lambda x, y: zh(float(x), float(y))
# big trees next to the lanes: type, x, y, scale, height factor
NEAR = [
    ("near", 2.6, 87.2, 0.78, 1.0),
    ("right", -3.2, 88.6, 0.7, 1.0),
    ("round", 17.6, 91.2, 1.25, 1.1),
    ("round", 24.4, 87.2, 1.05, 1.0),
    ("bgB", 26.0, 93.5, 0.85, 1.0),
    ("bgA", 23.0, 99.5, 0.95, 1.0),
    ("bgB", 9.5, 97.5, 0.9, 1.0),
    ("near", -20.9, 79.6, 0.55, 1.0),
    ("right", -28.4, 83.2, 0.45, 1.0),
    ("round", -22.6, 99.5, 1.15, 1.0),
    ("bgB", -31.8, 100.6, 0.8, 1.0),
    ("lean", -43.6, 97.4, 1.25, 1.1),
    ("near", -50.5, 90.8, 0.62, 1.0),
    ("bgB", -54.5, 93.0, 0.62, 0.9),
    ("right", -44.4, 90.4, 0.42, 1.0),
    ("round", -35.9, 60.6, 1.25, 1.0),
    ("right", -33.0, 57.4, 0.78, 1.0),
    ("bgA", -27.8, 69.8, 0.62, 0.9),
    ("near", -29.2, 63.4, 0.5, 1.0),
    ("round", -50.6, 52.8, 1.1, 1.0),
    ("bgC", -52.4, 42.6, 0.95, 1.1),
    ("bgA", -51.6, 36.6, 0.85, 1.0),
    ("lean", -57.6, 21.6, 0.95, 0.9),
    ("near", -58.6, 27.6, 0.42, 1.0),
    ("right", -40.6, -4.4, 1.12, 1.0),
    ("round", -36.3, -2.9, 1.35, 1.0),
    ("round", -43.4, -1.6, 0.95, 1.0),
    ("near", -49.0, -29.8, 0.58, 0.9),
    ("near", -53.0, -30.6, 0.62, 0.9),
    ("near", -45.6, -35.4, 0.48, 0.9),
    ("near", -47.4, -24.6, 0.42, 0.9),
    ("bgB", -60.5, -52.5, 0.8, 1.0),
    ("right", -27.4, -41.6, 0.95, 1.0),
    ("round", -22.0, -46.8, 1.4, 1.0),
    ("near", -33.6, -45.2, 0.5, 1.0),
    ("round", 17.2, -27.4, 1.35, 1.0),
    ("right", 22.6, -32.0, 0.92, 1.0),
    ("round", 25.2, -29.6, 1.1, 1.0),
    ("round", 19.4, -22.6, 1.2, 1.0),
    ("bgA", 15.6, -16.4, 0.8, 1.0),
    ("right", 20.6, -16.8, 0.75, 1.0),
    ("round", 6.2, -46.2, 1.45, 1.0),
    ("right", 10.8, -46.0, 0.95, 1.0),
    ("bgB", 1.4, -50.4, 0.8, 1.0),
    ("lean", 36.0, 6.8, 1.15, 1.15),
    ("near", 34.6, 10.6, 0.42, 1.0),
    ("round", 34.4, 33.2, 1.3, 1.0),
    ("right", 33.0, 37.4, 0.85, 1.0),
    ("bgA", 30.2, 33.6, 0.72, 1.0),
    ("bgC", 71.0, 24.6, 1.05, 1.0),
    ("bgB", 57.0, 53.2, 0.62, 0.8),
    ("bgA", 40.2, 57.6, 0.62, 0.8),
    ("bgC", 44.0, -36.4, 0.85, 1.0),
    ("bgA", 57.6, -34.4, 0.85, 1.0),
    ("bgB", 38.4, -40.6, 0.7, 1.0),
    ("round", 60.4, -30.4, 1.0, 1.0),
    ("bgA", 14.4, 64.6, 0.52, 0.9),
    ("right", 23.6, 56.6, 0.5, 1.0),
    ("bgB", 4.4, 64.0, 0.6, 0.9),
]
PALM = [
    (-3.4, 85.0, "A", 0.95),
    (4.6, 84.4, "B", 0.9),
    (9.0, 86.6, "A", 1.02),
    (-24.5, 97.6, "B", 1.0),
    (-19.0, 96.6, "A", 0.92),
    (-38.6, 96.6, "A", 1.05),
    (-41.4, 103.8, "B", 0.9),
    (-29.6, 67.0, "A", 0.95),
    (-26.8, 64.9, "B", 0.85),
    (-29.4, 77.8, "A", 0.82),
    (-37.6, 52.8, "A", 0.92),
    (-47.6, 59.0, "B", 0.72),
    (-49.6, 55.8, "A", 0.78),
    (-54.6, 49.2, "B", 0.95),
    (-59.8, 43.4, "A", 1.0),
    (-61.5, 31.0, "A", 1.0),
    (13.6, -36.2 + 2.6, "A", 0.92),
    (3.6, -34.2, "B", 0.86),
    (16.4, -32.6, "B", 0.9),
    (24.4, -24.4, "A", 0.8),
    (6.6, -15.4, "B", 1.0),
    (-6.0, -10.4, "A", 0.95),
    (49.2, -29.4, "A", 0.95),
    (51.6, -30.8, "B", 0.85),
    (46.6, -32.2, "A", 0.82),
    (53.8, -29.0, "B", 0.9),
    (50.2, -32.8, "A", 1.0),
    (27.2, 36.4, "B", 0.9),
    (26.8, 29.4, "A", 0.95),
    (27.0, 24.0, "B", 1.0),
    (25.2, 18.6, "A", 0.9),
    (22.6, 12.6, "B", 0.95),
    (16.0, 7.6, "A", 0.9),
    (6.0, 7.4, "B", 0.95),
    (-4.8, 12.6, "A", 0.9),
    (-7.0, 20.2, "B", 0.92),
    (-7.2, 30.0, "A", 0.9),
    (-5.8, 41.4, "B", 0.95),
    (2.0, 47.6, "A", 0.9),
    (12.4, 47.0, "B", 0.9),
    (20.6, 42.4, "A", 0.95),
    (56.8, 49.6, "A", 0.72),
    (66.5, 48.5, "B", 0.9),
    (69.0, 30.6, "A", 0.95),
    (66.0, 63.8, "B", 1.0),
    (36.6, 78.6, "A", 0.9),
    (40.2, 88.0, "B", 0.95),
    (-63.5, 66.0, "A", 0.95),
    (-66.4, 71.2, "B", 0.9),
    (-60.4, -24.6, "A", 0.9),
    (-36.6, -48.4, "B", 0.95),
    (30.6, -46.6, "A", 0.9),
    (34.4, -51.6, "B", 0.9),
]
ARECA = [
    (26.9, 61.4, 1.0),
    (25.7, 60.0, 0.85),
    (47.2, 7.6, 0.62),
    (48.9, 9.4, 0.5),
    (24.0, 52.6, 1.05),
    (22.6, 50.4, 0.95),
    (-14.4, 66.2, 1.05),
    (-12.4, 57.4, 1.0),
    (-20.2, 56.2, 1.1),
    (-24.4, 57.0, 0.95),
    (11.6, 93.4, 0.8),
    (-31.4, -19.6, 0.8),
    (26.8, -38.2 + 3.4, 0.6),
]
BAN = [
    (-50.4, -21.4),
    (-53.4, -19.8),
    (-55.6, -23.0),
    (-48.4, -22.6),
    (-51.8, -24.2),
    (-52.0, 15.9),
    (-52.8, 55.2),
    (-56.6, 54.2),
    (-50.2, 60.0),
    (-46.0, 31.6),
    (-37.2, 31.4),
    (-34.6, 33.4),
    (21.8, 47.4),
    (24.6, 49.4),
    (27.0, 43.2),
    (-57.4, -45.8),
    (33.8, -38.2),
    (36.8, -42.6),
    (-20.0, 85.0),
    (5.0, 93.0),
]
PAP = [
    (-46.4, 57.6),
    (-47.8, 54.6),
    (-44.4, 55.6),
    (-40.6, 33.6),
    (39.8, -3.0),
    (-9.2, -33.4),
    (36.0, 74.4),
    (37.8, 72.8),
    (-44.0, -5.8),
    (-58.0, -20.4),
    (30.6, 47.4),
    (-31.0, -21.0),
]
BAMB = [
    (27.0, 47.6, 1.0),
    (26.0, 51.4, 0.95),
    (24.6, 55.4, 0.85),
    (27.4, 56.4, 0.7),
    (27.0, 87.4, 0.95),
    (30.6, 98.6, 1.0),
    (-64.0, 55.0, 1.0),
    (-60.0, -37.6, 0.9),
    (63.2, 41.6, 0.8),
]


def clear(x, y, m):
    """nudge a fixed plant off the lanes"""
    p = np.array([x, y], float)
    e = 0.05
    for _ in range(80):
        d = lanes_d(p[None])[0]
        if d >= m:
            break
        g = np.array([lanes_d(p[None] + [e, 0])[0] - d, lanes_d(p[None] + [0, e])[0] - d]) / e
        p += g / max(np.linalg.norm(g), 1e-6) * 0.12
    return p


def pts(n, x0, x1, y0, y1, r):
    return np.c_[r.uniform(x0, x1, n), r.uniform(y0, y1, n)]


def dry(P, m=1.0):
    ok = np.ones(len(P), bool)
    for q, _ in SW.values():
        ok &= poly_sd(P, q) > m
    return ok


def roads(P, m):
    ok = lanes_d(P) > m
    [ok.__iand__(line_d(P, q) > m + 1.3) for q in SIDE.values()]
    return ok


def build(root):
    r = np.random.default_rng(41)
    T = {
        n: veg.tree_mesh(n, l, b)
        for n, l, b in (
            ("near", "leaf_near", "bark_near"),
            ("right", "leaf_right", "bark_right"),
            ("banyan", "leaf_banyan", "bark_banyan"),
            ("lean", "leaf_mid", "bark_right"),
            ("round", "leaf_round", "bark_near"),
            ("shrub", "leaf_mid", "bark_shrub"),
            ("bgA", "leaf_dark", "bark_bg"),
            ("bgB", "leaf_mid", "bark_bg"),
            ("bgC", "leaf_dark", "bark_bg"),
            ("teakA", "leaf_teak", "bark_bg"),
            ("teakB", "leaf_teak", "bark_bg"),
            ("bush", "leaf_mid", "bark_bg"),
        )
    }

    def put(c, k, name, x, y, a, s, z=None):
        veg_put(c, T[k], name, (x, y), a, s, z)

    def veg_put(c, me, name, p, a, s, z):
        o = objm(name + " trunk", me[0], c, (p[0], p[1], zz(*p) if z is None else z), a, s)
        l = objm(name + " leaves", me[1], c)
        l.parent = o
        return o

    c = coll("G1 Trees by the lane", root)
    z = zz(18.3, 62.4)
    veg.banyan_trunk(c)
    o = bpy.data.objects["Banyan fluted trunk"]
    o.name = "Square banyan trunk"
    o.location = (18.3, 62.4, z - 0.25)
    o.scale = (0.62, 0.62, 0.62)
    put(c, "banyan", "Square banyan", 18.3, 62.4, 1.2, np.array([0.68, 0.68, 0.66]), z + 0.05)
    for i, (k, x, y, s, h) in enumerate(NEAR):
        x, y = clear(x, y, 0.9)
        put(c, k, f"{k} tree {i+1}", x, y, r.random() * 6.28, np.array([1, 1, h]) * s * r.uniform(0.95, 1.05))
    c = coll("G2 Palms", root)
    PM = dict(
        A=veg.palm(21, 8.4, 0.8, 30, 4.3, 0.034, (0, 0.33, 0.66)),
        B=veg.palm(25, 10.4, -1.3, 32, 4.5, 0.034, (0, 0.33, 0.66)),
    )
    AR = veg.palm(9, 5.2, 0.2, 11, 1.7)
    for i, (x, y, k, s) in enumerate(PALM):
        x, y = clear(x, y, 0.7)
        veg_put(c, PM[k], f"Coconut palm {i+1}", (x, y), r.random() * 6.28, s, None)
    for i, (x, y, s) in enumerate(ARECA):
        x, y = clear(x, y, 0.6)
        veg_put(c, AR, f"Areca palm {i+1}", (x, y), r.random() * 6.28, s * 1.15, None)
    # --- trees beyond the lanes: random, but never in houses, water or roads
    c = coll("G3 Trees around", root)
    P = pts(2600, -112, 124, -78, 136, r)
    ok = (
        dry(P, 1.6)
        & roads(P, 3.2)
        & houses.free_(P, 2.3)
        & (poly_sd(P, SQ) > 3)
        & (np.linalg.norm(P - [18.3, 62.4], axis=1) > 6)
    )
    n = 0.5 + 0.5 * np.sin(P[:, 0] * 0.071 + 1.1) * np.cos(P[:, 1] * 0.083 - 0.4)
    far = np.maximum(np.abs(P[:, 0] - 0) - 58, np.abs(P[:, 1] - 24) - 66)
    f = poly_sd(P, np.array([(37, 31), (32, 46), (36, 60), (58, 56), (60, 24), (52, 22)])) > 0
    ok &= f & (r.random(len(P)) < np.where(far > 0, 0.9, 0.25 + 0.5 * n))
    P = P[ok]
    keep = []
    fixed = np.array([(x, y) for _, x, y, *_ in NEAR] + [(x, y) for x, y, *_ in PALM] + [(18.3, 62.4)])
    for p in P:
        if np.min(np.linalg.norm(fixed - p, axis=1)) < 4.2 or (
            keep and np.min(np.linalg.norm(np.array(keep) - p, axis=1)) < 5.6
        ):
            continue
        keep.append(p)
    keep = np.array(keep)
    edge = np.maximum(np.abs(keep[:, 0]) - 58, np.abs(keep[:, 1] - 24) - 66)
    for i, p in enumerate(keep):
        q = r.random()
        if q < 0.24:
            k = "AB"[int(r.integers(2))]
            veg_put(c, PM[k], f"Far palm {i+1}", p, r.random() * 6.28, r.uniform(0.75, 1.05), None)
        else:
            k = ["bgA", "bgB", "bgC", "bgA", "bgB", "round", "teakA"][int(r.integers(7))]
            s = r.uniform(0.62, 0.95) if edge[i] < 0 else r.uniform(0.9, 1.25)
            put(
                c,
                k,
                f"Far tree {i+1}",
                *p,
                r.random() * 6.28,
                np.array([1, 1, r.uniform(0.85, 1.15)]) * s * (1.35 if k == "round" else 1.0),
            )
    # --- horizon ring
    for i in range(120):
        a = i / 120 * 2 * math.pi + r.normal() * 0.02
        d = r.uniform(1.0, 1.16)
        p = (4 + 128 * d * math.cos(a), 28 + 118 * d * math.sin(a))
        if poly_sd(np.array([p]), SW["L"][0])[0] < 2:
            continue
        put(c, ["bgA", "bgB", "bgC"][i % 3], f"Horizon tree {i+1}", *p, r.random() * 6.28, r.uniform(1.1, 1.5))
    for i in range(34):
        x = -190 + i * 5.2 + r.normal()
        y = 191 + abs(r.normal()) * 4
        put(c, ["bgA", "bgB", "bgC"][i % 3], f"Far bank tree {i+1}", x, y, r.random() * 6.28, r.uniform(1.2, 1.7))
    # --- bushes on banks, along walls and under the trees
    c = coll("G4 Bushes", root)
    P = pts(9000, -78, 92, -60, 118, r)
    dl = lanes_d(P)
    sd = np.min([line_d(P, q) for q in SIDE.values()], 0)
    bank = np.min([np.abs(poly_sd(P, q) - 1.6) for q, _ in SW.values()], 0)
    g = masks(P)["grass"]
    ok = (
        dry(P, 0.5)
        & (dl > 0.9)
        & (sd > 1.9)
        & houses.free_(P, 0.55)
        & (poly_sd(P, SQ) > 1.0)
        & (np.linalg.norm(P - [18.3, 62.4], axis=1) > 3.6)
    )
    fld = poly_sd(P, np.array([(37, 31), (32, 46), (36, 60), (58, 56), (60, 24), (52, 22)])) < 0
    pr = np.where(bank < 1.3, 0.55, np.where(dl < 3.2, 0.17, 0.12)) * (g > 0.35) * np.where(fld, 0.12, 1.0)
    view = (poly_sd(P, POND_E) < 9) & (dl < 9.5) | (dl < 9) & (P[:, 0] < -33) & (P[:, 1] > 88)
    P = P[ok & ~view & (r.random(len(P)) < pr)]
    for i, p in enumerate(P):
        d_ = float(lanes_d(p[None])[0])
        s = r.uniform(0.22, 0.55) if d_ < 2.2 else r.uniform(0.45, 1.15)
        put(c, "bush", f"Bush {i+1}", *p, r.random() * 6.28, np.array([1, 1, r.uniform(0.6, 1.1)]) * s)
    # --- garden plants
    c = coll("G5 Garden plants", root)
    lib = coll("_Library (plants)", root)
    V = {}
    for nm, fn, k in (
        ("Banana", plants.banana, 3),
        ("Papaya", plants.papaya, 2),
        ("Taro", plants.taro, 3),
        ("Bamboo", plants.bamboo, 2),
        ("Weed", plants.weed, 4),
    ):
        for j in range(k):
            b = MB()
            fn(b, 0, 0, 0, 1.0, seed=j + 3)
            o = b.obj(f"{nm}{j}", lib)
            V[f"{nm}{j}"] = o.data

    def pl(k, x, y, s, i):
        objm(f"{k} plant {i}", V[k], c, (x, y, zz(x, y)), r.random() * 6.28, s)

    for i, (x, y) in enumerate(BAN):
        x, y = clear(x, y, 1.3)
        pl(f"Banana{i%3}", x, y, r.uniform(0.85, 1.15), i)
    for i, (x, y) in enumerate(PAP):
        x, y = clear(x, y, 0.6)
        pl(f"Papaya{i%2}", x, y, r.uniform(0.85, 1.2), i)
    for i, (x, y, s) in enumerate(BAMB):
        pl(f"Bamboo{i%2}", x, y, s, i)
    P = pts(9000, -78, 92, -60, 118, r)
    bank = np.min([np.where(poly_sd(P, q) > 0, poly_sd(P, q), 9) for q, _ in SW.values()], 0)
    dl = lanes_d(P)
    pr = np.where((bank > 0.3) & (bank < 2.6), 0.30, np.where((dl > 1.0) & (dl < 3.5), 0.018, 0.006))
    P = P[dry(P, 0.25) & (dl > 0.7) & houses.free_(P, 0.4) & (poly_sd(P, SQ) > 1.0) & (r.random(len(P)) < pr)]
    for i, p in enumerate(P):
        pl(f"Taro{i%3}", *p, r.uniform(0.7, 1.5), i)
    P = pts(95000, -74, 74, -58, 114, r)
    dl = lanes_d(P)
    g = masks(P)["grass"]
    wall = ~houses.free_(P, 0.75)
    bank = np.min([np.where(poly_sd(P, q) > 0, poly_sd(P, q), 9) for q, _ in SW.values()], 0)
    pr = (
        np.clip(
            np.where(wall, 0.55, 0) + np.where((dl > 0.1) & (dl < 1.7), 0.46, 0) + np.where(bank < 3.6, 0.62, 0) + 0.05,
            0,
            0.85,
        )
        * np.clip(g * 1.3 + 0.12 * wall, 0, 1)
        * np.where(dl < 14, 1, 0.25)
    )
    P = P[
        dry(P, 0.15)
        & (dl > 0.05)
        & houses.free_(P, 0.08)
        & (poly_sd(P, SQ) > 0.4)
        & (np.linalg.norm(P - [18.3, 62.4], axis=1) > 2.9)
        & (r.random(len(P)) < pr)
    ]
    for i, p in enumerate(P):
        pl(f"Weed{i%4}", *p, r.uniform(0.6, 1.7), i)
    print("weeds", len(P))
    # --- grass and fallen leaves
    with bpy.data.libraries.load(paths.ART + "Village_Temple.blend") as (A, B):
        B.collections = ["src_grass", "src_dry_leaves", "src_pebbles"]
    libs = coll("_Library (instanced sources)", root)
    for q in B.collections:
        libs.children.link(q)
        for o in q.objects:
            for s in o.material_slots:
                s.material = M[s.material.name.split(".")[0]]
    sc_ = coll("G6 Grass and leaves", root)

    def scat(name, src, P, s0, s1, k, flat=False, dz=0.0):
        n = len(P)
        Z = zh(P[:, 0], P[:, 1]) + dz
        rot = np.c_[r.normal(0, 0.9 if flat else 0.06, (n, 2)), r.random(n) * 6.28]
        props.scatter(name, sc_, src, np.c_[P, Z], rot, r.uniform(s0, s1, n), r.integers(0, k, n))

    P = pts(230000, -74, 74, -58, 114, r)
    g = masks(P)["grass"]
    dl = lanes_d(P)
    ok = dry(P, 0.4) & (dl > 0.15) & houses.free_(P, 0.15)
    near = dl < 9
    pr = g**1.3 * np.where(near, 0.70, 0.16)
    pr *= np.where(dl < 0.8, 1.2, 1)
    P = P[ok & (r.random(len(P)) < pr)]
    scat("Grass tufts", B.collections[0], P, 0.8, 1.9, 4)
    print("grass", len(P))
    TP = np.array([(x, y) for _, x, y, *_ in NEAR])
    P = np.concatenate([p + r.normal(0, 2.6, (110, 2)) for p in TP])
    ok = dry(P, 0.5) & houses.free_(P, 0.1)
    P = P[ok & (lanes_d(P) > -1.2)]
    scat("Dry leaf litter", B.collections[1], P, 0.7, 1.3, 5, True, 0.012)
    P = pts(14000, -60, 60, -50, 95, r)
    P = P[dry(P, 0.5) & (lanes_d(P) > 0.0) & (lanes_d(P) < 2.6) & houses.free_(P, 0.1)][:4200]
    scat("Pebbles", B.collections[2], P, 0.012, 0.055, 3, True, 0.0)
