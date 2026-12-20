# Ролики из 23-минутной 4K-съёмки (морковный пирог) в стиле A. Кадрирование в координатах 2160x3840.
# Планшет с сериалом (первые 3 мин, слева) обрезан кадрированием. Звук убран.
import sys; sys.path.insert(0,'.')
from build import *
SRC['b']='/home/user/Ataria/brand/video/ролик_23мин/исходник_23мин.mov'
OUT='/home/user/Ataria/brand/video/ролик_23мин/готовые'; os.makedirs(OUT,exist_ok=True)
CA=(700,300,1460,2596); CB=(740,200,1420,2524); CE=(440,1700,1204,2140); CH=(720,400,1440,2560); F=(0,0,2160,3840); FZ=(120,213,1920,3413)
def A(name,label,lines,em=None,big=112):
    p=f"{TMP}/b_{name}.png"; text_a(label,lines,p,big=big,em=em); return p
def S(name,t,d,crop,label=None,lines=None,em=None,big=112,zoom=0.03,snow=False,t0=0.2,t1=None,speed=1.0):
    tx=[(A(name,label,lines,em,big),t0,t1 or d)] if lines else []
    return segment('b_'+name,'b',t,d,crop,texts=tx,zoom=zoom,snow=snow,speed=speed)
which=sys.argv[1:] or ['1','2','3','4','5']
if '1' in which:
    P=[S('r1',55,4,CA,'РЕЦЕПТ',['Морковный пирог'],'🥕',120),
       S('r2',83,5,CB,'ШАГ 1',['надеваем венчик'],speed=1.2,zoom=0.0),
       S('r3',138,4,CE,'ШАГ 2',['яйца и сахар']),
       S('r4',163,3.5,CH),
       S('r5',184,3.5,F,'ШАГ 3',['взбиваем']),
       S('r5b',315,2.5,F,None,['до пышности'],'✨'),
       S('r6',456.5,2.5,F,'ШАГ 4',['меняем на лопатку'],speed=1.6,zoom=0.0),
       S('r6b',470,1.5,F),
       S('r7',645,3.5,F,'ШАГ 5',['мука и корица']),
       S('r8',790,3,FZ),
       S('r9',880,3.5,F,'ШАГ 6',['добавляем яйцо']),
       S('r10',1060,3.5,F,'ШАГ 7',['тёртая морковь'],'🥕'),
       S('r11',1075,3,F,None,['и грецкие орехи']),
       S('r12',1105,3.5,FZ),
       S('r13',1240,4,F,'ШАГ 8',['выливаем в форму']),
       S('r14',1310,5,F,'ATARIA',['готовим с любовью'],'🤍',t0=0.4)]
    join(P,os.path.join(OUT,'01_Морковный_пирог_полный_рецепт_4K.mp4'))
if '2' in which:
    join([S('i1',163,4,CH,'ДЕВУШКА',['хочу iPhone'],None,124,t0=0.3),
          S('i2',95,5,CB,'ЖЕНЩИНА',['хочу кухонный','комбайн ATARIA'],None,116,t0=0.3)],os.path.join(OUT,'02_Девушка_хочу_iPhone_Женщина_ATARIA.mp4'),xf=0.3)
if '3' in which:
    join([S('n1',75,4.5,CB,'МОЁ ЖЕЛАНИЕ',['на Новый год'],'🎄',124,snow=True,t0=0.3),
          S('n2',1105,6,FZ,'ЗАГАДЫВАЮ',['кухонный комбайн','ATARIA'],None,116,snow=True,t0=0.3)],os.path.join(OUT,'03_Моё_желание_на_Новый_год.mp4'))
if '4' in which:
    join([S('w1',140,4.5,CE,'МОЁ ЖЕЛАНИЕ',['на 2027 год'],'✨',124,snow=True,t0=0.3),
          S('w2',1240,5.5,F,'ГОТОВИТЬ С ЛЮБОВЬЮ',['вместе с ATARIA'],None,116,snow=True,t0=0.3)],os.path.join(OUT,'04_Моё_желание_на_2027.mp4'))
if '5' in which:
    join([S('s1',163,6,CH,'ATARIA',['начинаем'],None,130,zoom=0.05,t0=0.3)],os.path.join(OUT,'05_Коротко_головка_опускается.mp4'))
    join([S('s2',313,7,F,'ВЕНЧИК',['воздушно'],'✨',130,zoom=0.05,t0=0.3)],os.path.join(OUT,'06_Коротко_пышная_масса.mp4'))
    join([S('s3',1058,8,F,'МОРКОВЬ И ОРЕХИ',['самое вкусное'],'🥕',zoom=0.04,t0=0.3)],os.path.join(OUT,'07_Коротко_морковь_и_орехи.mp4'))
    join([S('s4',1100,6,FZ,'ЛОПАТКА',['нежный замес'],None,124,zoom=0.05,t0=0.3)],os.path.join(OUT,'08_Коротко_замес.mp4'))
    join([S('s5',1240,8,F,'ПОЧТИ ГОТОВО',['ммм…'],None,140,zoom=0.04,t0=0.3)],os.path.join(OUT,'09_Коротко_в_форму.mp4'))
print('done',which)
