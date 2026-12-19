# Ежедневные сторис ATARIA: готовые фото сторис + рубрика, заголовок, вопрос (стикер-опрос ставится в Instagram)
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
H=os.path.dirname(os.path.abspath(__file__)); SP='/home/user/Ataria/brand/instagram/story_photos/'
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1536,2752
def ctext(d,y,t,font,fill,track=0):
    w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
    for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
DAYS=[
 ('01_Пн_утро','n0_wide.jpg','УТРО С ATARIA','Доброе утро','с чего начнём неделю?','Баурсаки или блины?',False),
 ('02_Вт_насадки','p6_attachments.jpg','ДЕТАЛЬ ДНЯ','Крюк, лопатка, венчик','полированный металл','Какой насадкой пользуетесь чаще?',False),
 ('03_Ср_мясорубка','p3_grinder.jpg','НАСАДКА НЕДЕЛИ','Мясорубка','одна база — шесть приборов','Какую насадку показать в следующий раз?',False),
 ('04_Чт_тесто','p2_open.jpg','ДЕНЬ ТЕСТА','Тесто без усилий','чаша 7 литров — на всю семью','Какое тесто месите чаще?',False),
 ('05_Пт_лагман','p4_noodles.jpg','ВЕЧЕР СЕМЬИ','Пятничный лагман','лапша своими руками','Что готовите на ужин в пятницу?',False),
 ('06_Сб_выходной','p1_front.jpg','ВЫХОДНЫЕ','Так пахнет','мой выходной','Что печёте на выходных?',False),
 ('07_Вс_факты','p10_graphite.jpg','ПОЧЕМУ ATARIA','2000 Вт мощности','медный мотор · металлические шестерни','Гарантия 12 месяцев · Kaspi',True)]
for name,src,lab,t1,t2,q,dark in DAYS:
    im=Image.open(SP+src).convert('RGB'); a=np.asarray(im).astype(float)
    m=np.zeros(HH); t=820; b=560
    m[:t]=np.linspace(0.80,0,t)**1.4; m[HH-b:]=np.linspace(0,0.80,b)**1.4
    col=np.array([18,16,14]) if dark else np.array([244,240,234])
    a=a*(1-m[:,None,None])+col*m[:,None,None]; im=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(im)
    INK=(242,236,227) if dark else (38,32,27); ACC=(200,165,120) if dark else (150,112,78); SUB=(200,190,178) if dark else (95,85,75)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((300,int(300*lg.height/lg.width)),Image.LANCZOS)
    if dark: lg=Image.merge('RGBA',[Image.new('L',lg.size,v) for v in INK]+[lg.split()[3]])
    im.paste(lg,((W-lg.width)//2,150),lg)
    ctext(d,270,lab,f('Manrope-Bold.ttf',32),ACC,track=10)
    ctext(d,335,t1,f('CormorantG-SemiBold.ttf',118),INK)
    ctext(d,470,t2,f('CormorantG-MediumItalic.ttf',84 if len(t2)<34 else 68),INK)
    ctext(d,HH-300,q,f('CormorantG-MediumItalic.ttf',66),INK)
    ctext(d,HH-190,'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',30),SUB)
    im.save(os.path.join(H,'..',name+'.png'))
