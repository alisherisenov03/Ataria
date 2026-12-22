# Реклама для Facebook/Instagram 9:16 ~19 с из реальной 4K-съёмки. Стиль A. Факты только из разрешённого списка. Без звука.
import sys; sys.path.insert(0,'.')
from build import *
SRC['b']='/home/user/Ataria/brand/video/ролик_23мин/исходник_23мин.mov'
OUT='/home/user/Ataria/brand/video/реклама_facebook'; os.makedirs(OUT,exist_ok=True)
C2=(250,150,470,836); CB=(740,200,1420,2524); F=(0,0,2160,3840); FZ=(120,213,1920,3413)
def A(n,l,lines,em=None,big=112):
    p=f"{TMP}/fb_{n}.png"; text_a(l,lines,p,big=big,em=em); return p
P=[segment('fb1','b',75,3.2,CB,texts=[(A('1','КУХОННЫЙ КОМБАЙН ATARIA',['пирог без усилий?']),0.2,3.2)],zoom=0.04),
   segment('fb2','b',186,3,F,texts=[(A('2','МОЩНОСТЬ 2000 ВТ',['медный мотор']),0.15,3)],zoom=0.04),
   segment('fb3','v2',6,3,C2,texts=[(A('3','12 НАСАДОК',['тёрка, мясорубка, блендер']),0.15,3)],zoom=0.03),
   segment('fb4','b',1105,3,FZ,texts=[(A('4','МЕТАЛЛИЧЕСКИЕ ШЕСТЕРНИ',['даже густое тесто']),0.15,3)],zoom=0.04),
   segment('fb5','b',1242,3,F,texts=[(A('5','ЧАША 7 ЛИТРОВ',['таймер до 15 минут']),0.15,3)],zoom=0.03),
   segment('fb6','b',95,4.2,CB,texts=[(A('6','ГАРАНТИЯ 12 МЕСЯЦЕВ',['ATARIA','ссылка в профиле'],'🤍',112),0.15,4.2)],zoom=0.03)]
join(P,os.path.join(OUT,'01_Реклама_ATARIA_9x16.mp4'),xf=0.25)
print('done')
