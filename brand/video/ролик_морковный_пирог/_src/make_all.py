import sys; sys.path.insert(0,'.')
from build import *
OUT=os.path.join(ROOT,'готовые'); os.makedirs(OUT,exist_ok=True)
C2=(250,150,470,836); CB=(200,60,520,924); CS=(200,150,520,924); CZ=(40,60,640,1138); CP=(60,100,600,1067)
def T(name,lines,font='caveat',y=270,size=126):
    p=f"{TMP}/{name}.png"; text_png(lines,p,y=y,font=font,size=size); return p
which=sys.argv[1:] or ['1','2','3','4','5']
if '1' in which:
    P=[segment('p1','v2',6,4.5,C2,texts=[(T('p1',[('Морковный пирог','🥕')],font='marck',size=118),0.2,4.5)],zoom=0.04),
       segment('p2','v2',15,4,C2,texts=[(T('p2',[('Натираем морковку',None)]),0.2,4)]),
       segment('p3','v3',22,3.5,CB,texts=[(T('p3',[('Надеваем венчик',None)]),0.2,3.5)]),
       segment('p4','v3',30,3.5,CS,texts=[(T('p4',[('Яйца и сахар',None)]),0.2,3.5)]),
       segment('p5','v3',36,3.5,CZ,texts=[(T('p5',[('Нежно взбиваем','✨')]),0.2,3.5)],zoom=0.04),
       segment('p6','v3',41.5,4.5,CZ,texts=[(T('p6',[('Мука и корица',None)]),0.2,4.5)]),
       segment('p7','v3',66,4.5,CZ,texts=[(T('p7',[('Добавляем морковку','🥕')]),0.2,4.5)]),
       segment('p8','v3',55,3,CZ,zoom=0.05),
       segment('p9','v3',83,8.5,CP,texts=[(T('p9a',[('Осталось только испечь','❤️')]),0.3,4.6),(T('p9b',[('Готовим с любовью',None),('вместе с ATARIA','✨')],size=118),4.8,8.5)])]
    join(P,os.path.join(OUT,'01_Морковный_пирог_рецепт.mp4'))
if '2' in which:
    P=[segment('i1','v3',18.5,4,CB,texts=[(T('i1',[('Девушка:',None),('хочу iPhone','📱')],size=134),0.3,4)],zoom=0.04),
       segment('i2','v3',36,5,CZ,texts=[(T('i2',[('Женщина:',None),('хочу кухонный',None),('комбайн ATARIA','❤️')],size=118),0.3,5)],zoom=0.05)]
    join(P,os.path.join(OUT,'02_Девушка_хочу_iPhone_Женщина_ATARIA.mp4'),xf=0.3)
if '3' in which:
    P=[segment('n1','v3',22,4.5,CB,texts=[(T('n1',[('Моё желание',None),('на Новый год','🎄')],font='marck',size=124),0.3,4.5)],snow=True,zoom=0.04),
       segment('n2','v3',83,6,CP,texts=[(T('n2',[('кухонный комбайн',None),('ATARIA','✨')],size=130),0.3,6)],snow=True)]
    join(P,os.path.join(OUT,'03_Моё_желание_на_Новый_год.mp4'))
if '4' in which:
    P=[segment('w1','v2',6,4.5,C2,texts=[(T('w1',[('Моё желание',None),('на 2027 год','✨')],size=134),0.3,4.5)],snow=True,zoom=0.04),
       segment('w2','v3',64,5.5,CZ,texts=[(T('w2',[('готовить с любовью',None),('вместе с ATARIA','❤️')],size=124),0.3,5.5)],snow=True,zoom=0.04)]
    join(P,os.path.join(OUT,'04_Моё_желание_на_2027.mp4'))
if '5' in which:
    join([segment('s1','v2',5,7,C2,texts=[(T('s1',[('Морковка для пирога','🥕')],size=108),0.3,7)],zoom=0.06)],os.path.join(OUT,'05_Коротко_тёрка_морковь.mp4'))
    join([segment('s2','v3',34,6,CZ,texts=[(T('s2',[('Воздушно','✨')]),0.3,6)],zoom=0.06)],os.path.join(OUT,'06_Коротко_венчик.mp4'))
    join([segment('s3','v3',64,7,CZ,texts=[(T('s3',[('Вот это красота','😍')]),0.3,7)],zoom=0.05)],os.path.join(OUT,'07_Коротко_тесто_с_морковью.mp4'))
    join([segment('s4','v3',83,8,CP,texts=[(T('s4',[('ммм…','🤤')],size=140),0.3,8)],zoom=0.04)],os.path.join(OUT,'08_Коротко_тесто_в_форму.mp4'))
print('done',which)
