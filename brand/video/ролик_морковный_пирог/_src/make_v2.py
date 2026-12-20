# Пересборка всех 8 роликов в стиле A (журнальный). Выход: ../готовые_v2/
import sys; sys.path.insert(0,'.')
from build import *
OUT=os.path.join(ROOT,'готовые_v2'); os.makedirs(OUT,exist_ok=True)
C2=(250,150,470,836); CB=(200,60,520,924); CS=(200,150,520,924); CZ=(40,60,640,1138); CP=(60,100,600,1067)
def A(name,label,lines,em=None,big=112):
    p=f"{TMP}/a_{name}.png"; text_a(label,lines,p,big=big,em=em); return p
which=sys.argv[1:] or ['1','2','3','4','5']
if '1' in which:
    P=[segment('p1','v2',6,4.5,C2,texts=[(A('p1','РЕЦЕПТ',['Морковный пирог'],'🥕',120),0.2,4.5)],zoom=0.04),
       segment('p2','v2',15,4,C2,texts=[(A('p2','ШАГ 1',['натираем морковь']),0.2,4)]),
       segment('p3','v3',22,3.5,CB,texts=[(A('p3','ШАГ 2',['надеваем венчик']),0.2,3.5)]),
       segment('p4','v3',30,3.5,CS,texts=[(A('p4','ШАГ 3',['яйца и сахар']),0.2,3.5)]),
       segment('p5','v3',36,3.5,CZ,texts=[(A('p5','ШАГ 4',['нежно взбиваем']),0.2,3.5)],zoom=0.04),
       segment('p6','v3',41.5,4.5,CZ,texts=[(A('p6','ШАГ 5',['мука и корица']),0.2,4.5)]),
       segment('p7','v3',66,4.5,CZ,texts=[(A('p7','ШАГ 6',['добавляем морковь']),0.2,4.5)]),
       segment('p8','v3',55,3,CZ,zoom=0.05),
       segment('p9','v3',83,8.5,CP,texts=[(A('p9a','ШАГ 7',['в форму и в духовку']),0.3,4.6),(A('p9b','ATARIA',['готовим с любовью'],'🤍'),4.8,8.5)])]
    join(P,os.path.join(OUT,'01_Морковный_пирог_рецепт.mp4'))
if '2' in which:
    P=[segment('i1','v3',27,4,CB,texts=[(A('i1','ДЕВУШКА',['хочу iPhone'],None,124),0.3,4)],zoom=0.04),
       segment('i2','v3',63,5,CZ,texts=[(A('i2','ЖЕНЩИНА',['хочу кухонный','комбайн ATARIA'],None,116),0.3,5)],zoom=0.04)]
    join(P,os.path.join(OUT,'02_Девушка_хочу_iPhone_Женщина_ATARIA.mp4'),xf=0.3)
if '3' in which:
    P=[segment('n1','v3',22,4.5,CB,texts=[(A('n1','МОЁ ЖЕЛАНИЕ',['на Новый год'],'🎄',124),0.3,4.5)],snow=True,zoom=0.04),
       segment('n2','v3',63,6,CZ,texts=[(A('n2','ЗАГАДЫВАЮ',['кухонный комбайн','ATARIA'],None,116),0.3,6)],snow=True,zoom=0.03)]
    join(P,os.path.join(OUT,'03_Моё_желание_на_Новый_год.mp4'))
if '4' in which:
    P=[segment('w1','v2',6,4.5,C2,texts=[(A('w1','МОЁ ЖЕЛАНИЕ',['на 2027 год'],'✨',124),0.3,4.5)],snow=True,zoom=0.04),
       segment('w2','v3',64,5.5,CZ,texts=[(A('w2','ГОТОВИТЬ С ЛЮБОВЬЮ',['вместе с ATARIA'],None,116),0.3,5.5)],snow=True,zoom=0.04)]
    join(P,os.path.join(OUT,'04_Моё_желание_на_2027.mp4'))
if '5' in which:
    join([segment('s1','v2',5,7,C2,texts=[(A('s1','НАСАДКА-ТЁРКА',['морковь для пирога'],'🥕'),0.3,7)],zoom=0.06)],os.path.join(OUT,'05_Коротко_тёрка_морковь.mp4'))
    join([segment('s2','v3',34,6,CZ,texts=[(A('s2','ВЕНЧИК ATARIA',['воздушно'],None,130),0.3,6)],zoom=0.06)],os.path.join(OUT,'06_Коротко_венчик.mp4'))
    join([segment('s3','v3',64,7,CZ,texts=[(A('s3','ТЕСТО С МОРКОВЬЮ',['вот это текстура']),0.3,7)],zoom=0.05)],os.path.join(OUT,'07_Коротко_тесто_с_морковью.mp4'))
    join([segment('s4','v3',83,8,CP,texts=[(A('s4','ПОЧТИ ГОТОВО',['ммм…'],None,140),0.3,8)],zoom=0.04)],os.path.join(OUT,'08_Коротко_тесто_в_форму.mp4'))
print('done',which)
