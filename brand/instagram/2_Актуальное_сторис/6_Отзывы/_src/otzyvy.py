# Шаблон сторис «Отзывы»: фон + лого + заголовок + место под скриншот отзыва
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H=os.path.dirname(os.path.abspath(__file__))
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1080,1920
INK=(40,34,29); TAN=(176,141,106); GREY=(120,110,100)

def bg():
    y=np.linspace(0,1,HH)[:,None]; x=np.linspace(-1,1,W)[None,:]
    top=np.array([238,233,225]); bot=np.array([222,212,198])
    g=top[None,None,:]*(1-y[...,None])+bot[None,None,:]*y[...,None]
    g=g*(1-0.05*(x[...,None]**2))
    g+=np.random.default_rng(3).normal(0,2.2,(HH,W,1))
    return Image.fromarray(np.clip(g,0,255).astype('uint8'))

def ctext(d,y,t,font,fill,track=0):
    if track:
        w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
        for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
    else:
        d.text(((W-d.textlength(t,font=font))/2,y),t,font=font,fill=fill)

def card(im,box,hint):
    x0,y0,x1,y1=box
    sh=Image.new('L',im.size,0); ImageDraw.Draw(sh).rounded_rectangle((x0,y0+14,x1,y1+14),36,fill=70)
    sh=sh.filter(ImageFilter.GaussianBlur(28))
    im.paste(Image.new('RGB',im.size,(120,100,80)),(0,0),sh)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle(box,36,fill=(250,248,245),outline=(225,215,203),width=2)
    if hint:
        cx,cy=(x0+x1)/2,(y0+y1)/2
        for i in range(x0+40,x1-40,28): d.line((i,y0+40,min(i+14,x1-40),y0+40),fill=(205,192,178),width=2); d.line((i,y1-40,min(i+14,x1-40),y1-40),fill=(205,192,178),width=2)
        for j in range(y0+40,y1-40,28): d.line((x0+40,j,x0+40,min(j+14,y1-40)),fill=(205,192,178),width=2); d.line((x1-40,j,x1-40,min(j+14,y1-40)),fill=(205,192,178),width=2)
        ctext(d,cy-40,'место для фото отзыва',f('Manrope-Medium.ttf',34),(170,155,140))
        ctext(d,cy+10,'(в Instagram: стикер → фото)',f('Manrope-Light.ttf',28),(185,172,158))

def make(name,cards,hint):
    im=bg(); d=ImageDraw.Draw(im)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((230,int(230*lg.height/lg.width)),Image.LANCZOS)
    im.paste(lg,((W-lg.width)//2,120),lg)
    ctext(d,205,'ОТЗЫВЫ',f('Manrope-Bold.ttf',24),TAN,track=7)
    ctext(d,255,'Что говорят',f('CormorantG-SemiBold.ttf',84),INK)
    ctext(d,345,'наши покупатели',f('CormorantG-MediumItalic.ttf',84),INK)
    for b in cards: card(im,b,hint)
    d=ImageDraw.Draw(im)
    ctext(d,1712,'Спасибо, что готовите с ATARIA',f('CormorantG-MediumItalic.ttf',46),INK)
    ctext(d,1778,'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',26),GREY)
    im.save(os.path.join(H,'..',name))

one=[(110,500,970,1640)]
two=[(110,490,970,1050),(110,1090,970,1650)]
make('01_отзыв_один_ЧИСТЫЙ.png',one,False)
make('02_отзыва_два_ЧИСТЫЙ.png',two,False)
make('_пример_разметки_один.png',one,True)
make('_пример_разметки_два.png',two,True)
