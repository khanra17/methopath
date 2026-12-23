"""Runs import steps inside the Unreal editor; started by import_art.sh.
TEMPLE_STEPS: the steps, in order. TEMPLE_NAMES: only these meshes (empty: all)."""

import os, sys, traceback, unreal

sys.path.insert(0, os.path.abspath(unreal.Paths.project_dir()) + "/Tools/Import")
steps = os.environ.get("TEMPLE_STEPS", "").split()
names = os.environ.get("TEMPLE_NAMES", "").split()


def run(step):
    import levels, materials

    if step in ("meshes", "home_meshes"):
        folder = levels.EXH if step == "home_meshes" else levels.EXP
        getattr(levels, step)([n for n in names if os.path.exists(f"{folder}{n}.jtm")] or None)
    elif step == "gun":
        import gun_assets

        gun_assets.gun()
    else:
        getattr(levels if step in ("level", "home_level") else materials, step)()


try:
    for step in steps:
        unreal.log("TEMPLE STEP " + step)
        run(step)
    unreal.log("TEMPLE ALL OK " + " ".join(steps))
except Exception:
    unreal.log_error("TEMPLE FAILED " + traceback.format_exc())
