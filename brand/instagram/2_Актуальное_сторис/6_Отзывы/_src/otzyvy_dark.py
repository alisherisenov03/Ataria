# Шаблон «Отзывы» — тёмная премиальная версия (одна карточка по центру)
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H=os.path.dirname(os.path.abspath(__file__))
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1080,1920
INK=(242,236,227); GOLD=(196,160,116); GREY=(160,150,138)
def bg():
    y=np.linspace(0,1,HH)[:,None]; x=np.linspace(-1,1,W)[None,:]
    top=np.array([46,41,37]); bot=np.array([22,20,18])
    g=top*(1-y[...,None])+bot*y[...,None]
    r=np.sqrt(x**2+((y-0.35)*1.6)**2)
    g=g*(1.18-0.35*np.clip(r,0,1.4)[...,None])   # мягкий свет в центре, виньетка по краям
    g+=np.random.default_rng(3).normal(0,1.8,(HH,W,1))
    return Image.fromarray(np.clip(g,0,255).astype('uint8'))
def ctext(d,y,t,font,fill,track=0):
    w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
    for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
def make(name,hint):
    im=bg(); d=ImageDraw.Draw(im)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((230,int(230*lg.height/lg.width)),Image.LANCZOS)
    lg=Image.merge('RGBA',[Image.new('L',lg.size,c) for c in INK]+[lg.split()[3]])
    im.paste(lg,((W-lg.width)//2,120),lg)
    ctext(d,205,'ОТЗЫВЫ',f('Manrope-Bold.ttf',24),GOLD,track=7)
    ctext(d,255,'Что говорят',f('CormorantG-SemiBold.ttf',84),INK)
    ctext(d,345,'наши покупатели',f('CormorantG-MediumItalic.ttf',84),INK)
    d=ImageDraw.Draw(im)  # центр пустой — сюда владелец ставит фото отзыва
    d.line((440,1712,640,1712),fill=GOLD,width=2)
    ctext(d,1735,'Спасибо, что готовите с ATARIA',f('CormorantG-MediumItalic.ttf',46),INK)
    ctext(d,1800,'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',26),GREY)
    im.save(os.path.join(H,'..',name))
make('01_отзыв_тёмный_ЧИСТЫЙ.png',False)
