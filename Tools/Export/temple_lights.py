"""Lamps and incense smoke for the temple level (added to layout.json; plain numbers, no Blender needed)."""

import json, os, sys, types, numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

[sys.modules.setdefault(k, types.ModuleType(k)) for k in ("bpy", "bmesh", "mathutils")]
sys.modules["mathutils"].Matrix = sys.modules["mathutils"].Vector = object
from terrain import n_world, PLC, U, V, zg

L = json.load(open(paths.TEMPLE + "layout.json"))
T = (
    [["Hall bulb", (2.2, 18.6, 4.1), 9.0, 900.0]]
    + [["Sanctum lamp", (*n_world(np.array([[3.55, 7.6]]))[0], 3.9), 2.6, 520.0]]
    + [
        [f"Hall lights {i+1}", (*n_world(np.array([[x, y]]))[0], 3.0), 3.4, 620.0]
        for i, (x, y) in enumerate(((0.4, -7.2), (4.7, -7.2), (0.4, -3.1), (4.7, -3.1), (-2.6, 0.8)))
    ]
)
L["lights"] = [[a, [float(v) for v in p], i, r] for a, p, i, r in T]
q = PLC - 6.95 * U + 2.4 * V
L["smoke"] = [float(q[0] * 100), float(-q[1] * 100), float((zg(*q) + 0.80 + 1.2) * 100)]
json.dump(L, open(paths.TEMPLE + "layout.json", "w"))
print(L["lights"], L["smoke"])
