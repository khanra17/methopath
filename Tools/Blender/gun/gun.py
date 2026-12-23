"""Rifle with gloved hands: blender -b --factory-startup --python gun.py. Exports it for Unreal and saves Art/Rifle.blend.
x forward, y left, z up, metres; the bore runs along x at y=z=0."""

import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector as V, Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths, jtm

bpy.ops.wm.read_factory_settings(use_empty=True)
#            colour (linear)        rough metal
MAT = dict(
    steel=((0.030, 0.032, 0.036), 0.40, 0.9),
    edge=((0.17, 0.175, 0.185), 0.30, 1.0),
    dark=((0.012, 0.0125, 0.014), 0.55, 0.6),
    wood=((0.20, 0.062, 0.020), 0.42, 0.0),
    wood_edge=((0.29, 0.105, 0.038), 0.40, 0.0),
    grip=((0.014, 0.0135, 0.013), 0.62, 0.0),
    glove=((0.030, 0.031, 0.029), 0.82, 0.0),
    pad=((0.012, 0.012, 0.012), 0.60, 0.0),
    sleeve=((0.085, 0.092, 0.055), 0.92, 0.0),
    brass=((0.62, 0.38, 0.11), 0.28, 1.0),
    white=((0.7, 0.7, 0.66), 0.5, 0.0),
)
for n, (c, r, m) in MAT.items():
    x = bpy.data.materials.new(n)
    x.use_nodes = True
    b = x.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = m


def obj(name, bm, mat, edge=None, bev=0.0012, seg=2, smooth=True, angle=35):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(bpy.data.materials[mat])
    me.materials.append(bpy.data.materials[edge or mat])
    if bev:
        b = o.modifiers.new("b", "BEVEL")
        b.width = bev
        b.segments = seg
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(angle)
        b.material = 1
        b.harden_normals = False
    for p in me.polygons:
        p.use_smooth = smooth
    w = o.modifiers.new("w", "WEIGHTED_NORMAL")
    w.keep_sharp = False
    w.weight = 80
    return o


