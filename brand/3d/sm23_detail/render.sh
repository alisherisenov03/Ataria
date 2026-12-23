#!/bin/bash
# Полный рендер короткими порциями: в долгой сессии Cycles с persistent data корпус со временем становится чёрным.
# bash render.sh PYTHON_С_BPY OUTDIR   (готовые кадры пропускаются, можно перезапускать)
cd "$(dirname "$0")"; export TH=.15 MB=4 DB=1
for a in $(seq 0 20 620); do b=$((a+20)); [ $b -gt 624 ] && b=624; "$1" scene.py anim "$2" $a $b 1 1080 12; done
