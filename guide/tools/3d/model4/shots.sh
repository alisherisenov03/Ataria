#!/bin/sh
# sh shots.sh <python with bpy> <model.glb> <out folder> shot...   renders one after another
P=$1; M=$2; O=$3; shift 3; D=$(cd "$(dirname "$0")" && pwd)
for s in "$@"; do "$P" "$D/render.py" "$M" "$O/$s.png" "$s" 880 36 >"$O/$s.log" 2>&1; echo "$s $?"; done
