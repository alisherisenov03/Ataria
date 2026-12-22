#!/bin/sh
# Builds guide/3d/viewer.js. Packages go to a temp folder (or the folder given as the first argument).
# Model: guide/3d/ataria-sm23.glb -> fix-normals.mjs -> gltf-transform optimize --compress meshopt --texture-compress webp --texture-size 1024
#   --join false --flatten false --palette false --instance false --simplify false -> guide/3d/sm23.glb (bump ?v= in viewer.mjs after a change).
set -e
D=$(cd "$(dirname "$0")" && pwd); W=${1:-$(mktemp -d)}; cd "$W"
[ -d node_modules/three ] && [ -d node_modules/esbuild ] || { [ -f package.json ] || npm init -y >/dev/null; npm i three@0.170.0 esbuild@0.24.0 --no-audit --no-fund; }
NODE_PATH="$W/node_modules" npx esbuild "$D/viewer.mjs" --bundle --minify --format=esm --target=es2020 --outfile="$D/../../../3d/viewer.js"
