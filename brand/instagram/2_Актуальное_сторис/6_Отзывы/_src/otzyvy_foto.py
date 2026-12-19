# «Отзывы» на фоне фото с комбайном: текст сверху, карточка под скриншот, комбайн снизу
import numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); SP='/home/user/Ataria/brand/instagram/story_photos/'
FD='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s: ImageFont.truetype(FD+n,s)
W,HH=1080,1920
def ctext(d,y,t,font,fill,track=0):
    w=sum(d.textlength(c,font=font) for c in t)+track*(len(t)-1); x=(W-w)/2
    for c in t: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+track
def make(src,out,shift,dark=False,cards=((150,470,930,1060),)):
    ph=Image.open(SP+src).convert('RGB'); ph=ph.resize((W,int(ph.height*W/ph.width)),Image.LANCZOS)
    a=np.asarray(ph).astype(float)
    canvas=np.zeros((HH,W,3))
    y0=shift  # строка холста, где начинается фото
    top=a[:40].mean(axis=(0,1))
    canvas[:]=top
    ys=np.arange(HH)-y0; m=(ys>=0)&(ys<a.shape[0])
    canvas[m]=a[ys[m]]
    # мягкий стык сверху
    fe=120
    for i in range(fe):
        r=y0+i
        if 0<=r<HH: canvas[r]=canvas[r]*(i/fe)+top*(1-i/fe)
    im=Image.fromarray(np.clip(canvas,0,255).astype('uint8'))
    # затемнение/высветление под текст сверху
    g=np.linspace(1,0,700)[:,None]**1.5
    ov=Image.new('RGB',(W,HH),(20,18,16) if dark else (240,236,230))
    mk=np.zeros((HH,W)); mk[:700]=g*(0.55 if dark else 0.35)
    im=Image.composite(ov,im,Image.fromarray((mk*255).astype('uint8')))
    INK=(245,240,232) if dark else (40,34,29); TAN=(200,170,135) if dark else (150,115,82)
    d=ImageDraw.Draw(im)
    lg=Image.open(H+'/logo_black.png'); lg=lg.resize((230,int(230*lg.height/lg.width)),Image.LANCZOS)
    if dark: lg=Image.merge('RGBA',[Image.new('L',lg.size,240)]*3+[lg.split()[3]])
    im.paste(lg,((W-lg.width)//2,110),lg)
    ctext(d,195,'ОТЗЫВЫ',f('Manrope-Bold.ttf',24),TAN,track=7)
    ctext(d,240,'Что говорят',f('CormorantG-SemiBold.ttf',80),INK)
    ctext(d,325,'наши покупатели',f('CormorantG-MediumItalic.ttf',80),INK)
    for b in cards:
        x0,y0b,x1,y1=b
        sh=Image.new('L',im.size,0); ImageDraw.Draw(sh).rounded_rectangle((x0,y0b+16,x1,y1+16),34,fill=90)
        im.paste(Image.new('RGB',im.size,(30,25,20)),(0,0),sh.filter(ImageFilter.GaussianBlur(26)))
        ImageDraw.Draw(im).rounded_rectangle(b,34,fill=(250,248,245))
    d=ImageDraw.Draw(im)
    # нижняя плашка со спасибо
    band=Image.new('L',im.size,0); ImageDraw.Draw(band).rounded_rectangle((170,1760,910,1880),60,fill=225)
    im.paste(Image.new('RGB',im.size,(250,247,242)),(0,0),band)
    ctext(d,1768,'Спасибо, что готовите с ATARIA',f('CormorantG-MediumItalic.ttf',40),(40,34,29))
    ctext(d,1826,'Kaspi · WhatsApp +7 700 110 49 70',f('Manrope-Medium.ttf',24),(110,100,90))
    im.save(os.path.join(H,'..',out))
make('p1_front.jpg','03_фон_комбайн_спереди.png',260)
make('p2_open.jpg','04_фон_голова_откинута.png',360)
make('p4_noodles.jpg','05_фон_лапша.png',280)
make('p10_graphite.jpg','06_фон_тёмный.png',260,dark=True)
make('p1_front.jpg','07_фон_спереди_два_отзыва.png',380,cards=((150,450,930,830),(150,860,930,1240)))
