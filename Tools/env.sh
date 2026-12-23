# Paths shared by all scripts in Tools. Each one can be overridden by setting it before running a script.
PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPROJECT="$(cygpath -w "$PROJECT/JiratTemple.uproject")"

# first of the given files or folders that exists
first_existing() { local f; for f in "$@"; do [ -e "$f" ] && { echo "$f"; return; }; done; echo "$1"; }

: "${UE_ROOT:=$(first_existing "$HOME/Epic Games/UE_5.9" "/c/Program Files/Epic Games/UE_5.9")}"
: "${BLENDER:=$(first_existing "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe")}"
: "${PYTHON:=$PROJECT/Tools/.venv/Scripts/python.exe}"
UE_EDITOR="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor.exe"
UE_COMMANDLET="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
GAME="$PROJECT/Builds/PC/Windows/JiratTemple.exe"

# need <file> <what it is>: stop with a clear message if something is not installed
need() { [ -e "$1" ] || { echo "Not found: $2 ($1). See README.md, section \"What you need\"."; exit 1; }; }

# game_window <log file> <options...>: start the game from the editor files (no packaging needed)
game_window() {
	local log="$1"; shift; need "$UE_EDITOR" "Unreal Engine 5.9"
	MSYS_NO_PATHCONV=1 "$UE_EDITOR" "$UPROJECT" -game -nosplash -unattended -abslog="$(cygpath -w "$log")" "$@" < /dev/null > /dev/null 2>&1
}

# map_option <temple|home>
map_option() { case "$1" in temple) ;; home) echo "-TempleMap=HomeLanes";; *) echo "Unknown map \"$1\": use temple or home" >&2; return 1;; esac; }

# print the problems found in an Unreal log
show_errors() { grep -E "Failed to compile|error:|Fatal|LogTemp: (Error|Warning)|Ensure|Assertion" "$1" | grep -v UnifiedErrorTest | cut -c1-240 | sort -u | head -20; }
