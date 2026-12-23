#!/bin/bash
# editor.sh: compiles the C++ code for the Unreal editor. Close the editor first.
source "$(dirname "$0")/../env.sh"; need "$UE_ROOT" "Unreal Engine 5.9"
"$UE_ROOT/Engine/Build/BatchFiles/Build.bat" JiratTempleEditor Win64 Development -Project="$UPROJECT" -WaitMutex
