"""Writes the colours of the Blender materials as plain numbers for Unreal. Runs without Blender: the parts of Blender it touches are replaced by stand-ins."""

import json, os, sys, types
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

for name in ("bpy", "bmesh", "mathutils"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["mathutils"].Matrix = sys.modules["mathutils"].Vector = object
import mats

O = {}


def paint(name, c, c2=None, stain=0.35, dust=None, rough=0.8, bump=0.25, streak=0.0, scale=1.0, world=True):
    O[name] = dict(
        t="paint",
        a=mats.lin(c)[:3],
        b=mats.lin(c2 or tuple(x * 0.62 for x in c))[:3],
        stain=stain,
        dust=mats.lin(dust)[:3] if dust else None,
        rough=rough,
        bump=bump,
        streak=streak,
    )


def simple(name, c, rough=0.5, metal=0.0, coat=0.0, spec=0.5, var=0.12):
    O[name] = dict(t="simple", a=mats.lin(c)[:3], rough=rough, metal=metal, coat=coat)


def leafmat(name, cols, trans=0.45, rough=0.45, hz=True):
    O[name] = dict(t="leaf", ramp=[[p, *mats.lin(c)[:3]] for p, c in sorted(cols)], trans=trans, rough=rough, vary=hz)


def glow(name, c, power):
    O[name] = dict(t="simple", a=mats.lin(c)[:3], rough=0.4, metal=0, coat=0, glow=power)


def bark(name, c, c2, sc=1.0, hz=False, moss=None):
    O[name] = dict(t="bark", a=mats.lin(c)[:3], b=mats.lin(c2)[:3], sc=sc, moss=mats.lin(moss)[:3] if moss else None)


class Any:
    def __getattr__(s, k):
        return Any()

    def __call__(s, *a, **k):
        return Any()

    def __getitem__(s, k):
        return Any()

    def __setitem__(s, k, v):
        pass

    def __iter__(s):
        return iter([Any(), Any(), Any(), Any()])

    def __setattr__(s, k, v):
        pass

    def __len__(s):
        return 4


class NT(Any):
    def __init__(s, name):
        mats.M[name] = Any()


mats.paint, mats.simple, mats.leafmat, mats.bark, mats.NT, mats.glow = paint, simple, leafmat, bark, NT, glow
mats.smoke = lambda: None
mats.M = defaultdict(Any)
mats.build()
import plants

plants.mats_()  # garden plants of the home lanes
O["paver"] = dict(
    t="paint",
    a=mats.lin((190, 166, 136))[:3],
    b=mats.lin((158, 132, 108))[:3],
    stain=0.5,
    dust=mats.lin((204, 184, 150))[:3],
    rough=0.95,
    bump=0.4,
    streak=0,
    vc=1,
)
json.dump(O, open(paths.MATERIALS, "w"), indent=0)
print(len(O), sorted(O))
