"""Единые обложки Reels ATARIA: тёмный графит, тёплый свет, кремовый заголовок. python3 cover.py КАДРЫ ВЫХОД [имя,..]
Кадр настоящий из ролика; меняются только свет, цвет и кадрировка. Видимая зона сетки 3:4: y 240-1680."""
import sys,os,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2); R='/home/user/Ataria/brand/'; W,H=1080,1920
FT=R+'product/sm23/kaspi_cards/v4_новый_год/_src/fonts/CormorantG-SemiBold.ttf'; FL=R+'fonts_hand/Montserrat[wght].ttf'
# имя: (кадр, кроп x0,y0,ширина в долях, сдвиг кадра вниз/вверх, контур главного предмета в долях готового кадра, сила затемнения фона, экспозиция, метка, заголовок)
C={
'01_печенье':('pech',.10,.205,.80,[(.0,.70),(.12,.45),(.27,.22),(.45,.10),(.62,.12),(.72,.25),(.90,.45),(1,.70),(1,.90),(.90,.90),(.80,.70),(.20,.70),(.12,.90),(0,.90)],.90,1.0,'РЕЦЕПТ','Так пахнет\nмой выходной'),
'02_из_темноты':('temn',-.02,-.03,1.04,None,0,1.02,'КУХОННЫЙ КОМБАЙН','ATARIA 6 в 1'),
'03_вязаная_сказка':('skaz',.0,.02,.98,[(.02,.25),(.25,.17),(.5,.22),(.85,.32),(1,.45),(1,.85),(.1,.85),(0,.6)],.62,.80,'НОВОГОДНЯЯ СКАЗКА','Самый тёплый\nподарок'),
'04_желание_2027':('c88.5',.0,.03,1,None,0,.98,'МОРКОВНЫЙ ПИРОГ','Моё желание\nна 2027 год'),
'05_булочки':('bul',.0,.02,1,[(.0,.37),(.12,.15),(.88,.15),(1,.37),(1,.66),(.82,.78),(.80,.97),(.28,.97),(.24,.80),(0,.68)],.90,.92,'РЕЦЕПТ','Самые пышные\nбулочки'),
'06_тирамису':('tir',.06,.02,.94,[(.0,.12),(1,.08),(1,.95),(0,.95)],.75,.80,'РЕЦЕПТ','Тирамису\nс печеньем'),
'07_шпинат':('shp',.0,.0,1,[(.22,.0),(.62,.0),(.66,.36),(1,.45),(1,1),(0,1),(0,.42),(.22,.38)],.80,.80,'РЕЦЕПТ','Фетучини\nиз шпината'),
'08_ёлка_безе':('elka',.0,-.015,1,None,0,.98,'НОВЫЙ ГОД','Ёлка из безе'),
'09_раскатка':('ras',.0,.0,1,[(.02,.33),(.80,.13),(1,.28),(1,1),(.5,1),(.30,.5),(.05,.47)],.80,.76,'НАСАДКИ','Раскатка\nдля теста'),
'10_детали':('ruch',.0,.0,1,None,0,1.0,'ДЕТАЛИ','Сила\nв деталях'),
'11_обзор_насадок':('nas',.0,.0,1,None,0,.96,'НАСАДКИ','Обзор насадок'),
'12_булочки_с_корицей':('kor',.06,.255,.745,None,0,1.0,'РЕЦЕПТ','Булочки\nс корицей'),
'13_новогодний_10_секунд':('ng',.0,-.02,1,None,0,1.0,'НОВЫЙ ГОД','Последние\n10 секунд'),
'14_варежка':('var',.0,.0,1,[(.10,.30),(.3,.14),(.7,.14),(.97,.30),(.97,.62),(.8,.76),(.2,.76),(.10,.6)],.72,.96,'НОВЫЙ ГОД','Загляните\nв наше окошко'),
'15_зайчонок':('zay',.0,.04,1,None,0,.92,'НОВЫЙ ГОД','Кто съел крем?'),
'16_новый_облёт':('obl',.0,-.115,1,None,0,.96,'КУХОННЫЙ КОМБАЙН','Со всех сторон'),
'17_лента':('len',.0,.02,1,None,0,1.0,'НОВЫЙ ГОД','Кому-то\nочень повезёт'),
'18_отсчёт':('ots',.0,.0,1,None,0,1.0,'НОВЫЙ ГОД','До Нового года'),
'19_десять_секунд_семья':('fam',.0,.02,1,None,0,1.0,'НОВЫЙ ГОД','Последние\n10 секунд'),
'20_десять_секунд_объятия':('obn',.0,.0,1,None,0,.90,'НОВЫЙ ГОД','Последние\n10 секунд'),
}
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def crop(im,x,y,w):
    h0,w0=im.shape[:2]; s=W/(w*w0); M=np.float64([[s,0,-x*w0*s],[0,s,-y*h0*s]]); f=cv2.INTER_AREA if s<1 else cv2.INTER_LANCZOS4
    if s<.7: im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); M[:,:2]*=2
    return cv2.warpAffine(im,M,(W,H),flags=f if f!=cv2.INTER_AREA else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
TXT=os.environ.get('TEXT','1')=='1'   # TEXT=0: без заголовка
def grade(im,poly,bg,ex):
    a=im.astype(np.float32)/255; Y,X=np.mgrid[0:H,0:W].astype(np.float32); hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV); hh,sa,va=cv2.split(hsv)
    # ярко-зелёный уводим в глубокий оливково-изумрудный
    g=ss(hh,56,70)*(1-ss(hh,150,175))*ss(sa,.42,.62); hsv[...,0]=hh+g*9; hsv[...,1]=sa*(1-.34*g); hsv[...,2]=va*(1-.14*g)
    # жёлто-оранжевый чуть спокойнее
    o=ss(hh,8,20)*(1-ss(hh,48,56))*ss(sa,.55,.85); hsv[...,1]*=1-.14*o
    cr=ss(hh,44,52)*(1-ss(hh,80,100))*(1-ss(sa,.40,.58)); hsv[...,0]=hsv[...,0]*(1-cr)+38*cr   # зеленоватый крем в тёплый
    # холодные синие тона окна и инея тише
    b=ss(hh,185,200)*(1-ss(hh,232,240))*ss(sa,.12,.3); hsv[...,1]*=1-.45*b
    a=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
    lum=a@np.float32([.07,.72,.21])
    if poly:
        m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[np.int32([(x*W,y*H) for x,y in poly])],1.); soft=cv2.GaussianBlur(m,(0,0),46)
        white=ss(lum,.34,.62)*(1-ss(sa,.20,.40)); white=cv2.ximgproc.guidedFilter(a,white.astype(np.float32),14,1e-3) if hasattr(cv2,'ximgproc') else cv2.GaussianBlur(white,(0,0),2.0)
        k=(1-soft)*(.55+.45*np.clip(white,0,1))+soft*.0; k=np.clip(k,0,1)*bg
        dark=a**1.5*.16+np.float32([.030,.033,.034]); a=a*(1-k[...,None])+dark*k[...,None]
    # экспозиция предмета, мягкая S-кривая
    a=np.clip(a*ex,0,1.2); a=a/(1+.10*a)*1.09; c=np.clip(a,0,1); a=c*(1-.42)+.42*(c*c*(3-2*c))
    # единый свет: тень графит, света тёплые
    l=(a@np.float32([.07,.72,.21]))[...,None]; a=l+(a-l)*.93; sh=1-ss(l,0,.42); hi=ss(l,.35,.95)
    a=a*(1-.10*sh)+np.float32([.052,.053,.050])*.55*sh; a*=1+hi*np.float32([-.115,-.022,.030])
    # виньетка и низ под заголовок
    r=np.hypot((X-W/2)/(W*.74),(Y-H*(.44 if TXT else .5))/(H*.56)); v=1-.62*ss(r,.52,1.22); a*=v[...,None]
    t=ss(Y,H*(.565 if TXT else .84),H*(.80 if TXT else 1.02))[...,None]; q_=.93 if TXT else .72; base=np.float32([.050,.056,.062]); a=a*(1-q_*t)+base*q_*t
    a=np.clip(a,0,1); u=a+(a-cv2.GaussianBlur(a,(0,0),1.5))*.35; return (np.clip(u,0,1)*255).astype(np.uint8)
