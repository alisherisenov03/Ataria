cd "$(dirname "$0")/code"; mkdir -p ../nyb/C8 ../nyb/K8 ../nyb/CK8
CLAY=1 python3 takt8.py still 12.3,15.5 ../nyb/K8/k 720 14 > ../nyb/t8k.log 2>&1 &
T0=6.2 T1=10.05 python3 takt8.py anim ../nyb/CK8 720 14 1 0 > ../nyb/t8c.log 2>&1 & wait
for k in 0 1 2; do CLAY=1 T0=10 T1=18 python3 takt8.py anim ../nyb/C8 576 4 3 $k > ../nyb/t8_$k.log 2>&1 & done; wait; ls ../nyb/C8 | wc -l
