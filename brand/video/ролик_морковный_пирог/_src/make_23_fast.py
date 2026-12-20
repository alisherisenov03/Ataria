# Быстрый рецепт ~15 с: сначала долгий кадр комбайна, потом быстрые кадры процесса. Одна надпись на весь ролик. Без звука.
import sys; sys.path.insert(0,'.')
from build import *
SRC['b']='/home/user/Ataria/brand/video/ролик_23мин/исходник_23мин.mov'
OUT='/home/user/Ataria/brand/video/ролик_23мин/готовые'
C2=(250,150,470,836); CE=(440,1700,1204,2140); CB=(740,200,1420,2524); F=(0,0,2160,3840); FZ=(120,213,1920,3413)
P=[segment('fs01','b',75,3.0,CB,zoom=0.04),
   segment('fs02','b',84,1.2,CB,speed=1.6),
   segment('fs03','b',136,1.0,CE),
   segment('fs04','b',141,1.0,CE),
   segment('fs05','b',186,1.1,F),
   segment('fs06','b',315,1.0,F),
   segment('fs07','b',800,1.0,FZ),
   segment('fs08','v2',6,1.1,C2),
   segment('fs09','b',1062,1.0,F),
   segment('fs10','b',1076,0.9,F),
   segment('fs11','b',1105,1.1,FZ),
   segment('fs12','b',1242,1.3,F),
   segment('fs13','b',95,2.0,CB,zoom=0.03)]
base=TMP+'/fs_base.mp4'; join(P,base,xf=0.1)
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',base],capture_output=True,text=True).stdout)
for name,label,em in [('11_Моё_желание_на_2027_быстрый_рецепт.mp4','МОЁ ЖЕЛАНИЕ НА 2027 ГОД','✨'),
                      ('12_Какой_подарок_я_хочу_на_Новый_год.mp4','КАКОЙ ПОДАРОК Я ХОЧУ НА НОВЫЙ ГОД','🎁')]:
    t=TMP+'/fs_t.png'; text_a(label,['кухонный комбайн','ATARIA'],t,big=116,em=em)
    subprocess.run(['ffmpeg','-v','error','-y','-i',base,'-loop','1','-t',str(dur),'-i',t,'-filter_complex',
      "[1:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[x];[0:v][x]overlay=0:0[o]",'-map','[o]','-an','-c:v','libx264','-preset','slow',
      '-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',os.path.join(OUT,name)],check=True)
print('done',dur)
