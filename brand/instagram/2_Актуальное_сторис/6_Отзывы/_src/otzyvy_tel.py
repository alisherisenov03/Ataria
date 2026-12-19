# Отзывы: фото «телефон + комбайн» (Nano Banana) + текст бренда сверху и снизу
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
H=os.path.dirname(os.path.abspath(__file__))
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1080,1920; INK=(242,236,227); GOLD=(196,160,116); GREY=(175,165,152)
def ctext(d,y,t,font,fill,track=0):
    w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
    for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
def make(src,out):
    im=Image.open(H+'/телефон/'+src).convert('RGB').resize((W,HH),Image.LANCZOS)
    a=np.asarray(im).astype(float)
    m=np.zeros(HH); m[:560]=np.linspace(0.85,0,560)**1.3; m[HH-330:]=np.linspace(0,0.85,330)**1.3
    a=a*(1-m[:,None,None])+np.array([16,14,13])*m[:,None,None]
    im=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(im)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((230,int(230*lg.height/lg.width)),Image.LANCZOS)
    lg=Image.merge('RGBA',[Image.new('L',lg.size,c) for c in INK]+[lg.split()[3]])
    im.paste(lg,((W-lg.width)//2,110),lg)
    ctext(d,195,'ОТЗЫВЫ',f('Manrope-Bold.ttf',24),GOLD,track=7)
    ctext(d,240,'Что говорят',f('CormorantG-SemiBold.ttf',80),INK)
    ctext(d,325,'наши покупатели',f('CormorantG-MediumItalic.ttf',80),INK)
    d.line((440,1712,640,1712),fill=GOLD,width=2)
    ctext(d,1735,'Спасибо, что готовите с ATARIA',f('CormorantG-MediumItalic.ttf',46),INK)
    ctext(d,1800,'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',26),GREY)
    im.save(os.path.join(H,'..',out))
make('t1.png','08_телефон_на_подставке.png')
make('t2.png','09_телефон_на_столе_чай.png')
make('t3.png','10_телефон_баурсаки.png')
