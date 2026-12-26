#!/bin/bash
# ужин с настоящей камерой: кадры 200-466 в 4 потока, склейка с началом ролика
ONLY=$1; S=/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad; cd $S/code; mkdir -p ../v9/K; mkdir -p ../v9/K/a
for p in 0 1 2 3; do N=2 T_END=227 SHY=0 Z1=352 I0=275 DEP=../dep/v2.npy F=$(for i in $(seq $((200+p)) 4 466); do [ -f ../v9/K/a/0$i.png ] || echo $i; done | paste -sd,) OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice python3 takt12_film.py ../nyb/OF ../nyb/TD ../nyb/CK8 ../v9/v2.mp4 ../v9/K/p$p.mp4 > ../v9/K/p$p.log 2>&1 & done; wait
cd ../v9; mkdir -p K/a; for f in K/p?_*.png; do n=${f##*_}; mv $f K/a/$n; done
ffmpeg -y -v error -i j2.mp4 -framerate 24 -start_number 200 -i K/a/%04d.png -filter_complex "[0:v]trim=end_frame=200,setpts=PTS-STARTPTS,format=yuv420p,fps=24[a];[1:v]scale=out_color_matrix=bt601:out_range=tv,format=yuv420p,fps=24[b];[a][b]concat=n=2:v=1[v]" -map "[v]" -map 0:a -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a copy -movflags +faststart n2.mp4; ls K/a | wc -l; ffprobe -v error -show_entries stream=nb_frames,duration -of csv n2.mp4
