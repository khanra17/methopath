#!/bin/bash
# rebuild_art.sh <stages...|all>: makes the art again from the scripts. Results: Art/*.blend and Intermediate/Art.
# Stages, in the order they depend on each other:
#   textures       surface, sand, bark, smoke, sky and wall patterns
#   trees          leaf sprigs, grown trees and their meshes
#   materials      table with the colours of the Blender materials
#   temple         Art/Village_Temple.blend (needs trees)
#   home           Art/Home_Locality.blend (borrows plants from the temple file)
#   gun            Art/Rifle.blend, its meshes and sounds
#   export_temple  meshes and baked shade of the temple
#   export_home    meshes and baked shade of the home lanes
# Afterwards import_art.sh brings the result into Unreal.
source "$(dirname "$0")/env.sh"; set -e
need "$BLENDER" "Blender 5.3"; need "$PYTHON" "Python packages, run Tools/setup_python.sh"
export PYTHON="$(cygpath -m "$PYTHON")"
TOOLS="$(cygpath -m "$PROJECT/Tools")"; ART="$(cygpath -m "$PROJECT/Art")"; WORK="$(cygpath -m "$PROJECT/Intermediate/Art")"
mkdir -p "$WORK/Logs"; shopt -s nullglob extglob

# py <script> <arguments...>
py() { local s="$1"; shift; "$PYTHON" "$TOOLS/$s" "$@"; }
# blend <log name> <.blend file, or - for an empty scene> <script> <arguments...>
blend() {
	local log="$WORK/Logs/$1.log" file="$2" script="$3"; shift 3
	[ "$file" = - ] && file=--factory-startup || need "$file" "$file (run the stage that builds it first)"
	"$BLENDER" -b "$file" --python-exit-code 1 --python "$TOOLS/$script" -- "$@" > "$log" 2>&1 < /dev/null || { echo "Failed, see $log"; tail -20 "$log"; exit 1; }
}

textures() { py Export/textures.py; py Export/wall_patterns.py; }
trees() {
	blend sprigs - Export/render_sprigs.py obovate lance broad; py Export/sprig_textures.py
	py Export/grow_trees.py; py Export/export_trees.py near right banyan lean round shrub bush bgA bgB bgC teakA teakB
}
materials() { py Export/material_table.py; }
temple() { blend build_temple - Blender/temple/build_temple.py "$ART/Village_Temple.blend"; }
home() { need "$ART/Village_Temple.blend" "the temple scene (stage temple)"; blend build_home - Blender/home/build_home.py "$ART/Home_Locality.blend"; }
gun() { blend gun - Blender/gun/gun.py; py Blender/gun/sounds.py; }
export_temple() {
	local part; for part in layout ground red new yard hall props wood; do echo "  $part"; blend "temple_$part" "$ART/Village_Temple.blend" Export/export_temple.py $part; done
	py Export/temple_lights.py
	(cd "$WORK/Temple"; "$PYTHON" "$TOOLS/Export/orient.py" SM_{Hall,Kerbs_Posts,NewTemple,NewTemple_Interior,RedTemple,RedTemple_Platform,Road,Village_Houses,Yard_Props,Boundary_Walls,Hall_Bulbs,Hall_Roof,Brick_Paths}.jtm) > "$WORK/Logs/temple_orient.log"
	py Export/scatter.py temple
}
export_home() {
	local part; for part in "layout ground lanes plants poles" "L01 L02 L03 L04 L05" "L06 L07 L08 L09 L10"; do echo "  $part"; blend "home_${part%% *}" "$ART/Home_Locality.blend" Export/export_home.py $part; done
	(cd "$WORK/Home"; "$PYTHON" "$TOOLS/Export/orient.py" SM_H_*.jtm) > "$WORK/Logs/home_orient.log"
	py Export/scatter.py home
}

ALL="textures trees materials temple home gun export_temple export_home"
[ $# -gt 0 ] || { sed -n '2,13p' "$0"; exit 1; }
[ "$1" = all ] && set -- $ALL
for stage in "$@"; do case " $ALL " in *" $stage "*) ;; *) echo "Unknown stage: $stage"; exit 1;; esac; done
for stage in "$@"; do echo "== $stage"; t=$SECONDS; $stage; echo "== $stage done in $((SECONDS - t)) s"; done
