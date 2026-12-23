"""Folders used by all art scripts. Importing this also makes the modules in Blender and Export importable."""

import os, sys

TOOLS = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
PROJECT = os.path.dirname(TOOLS)
ART = PROJECT + "/Art/"  # the Blender files
WORK = PROJECT + "/Intermediate/Art/"  # everything in here can be made again with rebuild_art.sh
TREES = WORK + "Trees/"
TEXTURES = WORK + "Textures/"
TEMPLE = WORK + "Temple/"
HOME = WORK + "Home/"
GUN = WORK + "Gun/"
MATERIALS = WORK + "materials.json"  # colours of the Blender materials, for Unreal
HOME_MATERIALS = WORK + "home_materials.json"

for folder in (ART, TREES, TEXTURES, TEMPLE, HOME, GUN):
    os.makedirs(folder, exist_ok=True)
for folder in ("Blender/shared", "Blender/temple", "Blender/home", "Export"):
    sys.path.append(f"{TOOLS}/{folder}")
