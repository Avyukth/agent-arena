#!/bin/zsh
# look.sh <organ> — build then LOOK: renders the anterior / three-quarter / lateral / posterior
# views plus a deliberately tiny one into .renders/ (BUILD-NOTES 12.11's mandatory vision loop).
set -e
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
ORGAN=$1
"$BLENDER" --background --python "$ROOT/tools/blender/look.py" -- \
  "$ROOT/assets/organs/$ORGAN.glb" "$ROOT/.renders" "${2:-900}" 2>&1 | grep -E '\[look\]'