def text(im,lab,ttl):
    if not TXT: return im
    p=Image.fromarray(im[...,::-1]).convert('RGBA'); d=ImageDraw.Draw(p); L=ttl.split('\n'); sz=122
    f=ImageFont.truetype(FT,sz)
    while max(d.textlength(x,font=f) for x in L)>900: sz-=2; f=ImageFont.truetype(FT,sz)
    fl=ImageFont.truetype(FL,30); fl.set_variation_by_axes([500]); y1=1610; lh=112; y0=y1-lh*(len(L)-1)   # нижняя строка всегда на одной линии
    def sp(s,y,sp_=9):
        w=sum(d.textlength(c,font=fl)+sp_ for c in s)-sp_; x=(W-w)/2
        for c in s: d.text((x,y),c,font=fl,fill=(206,170,110,255),anchor='ls'); x+=d.textlength(c,font=fl)+sp_
    sp(lab,y0-130)
    for i,x in enumerate(L): d.text((W/2,y0+i*lh),x,font=f,fill=(246,239,227,255),anchor='ms',features=['lnum'])
    return np.array(p.convert('RGB'))[...,::-1]
def clean(k,im):
    """надпись самого ролика не должна спорить с заголовком обложки"""
    if k=='pech': y=462; h=300; b=cv2.GaussianBlur(im[y:y+h][::-1],(0,0),9); im=im.copy(); im[y-h:y]=b; e=im[y-14:y+14].copy(); im[y-14:y+14]=cv2.GaussianBlur(im[y-40:y+40],(0,0),6)[26:54]
    if k=='zay': h=im.shape[0]; y=int(h*.955); im=im.copy(); r=im[y:]; g=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY); m=cv2.dilate(((g.astype(int)-cv2.medianBlur(g,31).astype(int))>14).astype(np.uint8)*255,np.ones((5,5),np.uint8)); im[y:]=cv2.inpaint(r,m,5,cv2.INPAINT_TELEA)
    if k=='kor':
        x0,x1,y0,y1=205,520,335,415; r=im[y0:y1,x0:x1]; g=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY).astype(np.float32); m=(np.abs(g-cv2.medianBlur(g.astype(np.uint8),31).astype(np.float32))>13).astype(np.uint8)*255; m=cv2.dilate(m,np.ones((5,5),np.uint8)); im=im.copy(); im[y0:y1,x0:x1]=cv2.inpaint(r,m,5,cv2.INPAINT_TELEA)
    return im
