# «Подарок родным на Новый год»: ~13 с, только кадры с комбайном, одна надпись на весь ролик, без снега и звука.
import sys; sys.path.insert(0,'.')
from build import *
SRC['b']='/home/user/Ataria/brand/video/ролик_23мин/исходник_23мин.mov'
OUT='/home/user/Ataria/brand/video/ролик_23мин/готовые'
CE=(440,1700,1204,2140); CB=(740,200,1420,2524); CH=(720,400,1440,2560); F=(0,0,2160,3840); FZ=(120,213,1920,3413)
P=[segment('gf1','b',75,2.0,CB,zoom=0.03),
   segment('gf2','v2',6,1.9,(250,150,470,836),zoom=0.03),
   segment('gf3','b',84,1.9,CB,speed=1.3),
   segment('gf4','b',140,1.7,CE,zoom=0.03),
   segment('gf5','b',184,1.7,F,zoom=0.04),
   segment('gf6','b',1075,1.7,F,zoom=0.04),
   segment('gf7','b',1242,1.9,F,zoom=0.03),
   segment('gf8','b',95,2.6,CB,zoom=0.03)]
tmp=TMP+'/gf_base.mp4'; join(P,tmp,xf=0.25)
t1=TMP+'/gf_t1.png'; t2=TMP+'/gf_t2.png'
text_a('ПОДАРОК РОДНЫМ НА НОВЫЙ ГОД',['кухонный комбайн','ATARIA'],t1,big=116,em='🎁')
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',tmp],capture_output=True,text=True).stdout)
a,b=4.1,dur
fc="[1:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[x];[0:v][x]overlay=0:0[o]"
subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-loop','1','-t',str(dur),'-i',t1,
  '-filter_complex',fc,'-map','[o]','-an','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
  os.path.join(OUT,'10_Подарок_родным_на_Новый_год.mp4')],check=True)
print('done',dur)
