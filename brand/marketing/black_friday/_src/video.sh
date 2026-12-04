#!/bin/bash
# Рекламный ролик 9:16 (~16 с) из слайдов акции: плавный зум + смена кадров. Без звука — музыку добавить в Ads Manager.
set -e
D="$1"; T=$(mktemp -d)
python3 - "$D" "$T" <<'PY'
import sys, os
from PIL import Image, ImageFilter
D, T = sys.argv[1], sys.argv[2]
fr = [os.path.join(D, "Сторис_9x16/01.jpg")] + [os.path.join(D, f"Instagram_4x5/{i:02d}.jpg") for i in range(2, 7)] + [os.path.join(D, "Сторис_9x16/02.jpg")]
for k, f in enumerate(fr):
    im = Image.open(f).convert('RGB')
    if im.size != (1080, 1920):
        bg = im.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(40)); bg = Image.blend(bg, Image.new('RGB', bg.size, (0, 0, 0)), .5)
        bg.paste(im, (0, (1920 - im.height) // 2)); im = bg
    im.save(os.path.join(T, f'f{k}.png'))
PY
DUR=(3 2 2 2 2 2 3); ARGS=(); FILT=""
for k in 0 1 2 3 4 5 6; do
  d=${DUR[$k]}; n=$((d*30))
  ARGS+=(-i "$T/f$k.png")
  FILT+="[$k:v]scale=1188:2112,zoompan=z='min(zoom+0.0008,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=$n:s=1080x1920:fps=30,setsar=1[v$k];"
done
FILT+="[v0][v1]xfade=transition=fade:duration=0.4:offset=2.6[x1];"
o=2.6; prev=x1
for k in 2 3 4 5 6; do o=$(python3 -c "print(round($o+${DUR[$((k-1))]}-0.4,2))"); FILT+="[$prev][v$k]xfade=transition=slideleft:duration=0.4:offset=$o[x$k];"; prev=x$k; done
ffmpeg -y -loglevel error "${ARGS[@]}" -filter_complex "${FILT%;}" -map "[$prev]" -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart "$D/Ролик_9x16.mp4"
rm -rf "$T"
