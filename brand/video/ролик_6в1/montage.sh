#!/bin/bash
# Монтаж ролика «6 в 1»: единая цветокоррекция, плавные переходы (растворение 0.4 с), финальная карточка.
set -e
C="$1"; OUT="$2"; END="$3"     # папка с c1..c6.mp4, выходной файл, картинка финальной карточки
D=4; X=0.4
GRADE="eq=contrast=1.05:saturation=1.06,colorbalance=rs=.03:gs=-.01:bs=-.02,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p,setsar=1"
IN=(); F=""
for i in 1 2 3 4 5 6; do IN+=(-i "$C/c$i.mp4"); F+="[$((i-1)):v]trim=0:$D,setpts=PTS-STARTPTS,$GRADE[v$i];"; done
IN+=(-loop 1 -t 3 -i "$END"); F+="[6:v]scale=1080:1920,fps=30,format=yuv420p,setsar=1,fade=t=in:st=0:d=0.5[v7];"
prev=v1; off=0
for i in 2 3 4 5 6 7; do off=$(python3 -c "print(round($off+$D-$X,2))"); F+="[$prev][v$i]xfade=transition=fade:duration=$X:offset=$off[x$i];"; prev=x$i; done
ffmpeg -y -loglevel error "${IN[@]}" -filter_complex "${F%;}" -map "[$prev]" -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT"
