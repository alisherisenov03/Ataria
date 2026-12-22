#!/bin/sh
# Model for the viewer: sh build.sh <python with bpy> <folder with @gltf-transform/cli in node_modules>  -> guide/3d/sm23-v2.glb (then bump ?v= in viewer.mjs)
set -e
D=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); "$1" "$D/export_web.py" "$W/m.glb" >"$W/log" 2>&1 || { tail -20 "$W/log"; exit 1; }
cd "$2"; G="npx gltf-transform"
$G webp "$W/m.glb" "$W/a.glb" >/dev/null 2>&1; $G resize "$W/a.glb" "$W/b.glb" --width 1024 --height 1024 >/dev/null 2>&1; $G prune "$W/b.glb" "$W/c.glb" --keep-attributes false >/dev/null; $G weld "$W/c.glb" "$W/d.glb" >/dev/null
$G meshopt "$W/d.glb" "$D/../../../3d/sm23-v2.glb" --level medium --quantize-normal 12 --quantize-position 14 >/dev/null; ls -la "$D/../../../3d/sm23-v2.glb"
