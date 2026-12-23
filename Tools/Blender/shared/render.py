"""Takes pictures of a scene: blender -b <file.blend> --python render.py -- <part of a camera name> <out.png> <width> <height> <samples> ..."""

import bpy, os, sys, time

args = sys.argv[sys.argv.index("--") + 1 :]
sc = bpy.context.scene
cycles = bpy.context.preferences.addons["cycles"].preferences
cycles.compute_device_type = "OPTIX"
cycles.get_devices()
for d in cycles.devices:
    d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.denoiser = "OPTIX"
sc.render.image_settings.file_format = "PNG"
for i in range(0, len(args), 5):
    camera, out, width, height, samples = args[i : i + 5]
    started = time.time()
    sc.camera = next(o for o in bpy.data.objects if o.type == "CAMERA" and camera in o.name)
    sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = int(width), int(height), int(samples)
    sc.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", camera, round(time.time() - started, 1), "s", flush=True)
