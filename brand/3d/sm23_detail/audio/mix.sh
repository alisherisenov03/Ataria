#!/bin/bash
# Музыка под ролик: вступление ритма (ДРОП, с) попадает на разбор комбайна (14,0 с), громкость −14 LUFS.
# bash mix.sh ТРЕК ДРОП ДЛИНА_РОЛИКА ВЫХОД.wav
ss=$(echo "$2-14.0"|bc -l); P=""; case $ss in -*) P="adelay=$(echo "(14.0-$2)*1000/1"|bc):all=1,"; ss=0;; esac; o=$(echo "$3-2.4"|bc -l); F="${P}afade=t=in:d=0.5,afade=t=out:st=$o:d=2.4"
M=$(ffmpeg -hide_banner -ss $ss -i "$1" -t $3 -af "$F,loudnorm=I=-14:TP=-1.2:LRA=12:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
g(){ echo "$M" | grep "\"$1\"" | grep -oE '[-0-9.]+' | tail -1; }
ffmpeg -y -v error -ss $ss -i "$1" -t $3 -af "$F,loudnorm=I=-14:TP=-1.2:LRA=12:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true" -ar 48000 "$4"
