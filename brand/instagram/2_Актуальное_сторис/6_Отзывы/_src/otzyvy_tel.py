# Отзывы: фото «телефон + комбайн» (Nano Banana) + текст бренда сверху и снизу
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
H=os.path.dirname(os.path.abspath(__file__))
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1536,2752; K=1536/1080; INK=(242,236,227); GOLD=(196,160,116); GREY=(175,165,152)
def ctext(d,y,t,font,fill,track=0):
    w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
    for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
def make(src,out):
    im=Image.open(H+'/телефон/'+src).convert('RGB')
    a=np.asarray(im).astype(float)
    m=np.zeros(HH); t=int(560*K); b=int(330*K); m[:t]=np.linspace(0.85,0,t)**1.3; m[HH-b:]=np.linspace(0,0.85,b)**1.3
    a=a*(1-m[:,None,None])+np.array([16,14,13])*m[:,None,None]
    im=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(im)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((int(230*K),int(230*K*lg.height/lg.width)),Image.LANCZOS)
    lg=Image.merge('RGBA',[Image.new('L',lg.size,c) for c in INK]+[lg.split()[3]])
    im.paste(lg,((W-lg.width)//2,int(110*K)),lg)
    ctext(d,int(195*K),'ОТЗЫВЫ',f('Manrope-Bold.ttf',int(24*K)),GOLD,track=int(7*K))
    ctext(d,int(240*K),'Что говорят',f('CormorantG-SemiBold.ttf',int(80*K)),INK)
    ctext(d,int(325*K),'наши покупатели',f('CormorantG-MediumItalic.ttf',int(80*K)),INK)
    d.line((int(440*K),int(1712*K),int(640*K),int(1712*K)),fill=GOLD,width=3)
    ctext(d,int(1735*K),'Спасибо, что готовите с ATARIA',f('CormorantG-MediumItalic.ttf',int(46*K)),INK)
    ctext(d,int(1800*K),'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',int(26*K)),GREY)
    im.save(os.path.join(H,'..',out))
make('t1.png','08_телефон_на_подставке.png')
make('t2.png','09_телефон_на_столе_чай.png')
make('t3.png','10_телефон_баурсаки.png')
