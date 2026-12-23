#!/bin/bash
# import_art.sh <temple|home|gun|"steps..."> [mesh names...]: brings Intermediate/Art into the Unreal project.
# Overwrites the assets in Content/Temple. Close the Unreal editor first and make a copy of Content.
# Single steps, in order:
#   temple  textures collection surface ground props bark leaves sky smoke instances meshes level
#   home    home_textures home_wall home_pattern home_water home_instances home_meshes home_level
source "$(dirname "$0")/env.sh"; need "$UE_COMMANDLET" "Unreal Engine 5.9"
case "${1:?temple, home, gun or a list of steps}" in
	temple) STEPS="textures collection surface ground props bark leaves sky smoke instances meshes level";;
	home) STEPS="home_textures home_wall home_pattern home_water home_instances home_meshes home_level";;
	*) STEPS="$1";;
esac
shift; export TEMPLE_STEPS="$STEPS" TEMPLE_NAMES="$*"
LOG="$PROJECT/Saved/Logs/import_art.log"; mkdir -p "$(dirname "$LOG")"
MSYS_NO_PATHCONV=1 "$UE_COMMANDLET" "$UPROJECT" -run=pythonscript -AllowCommandletRendering -script="$(cygpath -m "$PROJECT/Tools/Import/run_steps.py")" -unattended -nosplash -nopause -NoLiveCoding -stdout -AllowStdOutLogVerbosity > "$LOG" 2>&1 < /dev/null || true
grep -E "TEMPLE|LogPython: Error|rror: \[SM" "$LOG" | sed 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-260 | tail -40; show_errors "$LOG"
grep -q "TEMPLE ALL OK" "$LOG" || { echo "Import failed, see $LOG"; exit 1; }
