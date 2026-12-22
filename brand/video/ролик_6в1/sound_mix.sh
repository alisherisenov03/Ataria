#!/bin/bash
# Звук ролика «6 в 1» v2: без голоса. Музыка — главная, яркая; звуки насадок — тихо, под каждую сцену.
# Сцены: 0 мясорубка · 3.6 овощерезка (роторный барабан) · 7.2 блендер (ягоды в смузи) · 10.8 раскатка · 14.4 замес · 18.0 кнопка TIME · 21.6 финал
set -e
A="$1"; MUSIC="$2"; VIDEO="$3"; OUT="$4"
d(){ echo "adelay=$1|$1"; }   # мс
F="
[0:a]equalizer=f=280:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2,highshelf=f=7000:g=4,aexciter=amount=1.5:drive=6:blend=0:freq=5000,
     afade=t=in:st=0:d=0.4,afade=t=out:st=23.4:d=1.2,apad,atrim=0:24.6[mus];
[1:a]atrim=2:6.2,asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st=3.4:d=0.8,volume=0.12,$(d 0)[s1];
[2:a]atrim=3:7.4,asetpts=PTS-STARTPTS,afade=t=in:d=0.5,afade=t=out:st=3.4:d=1,volume=0.10,$(d 3500)[s2];
[3:a]volume=0.22,$(d 7500)[s3];
[2:a]atrim=12:16.4,asetpts=PTS-STARTPTS,lowpass=f=1600,afade=t=in:d=0.6,afade=t=out:st=3.4:d=1,volume=0.10,$(d 10700)[s4];
[4:a]atrim=10:14.4,asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st=3.4:d=1,volume=0.9,$(d 14300)[s5];
[5:a]volume=0.25,$(d 19300)[s6];
[s1][s2][s3][s4][s5][s6]amix=inputs=6:normalize=0,highpass=f=90,lowpass=f=11000[sfx];
[mus][sfx]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:24.6[mix]"
ffmpeg -y -loglevel error -i "$MUSIC" -i $A/grinder.mp3 -i $A/slicer.mp3 -i $A/plop.mp3 -i $A/knead.mp3 -i $A/beep.mp3 \
  -filter_complex "$F" -map "[mix]" -ar 48000 -c:a pcm_s16le "$OUT.wav"
ffmpeg -y -loglevel error -i "$VIDEO" -i "$OUT.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
rm -f "$OUT.wav"