def box(x0, x1, y0, y1, z0, z1, mat="steel", edge="edge", bev=0.0012, taper=None, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        f = v.co.x + 0.5
        v.co = V((x0 + (x1 - x0) * f, y0 + (y1 - y0) * (v.co.y + 0.5), z0 + (z1 - z0) * (v.co.z + 0.5)))
        if taper:
            a, b = taper
            v.co.z = v.co.z + (a if v.co.z > (z0 + z1) / 2 else b) * f
    return obj(name, bm, mat, edge, bev)


def prism(pts, y0, y1, mat="steel", edge="edge", bev=0.0012, name="prism"):
    """side outline in x,z pushed out along y"""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    f = bm.faces.new(a)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    [setattr(v.co, "y", y1) for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, edge, bev)


def tube(prof, mat="steel", edge="edge", n=28, y=0, z=0, bev=0.0007, sy=1, sz=1, name="tube", caps=True, arc=None):
    """prof: (x,radius) list turned round the x axis"""
    bm = bmesh.new()
    R = []
    for x, r in prof:
        R.append(
            [
                bm.verts.new(
                    (x, y + r * sy * math.cos(2 * math.pi * k / n), z + r * sz * math.sin(2 * math.pi * k / n))
                )
                for k in range(n)
            ]
        )
    for a, b in zip(R, R[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if caps:
        bm.faces.new(R[0][::-1])
        bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, edge, bev, 1, angle=40)


def cyl_y(x, z, r, y0, y1, mat="edge", n=16):
    bm = bmesh.new()
    A = [
        [
            bm.verts.new((x + r * math.cos(2 * math.pi * k / n), y, z + r * math.sin(2 * math.pi * k / n)))
            for k in range(n)
        ]
        for y in (y0, y1)
    ]
    for k in range(n):
        bm.faces.new((A[0][k], A[0][(k + 1) % n], A[1][(k + 1) % n], A[1][k]))
    bm.faces.new(A[0])
    bm.faces.new(A[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj("pin", bm, mat, mat, 0.0005, 1)


G = []
add = G.append
# receiver and ribbed cover
add(prism([(0, -0.046), (0.262, -0.046), (0.262, 0.002), (0.0, 0.002), (-0.006, -0.012)], -0.0165, 0.0165))
add(box(-0.002, 0.262, -0.0178, 0.0178, -0.006, 0.002))
add(tube([(0.004, 0.0145), (0.007, 0.0172), (0.236, 0.0172), (0.238, 0.016)], y=0, z=0.001, sz=1.08, n=32, bev=0))
for x in (0.045, 0.075, 0.105, 0.182, 0.205):
    add(
        tube(
            [(x - 0.004, 0.0171), (x - 0.0025, 0.0186), (x + 0.0025, 0.0186), (x + 0.004, 0.0171)],
            z=0.001,
            sz=1.08,
            n=32,
            bev=0,
            caps=False,
            mat="steel",
        )
    )
add(box(0.100, 0.172, -0.0192, -0.0150, -0.004, 0.0135, "dark", "dark", 0.0008))
add(box(0.108, 0.166, -0.0200, -0.0170, 0.000, 0.0100, "edge", "edge", 0.001))  # ejection port and bolt
add(box(0.012, 0.120, -0.0188, -0.0160, -0.0125, -0.0085, "steel", "edge", 0.0008))
add(cyl_y(0.020, -0.0105, 0.0075, -0.0195, -0.016, "steel"))  # selector
for x, z in ((0.022, -0.034), (0.060, -0.028), (0.200, -0.030), (0.236, -0.018), (0.236, -0.038)):
    add(cyl_y(x, z, 0.0032, -0.0175, 0.0175))
add(
    prism(
        [(0.150, -0.040), (0.232, -0.040), (0.226, -0.022), (0.156, -0.022)], -0.0172, 0.0172, "steel", "edge", 0.0008
    )
)
# rear sight, gas tube, handguards
add(
    prism([(0.238, 0.0), (0.300, 0.0), (0.300, 0.016), (0.286, 0.024), (0.246, 0.024), (0.238, 0.018)], -0.0125, 0.0125)
)
add(
    prism(
        [(0.244, 0.0235), (0.292, 0.0235), (0.292, 0.0265), (0.250, 0.0335), (0.244, 0.0335)],
        -0.0075,
        0.0075,
        "steel",
        "edge",
        0.0006,
    )
)
for s in (-1, 1):
    add(box(0.2440, 0.2480, s * 0.0046 - 0.0030, s * 0.0046 + 0.0030, 0.030, 0.0415, "dark", "edge", 0.0005))
add(tube([(0.296, 0.0095), (0.520, 0.0095)], z=0.0265))
add(
    tube(
        [(0.306, 0.0140), (0.312, 0.0172), (0.440, 0.0165), (0.446, 0.0140)],
        "wood",
        "wood_edge",
        z=0.0235,
        sy=1.12,
        n=32,
    )
)
add(
    prism(
        [(0.268, -0.036), (0.300, -0.041), (0.452, -0.036), (0.462, -0.030), (0.462, 0.008), (0.268, 0.008)],
        -0.0225,
        0.0225,
        "wood",
        "wood_edge",
        0.0075,
    )
)
for z in (-0.010, -0.021):
    add(box(0.300, 0.440, -0.0231, 0.0231, z - 0.0014, z + 0.0014, "wood", "wood", 0.0006))
add(box(0.460, 0.474, -0.0215, 0.0215, -0.033, 0.012))
add(box(0.262, 0.272, -0.0205, 0.0205, -0.036, 0.012))
# barrel, gas block, front sight, brake, rod
add(tube([(0.26, 0.0105), (0.50, 0.0098), (0.505, 0.0085), (0.795, 0.0085)]))
add(prism([(0.508, -0.011), (0.552, -0.011), (0.548, 0.012), (0.528, 0.036), (0.508, 0.036)], -0.0100, 0.0100))
add(tube([(0.47, 0.0032), (0.785, 0.0032)], z=-0.0165, bev=0))
add(
    prism(
        [(0.690, -0.0215), (0.732, -0.0215), (0.732, 0.011), (0.722, 0.028), (0.700, 0.028), (0.690, 0.011)],
        -0.0095,
        0.0095,
    )
)
add(tube([(0.7105, 0.0021), (0.7135, 0.0021)], bev=0))
bm = bmesh.new()
bmesh.ops.create_cone(
    bm,
    cap_ends=True,
    segments=10,
    radius1=0.0019,
    radius2=0.0014,
    depth=0.018,
    matrix=Matrix.Translation((0.711, 0, 0.0325)),
)
add(obj("post", bm, "dark", "dark", 0))
for s in (-1, 1):
    add(
        prism(
            [(0.700, 0.024), (0.722, 0.024), (0.720, 0.044), (0.715, 0.049), (0.706, 0.049), (0.702, 0.044)],
            s * 0.0088 - 0.0016,
            s * 0.0088 + 0.0016,
            "steel",
            "edge",
            0.0007,
        )
    )
add(tube([(0.782, 0.0118), (0.785, 0.0128), (0.850, 0.0128), (0.853, 0.0115)], n=28))
for x in (0.800, 0.815, 0.830):
    add(box(x - 0.0035, x + 0.0035, -0.0133, 0.0133, -0.0035, 0.0035, "dark", "dark", 0.0008))
add(tube([(0.8528, 0.0072), (0.8536, 0.0072)], "dark", "dark", bev=0))
# curved magazine with ribs
pts = []
N = 9
for k in range(N + 1):
    a = k / N
    ang = a * 0.62
    cx, cz = 0.187 + 0.300 * (1 - math.cos(ang)), -0.040 - 0.300 * math.sin(ang)
    pts.append((cx, cz, ang))


def magp(w0, w1, yw, mat, edge, bev):
    A = [(x - w0 * math.cos(t), z - w0 * math.sin(t)) for x, z, t in pts]
    B = [(x + w1 * math.cos(t), z + w1 * math.sin(t)) for x, z, t in pts]
    return prism(A + B[::-1], -yw, yw, mat, edge, bev, "mag")


add(magp(0.032, 0.030, 0.0118, "steel", "edge", 0.002))
add(magp(0.020, -0.010, 0.0132, "steel", "edge", 0.001))
add(magp(-0.004, 0.016, 0.0132, "steel", "edge", 0.001))
x, z, t = pts[-1]
cs, sn = math.cos(t), math.sin(t)
add(
    prism(
        [
            (x + a * cs + b * sn, z + a * sn - b * cs)
            for a, b in ((-0.0345, -0.003), (0.0325, -0.003), (0.0325, 0.006), (-0.0345, 0.006))
        ],
        -0.0140,
        0.0140,
    )
)
# trigger, guard, grip, stock
add(
    prism(
        [
            (0.062, -0.046),
            (0.128, -0.046),
            (0.128, -0.049),
            (0.120, -0.077),
            (0.114, -0.081),
            (0.072, -0.081),
            (0.064, -0.076),
            (0.060, -0.050),
            (0.063, -0.050),
            (0.067, -0.074),
            (0.074, -0.078),
            (0.112, -0.078),
            (0.117, -0.074),
            (0.124, -0.049),
        ],
        -0.0055,
        0.0055,
        "steel",
        "edge",
        0.0006,
    )
)
add(
    prism(
        [(0.088, -0.046), (0.097, -0.046), (0.094, -0.060), (0.099, -0.071), (0.095, -0.072), (0.088, -0.060)],
        -0.0035,
        0.0035,
        "edge",
        "edge",
        0.0006,
    )
)
add(
    prism(
        [
            (0.020, -0.046),
            (0.060, -0.046),
            (0.056, -0.066),
            (0.036, -0.140),
            (0.030, -0.147),
            (-0.002, -0.140),
            (-0.004, -0.132),
            (0.014, -0.070),
        ],
        -0.0140,
        0.0140,
        "grip",
        "grip",
        0.006,
    )
)
add(
    prism(
        [
            (0.0, -0.002),
            (-0.04, -0.006),
            (-0.26, -0.018),
            (-0.262, -0.130),
            (-0.245, -0.132),
            (-0.070, -0.058),
            (-0.02, -0.044),
            (0.0, -0.044),
        ],
        -0.0165,
        0.0165,
        "wood",
        "wood_edge",
        0.006,
    )
)
add(prism([(-0.258, -0.016), (-0.268, -0.018), (-0.270, -0.130), (-0.258, -0.133)], -0.0172, 0.0172))
add(box(-0.020, 0.004, -0.0150, 0.0150, -0.040, 0.0))
gun = list(G)
# moving bolt handle on the right
bolt = [
    box(0.150, 0.166, -0.0215, -0.0165, 0.0005, 0.0095, "edge", "edge", 0.001),
    tube([(-0.0045, 0.0052), (0.0045, 0.0052)], "steel", "edge", n=14, bev=0.001),
]
bolt[1].rotation_euler = (0, 0, math.pi / 2)
bolt[1].location = (0.158, -0.028, 0.005)
bolt[1].scale = (2.4, 1, 1)


# ---- hands: capsules melted together
def limb(caps, name, mat, vox=0.0026, sm=7, ratio=0.26):
    bm = bmesh.new()
    for a, b, r0, r1 in caps:
        a, b = V(a), V(b)
        d = b - a
        L = max(d.length, 1e-5)
        q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        n = 14
        for c, r in ((a, r0), (b, r1)):
            bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=9, radius=r, matrix=Matrix.Translation(c))
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=n, radius1=r0, radius2=r1, depth=L, matrix=Matrix.Translation((a + b) / 2) @ q
        )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(bpy.data.materials[mat])
    me.materials.append(bpy.data.materials["pad"])
    m = o.modifiers.new("r", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = vox
    m.use_smooth_shade = True
    s = o.modifiers.new("s", "SMOOTH")
    s.iterations = sm
    s.factor = 0.5
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = ratio
    return o


H = []
# left hand under the front handguard
L = [
    ((0.350, 0.006, -0.056), (0.404, 0.004, -0.054), 0.0165, 0.0150),
    ((0.345, 0.018, -0.052), (0.395, 0.018, -0.050), 0.0150, 0.0135),
    ((0.342, -0.006, -0.056), (0.402, -0.008, -0.054), 0.0140, 0.0130),
    ((0.330, 0.022, -0.060), (0.352, 0.010, -0.056), 0.0200, 0.0170),
]
for k, x in enumerate((0.345, 0.3665, 0.388, 0.4085)):
    q = (0, 0.002, 0.0015, -0.003)[k]
    L += [
        ((x, -0.012, -0.053), (x + 0.002, -0.0305, -0.043), 0.0098, 0.0096),
        ((x + 0.002, -0.0305, -0.043), (x + 0.003, -0.0345, -0.022), 0.0096, 0.0088),
        ((x + 0.003, -0.0345, -0.022), (x + 0.003, -0.0300, -0.002 + q), 0.0088, 0.0078),
    ]
L += [
    ((0.338, 0.026, -0.052), (0.358, 0.0350, -0.032), 0.0125, 0.0110),
    ((0.358, 0.0350, -0.032), (0.386, 0.0350, -0.013), 0.0108, 0.0098),
    ((0.386, 0.0350, -0.013), (0.412, 0.0315, -0.001), 0.0098, 0.0084),
]
L += [((0.336, 0.022, -0.060), (0.300, 0.040, -0.082), 0.0205, 0.0235)]
H.append(limb(L, "left", "glove"))
for k, x in enumerate((0.352, 0.374, 0.396)):
    pass
H.append(limb([((0.312, 0.034, -0.074), (0.292, 0.044, -0.088), 0.0275, 0.0290)], "cuffL", "pad", 0.003, 4))


def sleeve(a, b, r0, r1, name):
    a, b = V(a), V(b)
    C = []
    n = 9
    for k in range(n):
        f = k / (n - 1)
        g = min(1, f + 1 / (n - 1))
        w = 1 + 0.055 * math.sin(k * 2.6) + 0.03 * math.sin(k * 5.1 + 1)
        C.append(
            (
                a.lerp(b, f),
                a.lerp(b, g),
                (r0 + (r1 - r0) * f) * w,
                (r0 + (r1 - r0) * g) * (1 + 0.055 * math.sin((k + 1) * 2.6) + 0.03 * math.sin((k + 1) * 5.1 + 1)),
            )
        )
    return limb(C, name, "sleeve", 0.0042, 3, 0.26)


H.append(sleeve((0.294, 0.043, -0.087), (0.02, 0.190, -0.300), 0.0320, 0.0560, "sleeveL"))
# right hand on the grip
R = [
    ((-0.012, -0.010, -0.066), (-0.026, -0.010, -0.116), 0.0190, 0.0175),
    ((-0.006, -0.018, -0.070), (-0.016, -0.018, -0.112), 0.0150, 0.0145),
]
for k, z in enumerate((-0.076, -0.098, -0.119)):
    s = -0.006 * k
    R += [
        ((-0.004 + s, -0.026, z), (0.036 + s, -0.0265, z + 0.003), 0.0105, 0.0098),
        ((0.036 + s, -0.0265, z + 0.003), (0.062 + s, -0.006, z + 0.004), 0.0098, 0.0092),
        ((0.062 + s, -0.006, z + 0.004), (0.050 + s, 0.0195, z + 0.002), 0.0092, 0.0086),
        ((0.050 + s, 0.0195, z + 0.002), (0.026 + s, 0.0225, z), 0.0086, 0.0076),
    ]
R += [
    ((0.000, -0.024, -0.056), (0.044, -0.0245, -0.054), 0.0100, 0.0092),
    ((0.044, -0.0245, -0.054), (0.078, -0.0170, -0.058), 0.0092, 0.0080),
    ((0.078, -0.0170, -0.058), (0.098, -0.004, -0.063), 0.0080, 0.0070),
]
R += [
    ((-0.018, 0.004, -0.054), (0.004, 0.0215, -0.052), 0.0130, 0.0112),
    ((0.004, 0.0215, -0.052), (0.034, 0.0245, -0.055), 0.0108, 0.0096),
    ((0.034, 0.0245, -0.055), (0.056, 0.0225, -0.060), 0.0096, 0.0082),
    ((-0.022, -0.008, -0.095), (-0.058, -0.014, -0.112), 0.0215, 0.0235),
]
H.append(limb(R, "right", "glove"))
H.append(limb([((-0.050, -0.013, -0.108), (-0.072, -0.018, -0.119), 0.0275, 0.0290)], "cuffR", "pad", 0.003, 4))
H.append(sleeve((-0.070, -0.018, -0.118), (-0.36, -0.130, -0.270), 0.0320, 0.0560, "sleeveR"))
shell = [
    tube(
        [
            (0, 0.0050),
            (0.0015, 0.0056),
            (0.003, 0.0044),
            (0.005, 0.0056),
            (0.030, 0.0052),
            (0.034, 0.0036),
            (0.039, 0.0035),
        ],
        "brass",
        "brass",
        n=14,
        bev=0,
    )
]
# ---- write for Unreal
dg = bpy.context.evaluated_depsgraph_get()
s2 = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def export(name, objs, off=(0, 0, 0)):
    dg.update()
    PP = []
    NN = []
    CC = []
    U0 = []
    U1 = []
    tot = 0
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        vi = np.empty(n * 3, "i4")
        me.loop_triangles.foreach_get("vertices", vi)
        no = np.empty(n * 9, "f4")
        me.loop_triangles.foreach_get("split_normals", no)
        mi = np.empty(n, "i4")
        me.loop_triangles.foreach_get("material_index", mi)
        co = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", co)
        M = np.array(o.matrix_world)
        p = co.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3] - np.array(off)
        nn = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
        nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        mats = [m.name for m in me.materials]
        c = np.array([MAT[m][0] for m in mats])
        rm = np.array([MAT[m][1:] for m in mats])
        wood = np.array(
            [1.0 if m.startswith("wood") else 0.5 if m in ("glove", "sleeve", "pad") else 0.0 for m in mats]
        )
        mi3 = np.repeat(mi, 3)
        PP.append(p)
        NN.append(nn)
        CC.append(np.c_[s2(c[mi3]), wood[mi3]])
        U0.append(np.c_[rm[mi3][:, 0], 1 - rm[mi3][:, 1]])
        t = p.reshape(-1, 3, 3)
        fn = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
        ax = np.repeat(fn.argmax(1), 3)
        uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
        U1.append(uv)
        tot += n
        e.to_mesh_clear()
    P = np.concatenate(PP)
    I = np.arange(len(P)).reshape(-1, 3)
    m = jtm.mesh(P, np.concatenate(NN), np.concatenate(U0), np.concatenate(U1), np.concatenate(CC), I, 0)
    jtm.save(paths.GUN + f"SM_{name}.jtm", ["gun"], [m], reduce=[], screens=[1], collision="none", nanite={})
    print("EXPORT", name, tot, "tris")


export("Gun", gun)
export("GunHands", H)
export("GunBolt", bolt)
export("GunShell", shell)
bpy.ops.wm.save_as_mainfile(filepath=paths.ART + "Rifle.blend", compress=True)
