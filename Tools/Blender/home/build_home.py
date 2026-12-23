"""Builds the lanes around the home from nothing: blender -b --factory-startup --python build_home.py [-- <other output file>]"""

import bpy, json, math, os, sys, time, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else paths.ART + "Home_Locality.blend"
T0 = time.time()


def log(*a):
    print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Barail home lanes"
root = sc.collection
import mats

hz = mats.haze
mats.haze = lambda t, s, a=1.0: hz(t, s, 0.38)
mats.build()
mats.SAT = 0.97
import home_mats, plants

home_mats.build()
plants.mats_()
mats.paint("sand_heap", (214, 186, 142), (190, 160, 118), 0.3, rough=0.95, bump=0.5)
home_mats.rec("sand_heap", (214, 186, 142), "paint", 0.3)
mats.paint("gravel", (150, 146, 138), (96, 92, 88), 0.9, rough=0.95, bump=1.0)
home_mats.rec("gravel", (150, 146, 138), "paint", 0.9)
json.dump(home_mats.O, open(paths.HOME_MATERIALS, "w"), indent=0)
log("materials")
from mats import M
from lib import coll, raw_mesh, objm, nrm
from locality import *
import houses

houses.FOOT.append((18.3, 62.4, 1, 1, 0))
c = coll("L00 Ground, lanes and water", root)


def axis(a, b, st, lo, hi):
    x = list(np.arange(a, b + 1e-6, st))
    s = st * 1.3
    while x[-1] < hi:
        x.append(x[-1] + s)
        s = min(s * 1.25, 9)
    s = st * 1.3
    while x[0] > lo:
        x.insert(0, x[0] - s)
        s = min(s * 1.25, 9)
    return np.array(x)


ax, ay = axis(-76, 92, 0.5, -240, 230), axis(-58, 116, 0.5, -200, 250)
X, Y = np.meshgrid(ax, ay, indexing="ij")
Z = zh(X, Y)
i = np.arange(X.size).reshape(X.shape)
F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
mk = masks(np.c_[X.ravel(), Y.ravel()])
mk.pop("wet")
objm("Ground", raw_mesh("Ground", np.c_[X.ravel(), Y.ravel(), Z.ravel()], F, M["ground"], mk), c)
log("ground", X.shape)


def strip(name, P, hw, mat, z, size, closed=False, skirt=0.10, nacross=5):
    """lane surface following the ground, with its own along / across texture coordinates"""
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / 0.8))
    t = np.linspace(0, s[-1], n)
    Q = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
    T = nrm(np.gradient(Q, axis=0))
    N = np.c_[-T[:, 1], T[:, 0]]
    o = np.r_[-1.0, np.linspace(-1, 1, nacross), 1.0]
    V = []
    U = []
    for j, q in enumerate(o):
        e = hw * q * (1 + (0.05 * np.sin(t * 1.3 + q) + 0.03 * np.sin(t * 3.1)) if abs(q) == 1 else 1)
        R = Q + N * e[:, None] if np.ndim(e) else Q + N * e
        zz = (
            zh(R[:, 0], R[:, 1]) * 0.6
            + z
            + 0.02 * (1 - q * q)
            - (skirt if j in (0, len(o) - 1) else 0)
            - (0 if closed else (1 - np.clip(np.minimum(t, s[-1] - t) / 1.8, 0, 1)) * (z + 0.07))
        )
        V.append(np.c_[R, zz])
        U.append(np.c_[np.full(n, q * hw), t])
    k = len(o)
    V = np.stack(V, 1).reshape(-1, 3)
    U = np.stack(U, 1).reshape(-1, 2)
    F = np.array(
        [(a * k + b, a * k + b + 1, (a + 1) * k + b + 1, (a + 1) * k + b) for a in range(n - 1) for b in range(k - 1)]
    )[:, ::-1]
    me = raw_mesh(name, V, F, M[mat], dict(rnd=np.full(len(V), 0.5)))
    if me.polygons[10].normal.z < 0:
        me.flip_normals()
    u = me.uv_layers.new(name="UVMap")
    vi = np.empty(len(me.loops), "i4")
    me.loops.foreach_get("vertex_index", vi)
    u.data.foreach_set("uv", U[vi].astype("f4").ravel())
    return objm(name, me, c)


strip("Village lane", SL[6:], LW, "lane_slab", 0.045, 3.0)
strip("Paver road", SM, MW, "lane_paver", 0.055, 1.0)
strip("South-west side lane", [(-44.0, -25.4)] + SIDE["southwest"][1:], 1.15, "lane_slab", 0.04, 3.0)
strip("East side lane", SIDE["east"], 1.3, "lane_paver", 0.04, 1.0)
strip("South side lane", SIDE["south"], 1.0, "lane_slab", 0.04, 3.0)
strip("Brick paved court way", SIDE["court"], 1.15, "brick_paved", 0.035, 1.0)
strip("Mustard house court", [(-59.2, -17.2), (-49.8, -16.4)], 2.2, "brick_paved", 0.05, 1.0, nacross=9)
for k, nm, m in (
    ("E", "East pond", "pond_water"),
    ("I", "Inner pond", "pond_water"),
    ("W", "West pond", "pond_green"),
    ("L", "River", "beel_water"),
):
    q, z = SW[k]
    q = np.asarray(q)
    ctr = q.mean(0)
    q = ctr + (q - ctr) * (1 + (2.0 / np.maximum(np.linalg.norm(q - ctr, axis=1), 1))[:, None]) if k != "L" else q
    me = bpy.data.meshes.new(nm)
    if k == "L":
        q = np.array(
            [
                (-240, -10),
                (-150, 24),
                (-104, 68),
                (-92, 84),
                (-78, 99),
                (-60, 110),
                (-44, 120),
                (-20, 134),
                (30, 172),
                (30, 250),
                (-240, 250),
            ],
            float,
        )
        q = ctr + (q - ctr) * 1.0
    me.from_pydata([(*p, z) for p in q], [], [tuple(range(len(q)))])
    me.update()
    me.flip_normals() if me.polygons[0].normal.z < 0 else None
    me.materials.append(M[m])
    u = me.uv_layers.new(name="UVMap")
    vi = [l.vertex_index for l in me.loops]
    u.data.foreach_set("uv", q[vi].astype("f4").ravel())
    objm(nm, me, c)
