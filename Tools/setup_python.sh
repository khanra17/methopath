#!/bin/bash
# setup_python.sh: makes Tools/.venv with the Python packages the art scripts need. Only needed once.
source "$(dirname "$0")/env.sh"; set -e
VENV="$(cygpath -m "$PROJECT/Tools/.venv")"; LIST="$(cygpath -m "$PROJECT/Tools/requirements.txt")"
if command -v uv > /dev/null; then uv venv --python 3.12 "$VENV"; uv pip install --python "$VENV/Scripts/python.exe" -r "$LIST"
else python -m venv "$VENV"; "$VENV/Scripts/python.exe" -m pip install -r "$LIST"; fi
