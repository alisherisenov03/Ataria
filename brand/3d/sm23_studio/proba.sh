#!/bin/bash
# пробные кадры ужина: proba.sh "к1,к2 к3,к4 ..." COLS
cd /tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/code; rm -rf ../v9/q/w; mkdir -p ../v9/q/w; n=0
for f in $1; do n=$((n+1)); N=2 T_END=227 SHY=0 Z1=352 I0=275 DEP=../dep/v2.npy F=$f OMP_NUM_THREADS=1 timeout 115 python3 takt12_film.py ../nyb/OF ../nyb/TD ../nyb/CK8 ../v9/v2.mp4 ../v9/q/w/x$n.mp4 2>&1 | grep -E -A3 "Error|по кадрам" & done; wait
cd ../v9/q; for f in w/x*_*.png; do mv $f w/${f##*_}; done; ffmpeg -y -v error -pattern_type glob -i "w/*.png" -vf "scale=${3:-400}:-1,tile=$2" -frames:v 1 u.jpg