def topfade(k,im):
    if k=='kor': y=np.arange(H,dtype=np.float32)[:,None,None]; return (im*(.05+.95*ss(y,175,440))).astype(np.uint8)
    if k!='obl': return im
    y=np.arange(H,dtype=np.float32)[:,None,None]; a=ss(y,212,232); c=np.float32([16,24,34])*(.55+.45*ss(y,0,232)); return (im*a+c*(1-a)).astype(np.uint8)
def blue(o,g):   # экран комбайна оставляем родного синего цвета
    b=o.astype(np.float32); m=((b[...,0]>90)&(b[...,0]>b[...,2]*1.35)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8))
    m=cv2.GaussianBlur(m.astype(np.float32),(0,0),2)[...,None]; return (g*(1-m)+b*m).astype(np.uint8)
def main():
    S,D=sys.argv[1:3]; os.makedirs(D,exist_ok=True); N=sys.argv[3].split(',') if len(sys.argv)>3 else list(C)
    for n in N:
        q=C[n]; im=clean(q[0],cv2.imread(f'{S}/{q[0]}.png')); o=crop(im,*q[1:4]); g=blue(o,grade(o,*q[4:7])) if q[0] in('ots','fam') else grade(o,*q[4:7]); im=text(topfade(q[0],g),*q[7:9]); cv2.imwrite(f'{D}/{n}.jpg',im,[1,95])
    F=[cv2.resize(cv2.imread(f'{D}/{n}.jpg')[240:1680],(360,480),interpolation=3) for n in C if os.path.exists(f'{D}/{n}.jpg')]
    while len(F)%6: F.append(np.full_like(F[0],12))
    cv2.imwrite(f'{D}/_сетка.jpg',np.vstack([np.hstack([cv2.copyMakeBorder(x,2,2,2,2,0,value=(12,10,8)) for x in F[i:i+6]]) for i in range(0,len(F),6)]),[1,93])
main()
