#!/bin/bash
# gun_test.sh <temple|home>
# Draws, fires, aims and reloads the rifle and takes a picture of each step. Result: Saved/Tests/gun_<map>
source "$(dirname "$0")/../env.sh"; set -e
MAP=${1:?temple or home}; OPTION=$(map_option "$MAP"); OUT="$PROJECT/Saved/Tests/gun_$MAP"
rm -rf "$OUT"; mkdir -p "$OUT"
game_window "$OUT/log.txt" -windowed -ResX=1600 -ResY=900 -ExecCmds="DisableAllScreenMessages" -TemplePreset=2 $OPTION -TempleGunTest="$(cygpath -m "$OUT")" || true
show_errors "$OUT/log.txt"; echo "$(ls "$OUT"/*.png | wc -l) of 8 pictures in $OUT"
