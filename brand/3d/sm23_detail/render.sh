#!/bin/bash
# Полный рендер короткими порциями: в долгой сессии Cycles с persistent data корпус со временем становится чёрным.
# bash render.sh PYTHON_С_BPY OUTDIR   (готовые кадры пропускаются, можно перезапускать)
cd "$(dirname "$0")"; export TH=.15 MB=4 DB=1; T=$("$1" -c "import timeline;print(timeline.TOTAL)")
for a in $(seq 0 20 $((T-1))); do b=$((a+20)); [ $b -gt $T ] && b=$T
  for f in $(seq $a $((b-1))); do [ -e "$2/$(printf f%04d.png $f)" ] || { "$1" scene.py anim "$2" $a $b 1 1080 12; break; }; done; done
