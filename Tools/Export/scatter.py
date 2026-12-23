"""Splits grass, leaves and pebbles into density steps for the graphics settings: python scatter.py <temple|home>
For the temple it also measures how much sun each vehicle gets."""

import glob, json, os, sys, numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

OUT = dict(temple=paths.TEMPLE, home=paths.HOME)[sys.argv[1]]
L = json.load(open(OUT + "layout.json"))
[os.remove(f) for f in glob.glob(OUT + "scat_*.bin")]
r = np.random.default_rng(2)


def quat(e):  # Blender XYZ euler -> quaternion, mirrored into Unreal space
    c, s = np.cos(e / 2), np.sin(e / 2)
    cx, cy, cz = c.T
    sx, sy, sz = s.T
    w = cx * cy * cz + sx * sy * sz
    x = sx * cy * cz - cx * sy * sz
    y = cx * sy * cz + sx * cy * sz
    z = cx * cy * sz - sx * sy * cz
    return np.c_[-x, y, -z, w]


for nm, mesh, lay, steps in (
    ("Dry leaf litter", "DryLeaf", 3, ((0, 0.35), (1, 0.3), (2, 0.35))),
    ("Pebbles", "Pebble", 4, ((1, 0.4), (2, 0.6))),
    ("Grass tufts", "Grass", 1, ((0, 0.4), (1, 0.3), (2, 0.3))),
    ("Outer undergrowth", "Grass", 2, ((1, 0.34), (2, 0.33), (3, 0.33))),
):
    if nm not in L["scatter"]:
        continue
    d = L["scatter"][nm]
    co = np.array(d["co"])
    q = quat(np.array(d["rot"]))
    s = np.array(d["scl"])
    ix = np.array(d["idx"])
    u = r.random(len(co))
    lo = 0
    tot = 0
    for st, fr in steps:
        for k in np.unique(ix):
            m = (ix == k) & (u >= lo) & (u < lo + fr + 1e-9)
            a = np.c_[co[m] * [100, -100, 100], q[m], s[m], s[m], s[m]].astype("f4")
            tot += len(a)
            if len(a):
                a.tofile(OUT + f"scat_{mesh}{k}_{lay}_{st}.bin")
        lo += fr
    print(nm, len(co), "->", tot)
    assert tot == len(co)
if sys.argv[1] == "temple":
    im = np.asarray(Image.open(paths.TEXTURES + "T_Bake_Ground.png").convert("RGB"))[::-1].astype(float) / 255
    H = len(im)
    out = {}
    for lab, _, M in L["objects"]:
        x, y = M[0][3], M[1][3]
        if abs(x) < 31 and abs(y) < 31:
            i, j = int((32 - y) / 64 * H), int((x + 32) / 64 * H)
            out[lab] = round(
                float(np.clip(im[max(0, i - 26) : i + 26, max(0, j - 26) : j + 26, 1].mean() * 1.05, 0.0, 1)), 2
            )
    json.dump(out, open(OUT + "vehicle_sun.json", "w"))
    print(out)
