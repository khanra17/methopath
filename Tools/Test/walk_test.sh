#!/bin/bash
# walk_test.sh <temple|home>
# Walks a fixed route through the map without graphics and lists every place where the visitor gets stuck.
source "$(dirname "$0")/../env.sh"; set -e
MAP=${1:?temple or home}; OPTION=$(map_option "$MAP"); ROUTE=$([ "$MAP" = home ] && echo home_lanes || echo temple).txt
OUT="$PROJECT/Saved/Tests"; mkdir -p "$OUT"; rm -f "$OUT/$ROUTE"
game_window "$OUT/walk_$MAP.log" -nullrhi -nosound $OPTION -TempleWalk="$(cygpath -m "$PROJECT/Tools/Test/Routes/$ROUTE")" || true
[ -e "$OUT/$ROUTE" ] || { echo "The walk did not finish, see $OUT/walk_$MAP.log"; exit 1; }
echo "$MAP: $(grep -c '^ok' "$OUT/$ROUTE") goals reached, $(grep -c '^STUCK' "$OUT/$ROUTE" || true) times stuck"
! grep -A2 '^STUCK' "$OUT/$ROUTE"
