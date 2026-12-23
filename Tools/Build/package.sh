#!/bin/bash
# package.sh <windows|android> [extra options for Unreal's BuildCookRun]: makes the finished game in Builds/PC or Builds/Android.
source "$(dirname "$0")/../env.sh"; need "$UE_ROOT" "Unreal Engine 5.9"; set -o pipefail
unset NoDefaultCurrentDirectoryInExePath   # Gradle starts "gradlew.bat" from the current folder
case "${1:?windows or android}" in
	windows) OPTIONS="-platform=Win64 -prereqs"; OUT="$PROJECT/Builds/PC";;
	android)
		OPTIONS="-platform=Android -cookflavor=ASTC"; OUT="$PROJECT/Builds/Android"
		: "${ANDROID_HOME:=$LOCALAPPDATA\\Android\\Sdk}" "${NDKROOT:=$ANDROID_HOME\\ndk\\27.2.12479018}"
		need "$(cygpath "$NDKROOT")" "Android NDK 27.2.12479018"; export ANDROID_HOME NDKROOT NDK_ROOT="$NDKROOT";;
	*) echo "Use windows or android"; exit 1;;
esac
PLATFORM=$1; shift; LOG="$PROJECT/Saved/Logs/package_$PLATFORM.log"; mkdir -p "$(dirname "$LOG")" "$OUT"
echo "Packaging for $PLATFORM. Full log: $LOG"
"$UE_ROOT/Engine/Build/BatchFiles/RunUAT.bat" BuildCookRun -project="$UPROJECT" -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -package \
	-archive -archivedirectory="$(cygpath -w "$OUT")" -nodebuginfo -utf8output -unattended -nop4 -map=JiratTemple+HomeLanes $OPTIONS "$@" > "$LOG" 2>&1 < /dev/null; CODE=$?
grep -E "BUILD (SUCCESSFUL|FAILED)|rror:|ERROR|AutomationTool exiting" "$LOG" | cut -c1-240 | tail -20
# Unreal also leaves its own install scripts, a file server app and debug symbols; only the app is kept
[ $PLATFORM = android ] && rm -rf "$OUT"/AFS_*.apk "$OUT"/{Install,Uninstall,SymbolizeCrashDump}_*.bat "$OUT"/*_Symbols_v1
exit $CODE
