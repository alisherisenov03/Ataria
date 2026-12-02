#!/bin/bash
# Звук ролика «6 в 1»: музыка + озвучка (женский голос, ElevenLabs) + звуки приборов (Epidemic Sound), музыка приглушается под голос.
set -e
A="$1"; MUSIC="$2"; VIDEO="$3"; OUT="$4"
d(){ echo "adelay=$1|$1"; }   # мс
F="
[0:a]volume=0.55,afade=t=in:st=0:d=0.6,afade=t=out:st=23.6:d=1,apad,atrim=0:24.6[mus];
[1:a]$(d 600),volume=1.0[v2];[2:a]$(d 4100)[v3];[3:a]$(d 7700)[v4];[4:a]$(d 11200)[v5];[5:a]$(d 14800)[v6];[6:a]$(d 18700)[v7];[7:a]$(d 21900),volume=1.1[v8];
[v2][v3][v4][v5][v6][v7][v8]amix=inputs=7:normalize=0,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,volume=1.6[vo];
[vo]asplit=2[vo1][vosc];
[mus][vosc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[musd];
[8:a]atrim=5:9,asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st=3.3:d=0.7,volume=0.22,$(d 0)[s1];
[9:a]atrim=0:4,asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st=3.2:d=0.8,volume=0.35,$(d 3600)[s2];
[10:a]volume=0.4,$(d 7650)[s3a];[11:a]volume=0.3,$(d 8350)[s3b];
[12:a]atrim=1:8.6,asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st=6.6:d=1,volume=0.16,$(d 10800)[s4];
[13:a]volume=0.5,$(d 19300)[s5];
[14:a]volume=0.25,$(d 21200)[s6];
[s1][s2][s3a][s3b][s4][s5][s6]amix=inputs=7:normalize=0,lowpass=f=12000[sfx];
[musd][vo1][sfx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:24.6[mix]"
ffmpeg -y -loglevel error -i "$MUSIC" -i $A/vo2.mp3 -i $A/vo3.mp3 -i $A/vo4.mp3 -i $A/vo5.mp3 -i $A/vo6.mp3 -i $A/vo7.mp3 -i $A/vo8.mp3 \
  -i $A/grinder.mp3 -i $A/grate.mp3 -i $A/splash.mp3 -i $A/splash.mp3 -i $A/motor.mp3 -i $A/beep.mp3 -i $A/whoosh.mp3 \
  -filter_complex "$F" -map "[mix]" -ar 48000 -c:a pcm_s16le "$OUT.wav"
ffmpeg -y -loglevel error -i "$VIDEO" -i "$OUT.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
rm -f "$OUT.wav"
