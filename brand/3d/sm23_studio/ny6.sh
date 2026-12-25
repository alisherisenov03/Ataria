cd "$(dirname "$0")/code"; export STEP=2
for s in p1 p2 p3 p4; do
for r in "0 32" "32 64" "64 97"; do python3 nyp.py anim $s ../nyb/Q/$s 360 6 $r > ../nyb/q_$s"_${r% *}".log 2>&1 & done; wait
ffmpeg -y -v error -framerate 12 -pattern_type glob -i "../nyb/Q/$s/f*.png" -vf scale=720:1280:flags=lanczos -r 24 -c:v libx264 -crf 14 -pix_fmt yuv420p ../nyb/q_$s.mp4 && touch ../nyb/q_$s.done
done