log("lanes and water")
houses.build(root)


def outline(f, n=9):
    a = math.radians(f[4])
    c_, s_ = math.cos(a), math.sin(a)
    t = np.linspace(-0.5, 0.5, n)
    q = np.concatenate(
        [
            np.c_[t * f[2], np.full(n, -f[3] / 2)],
            np.c_[t * f[2], np.full(n, f[3] / 2)],
            np.c_[np.full(n, -f[2] / 2), t * f[3]],
            np.c_[np.full(n, f[2] / 2), t * f[3]],
        ]
    )
    return q @ np.array([[c_, s_], [-s_, c_]]) + f[:2]


for f in houses.FOOT:
    d = lanes_d(outline(f)).min()
    if d < 0.15:
        print("IN LANE", [round(float(v), 1) for v in f], round(float(d), 2))
for v in np.concatenate([SL, SM[4:]]):
    pass
log("houses", len(houses.FOOT))
import green

green.build(root)


def corridor(a, b, w):
    """keep a view open: no loose bushes, far trees or garden plants within w metres of the line a-b"""
    n = 0
    for cn in ("G3 Trees around", "G4 Bushes", "G5 Garden plants"):
        for o in [o for o in bpy.data.collections[cn].objects if o.parent is None and not o.name.startswith("Weed")]:
            if line_d(np.array([o.location[:2]]), np.array([a, b], float))[0] < w:
                [bpy.data.objects.remove(x) for x in list(o.children)]
                bpy.data.objects.remove(o)
                n += 1
    log("view opened, removed", n)


corridor((-46.5, 100.5), (-74, 118), 4.2)
log("green")
import light

light.build(root)
cc = bpy.data.collections["00 Camera & light"]
for o in list(cc.objects):
    if o.type == "CAMERA" or o.type == "LIGHT" and o.data.type != "SUN":
        bpy.data.objects.remove(o)
from mathutils import Vector

VIEWS = [
    ("1 Durga temple square", (26.0, 68.2, 1.7), (15.5, 80.5, 2.5), 20),
    ("2 Banyan seat", (22.6, 71.0, 1.65), (17.2, 60.5, 2.6), 19),
    ("3 North lane", (-1.2, 82.4, 1.65), (-16, 87, 1.7), 20),
    ("4 River bank", (-46.5, 100.5, 1.65), (-72, 116, 0.9), 21),
    ("5 Brick house corner", (-41.9, 83.8, 1.65), (-36.2, 72.5, 2.8), 20),
    ("6 West lane", (-40.4, 61.6, 1.65), (-39.4, 45, 1.8), 20),
    ("7 Red house bend", (-46.8, 28.6, 1.65), (-44.6, 17.6, 2.4), 20),
    ("8 Turquoise house lane", (-49.3, 12.8, 1.65), (-49.4, -3, 1.9), 20),
    ("9 Pink house bend", (-48.2, -6.4, 1.65), (-41.5, -18.5, 2.0), 20),
    ("A South lane", (-24.4, -37.7, 1.65), (-2, -37.2, 1.8), 21),
    ("B Shops by the pond", (30.0, -31.0, 1.65), (29.0, -16, 2.0), 20),
    ("C Turquoise house and pond", (37.6, -3.6, 1.65), (35.6, 8, 2.4), 19),
    ("D Yellow corner house", (52.6, 23.6, 1.65), (41, 26.6, 2.0), 20),
    ("E Open field", (38.6, 38.6, 1.65), (70, 37, 2.4), 20),
    ("F From above", (52, -62, 46), (-2, 26, 0), 24),
]
for n, p, l, lens in VIEWS:
    q = bpy.data.cameras.new("CAM " + n)
    o = bpy.data.objects.new("CAM " + n, q)
    cc.objects.link(o)
    z = 0 if n[0] == "F" else zh(p[0], p[1])
    o.location = (p[0], p[1], p[2] + z)
    o.rotation_euler = (Vector(l) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    q.lens = lens
    q.clip_start = 0.03
    q.clip_end = 600
sc.camera = bpy.data.objects["CAM 1 Durga temple square"]
sc.view_settings.exposure = 0.18
for n in ("_Library (plants)", "_Library (instanced sources)"):
    l = bpy.context.view_layer.layer_collection.children.get(n)
    if l:
        l.exclude = True
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type == "VIEW_3D":
            s = a.spaces.active
            s.clip_end = 800
            s.shading.color_type = "MATERIAL"
            s.region_3d.view_perspective = "CAMERA"
            s.overlay.show_floor = False
u = sum(len(m.polygons) for m in bpy.data.meshes)
v = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
log("objects", len(bpy.data.objects), "unique faces", u, "with copies", v)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log("saved", round(os.path.getsize(OUT) / 1e6, 1), "MB")
