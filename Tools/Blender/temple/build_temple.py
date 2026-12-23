"""Builds the temple scene from nothing: blender -b --factory-startup --python build_temple.py [-- <other output file>]"""

import bpy, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else paths.ART + "Village_Temple.blend"
T0 = time.time()


def log(*a):
    print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Village Temple"
import mats

mats.build()
log("materials")

root = sc.collection
import terrain, temple_red, temple_new, vehicles, props, veg, light

for m in (terrain, temple_red, temple_new, vehicles, props):
    m.build(root)
    log(m.__name__)
veg.build(root)
log("veg")
light.build(root)
log("light")
# hide instanced sources
lc = bpy.context.view_layer.layer_collection.children.get("_Library (instanced sources)")
lc.exclude = True
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type == "VIEW_3D":
            s = a.spaces.active
            s.clip_end = 500
            s.clip_start = 0.05
            s.shading.color_type = "MATERIAL"
            s.shading.show_cavity = True
            s.shading.show_shadows = True
            s.region_3d.view_perspective = "CAMERA"
            s.overlay.show_floor = False
            s.overlay.show_axis_x = False
            s.overlay.show_axis_y = False
v = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
u = sum(len(m.polygons) for m in bpy.data.meshes)
log("objects", len(bpy.data.objects), "polys(instanced)", v, "unique", u)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log("saved", os.path.getsize(OUT) / 1e6, "MB")
