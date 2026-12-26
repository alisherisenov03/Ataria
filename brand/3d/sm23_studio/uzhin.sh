#!/bin/bash
# ужин с настоящей камерой: кадры 200-466 в 4 потока, склейка с началом ролика
ONLY=$1; S=/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad; cd $S/code; mkdir -p ../v9/K; mkdir -p ../v9/K/a
for p in 0 1 2 3; do N=2 T_END=227 SHY=0 Z1=352 I0=275 DEP=../dep/v2.npy F=$(for i in $(seq $((200+p)) 4 466); do [ -f ../v9/K/a/0$i.png ] || echo $i; done | paste -sd,) OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice python3 takt12_film.py ../nyb/OF ../nyb/TD ../nyb/CK8 ../v9/v2.mp4 ../v9/K/p$p.mp4 > ../v9/K/p$p.log 2>&1 & done; wait
cd ../v9; mkdir -p K/a; for f in K/p?_*.png; do n=${f##*_}; mv $f K/a/$n; done
python3 - <<'P'
import cv2,subprocess
c=cv2.VideoCapture('j2.mp4'); P=subprocess.Popen('ffmpeg -y -v error -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -i j2.mp4 -map 0:v -map 1:a -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a copy -movflags +faststart n2.mp4'.split(),stdin=subprocess.PIPE); import numpy as np
A=[]; q=cv2.VideoCapture('j2.mp4'); q.set(1,202); X=q.read()[1]; Y=cv2.imread('K/a/0202.png'); LU=[np.clip(np.polyval(np.polyfit(X[...,c_].ravel()[::7].astype(float),Y[...,c_].ravel()[::7].astype(float),1),np.arange(256)),0,255).round().astype(np.uint8) for c_ in range(3)]
for i in range(467):
    f=c.read()[1]
    if i<200: L=np.dstack([LU[c_][f[...,c_]] for c_ in range(3)])
    else: L=cv2.imread(f'K/a/{i:04d}.png')
    if i in (198,199,200,201): A.append(L.reshape(-1,3).mean(0).round(2).tolist())
    P.stdin.write(L.tobytes())
P.stdin.close(); P.wait(); print('стык',A)
P
ls K/a | wc -l; ffprobe -v error -show_entries stream=nb_frames,duration -of csv n2.mp4
