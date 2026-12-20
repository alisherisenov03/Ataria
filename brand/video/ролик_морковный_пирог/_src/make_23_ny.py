# «Моё желание на Новый год» v2: ~10 с, больше кадров товара, без снега, без звука. Текст стиль A поверх всего ролика.
import sys; sys.path.insert(0,'.')
from build import *
SRC['b']='/home/user/Ataria/brand/video/ролик_23мин/исходник_23мин.mov'
OUT='/home/user/Ataria/brand/video/ролик_23мин/готовые'
CB=(740,200,1420,2524); CH=(440,400,1720,3058); F=(0,0,2160,3840); FZ=(120,213,1920,3413)
P=[segment('ny1','b',75,2.2,CB,zoom=0.03),
   segment('ny2','b',163,1.9,CH,zoom=0.03),
   segment('ny3','b',315,1.7,F,zoom=0.04),
   segment('ny4','b',1062,1.7,F,zoom=0.04),
   segment('ny5','b',1105,1.7,FZ,zoom=0.04),
   segment('ny6','b',95,2.6,CB,zoom=0.03)]
tmp=TMP+'/ny_base.mp4'; join(P,tmp,xf=0.25)
t1=TMP+'/ny_t1.png'; t2=TMP+'/ny_t2.png'
text_a('МОЁ ЖЕЛАНИЕ НА НОВЫЙ ГОД',['кухонный комбайн','ATARIA'],t1,big=116,em='🎄')
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',tmp],capture_output=True,text=True).stdout)
a,b=4.1,dur
fc="[1:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[x];[0:v][x]overlay=0:0[o]"
subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-loop','1','-t',str(dur),'-i',t1,
  '-filter_complex',fc,'-map','[o]','-an','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
  os.path.join(OUT,'03_Моё_желание_на_Новый_год_v2.mp4')],check=True)
print('done',dur)
