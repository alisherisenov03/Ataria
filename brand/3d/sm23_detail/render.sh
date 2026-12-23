#!/bin/bash
# Полный рендер короткими порциями: в долгой сессии Cycles с persistent data корпус со временем становится чёрным.
# bash render.sh PYTHON_С_BPY OUTDIR   (готовые кадры пропускаются, можно перезапускать)
cd "$(dirname "$0")"; export TH=.08 MB=5 DB=1
for a in $(seq 0 20 540); do b=$((a+20)); [ $b -gt 552 ] && b=552; "$1" scene.py anim "$2" $a $b 1 1080 16; done
