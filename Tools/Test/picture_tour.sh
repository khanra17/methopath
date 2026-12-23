#!/bin/bash
# picture_tour.sh <temple|home> [preset 0-4, or all] [name of the result folder] [extra options]
# Takes a picture of every place and measures the frame rate. Result: Saved/Tests/<name>
# Extra options: -TempleViews=3 (only the first places), -TempleMenu (also the menu pages), -TempleTouch (phone controls)
source "$(dirname "$0")/../env.sh"; set -e
MAP=${1:?temple or home}; PRESET=${2:-2}; NAME=${3:-tour_$MAP}; shift $(($# < 3 ? $# : 3))
OUT="$PROJECT/Saved/Tests/$NAME"; OPTION=$(map_option "$MAP"); [ "$PRESET" = all ] || OPTION="$OPTION -TemplePreset=$PRESET"
rm -rf "$OUT"; mkdir -p "$OUT"
game_window "$OUT/log.txt" -windowed -ResX=1280 -ResY=800 -NoLoadingScreen -NoVSync -ExecCmds="DisableAllScreenMessages" -TempleShots="$(cygpath -m "$OUT")" $OPTION "$@" || true
cat "$OUT/timings.csv"; show_errors "$OUT/log.txt"; echo "Pictures: $OUT"
