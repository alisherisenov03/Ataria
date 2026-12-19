# Слайды 2–5 карусели «Пирог Снежинка». Запуск: python3 slides.py (из этой папки)
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1350
FD='../../../product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
f=lambda n,s:ImageFont.truetype(FD+n,s)
XB,B,M='Manrope-ExtraBold.ttf','Manrope-Bold.ttf','Manrope-Medium.ttf'
GOLD=(226,188,116); CREAM=(252,244,230); SOFT=(232,218,198); LINE=(226,188,116,90)
raw=Image.open('cover_raw.png').convert('RGB').resize((W,H),Image.LANCZOS)
logo=Image.open('../../../logo/ataria_znak_white.png').convert('RGBA')
logo=logo.resize((84,round(logo.height*84/logo.width)),Image.LANCZOS)

def bg():
    b=raw.filter(ImageFilter.GaussianBlur(38)).convert('RGBA')
    b=Image.alpha_composite(b,Image.new('RGBA',(W,H),(22,13,7,205)))
    return b

def frame(im,n,kicker,title):
    d=ImageDraw.Draw(im)
    d.text((72,70),kicker,font=f(XB,28),fill=GOLD)
    d.text((70,108),title,font=f(XB,76),fill=CREAM)
    d.text((W-72,74),f'{n}/5',font=f(B,28),fill=SOFT,anchor='ra')
    im.alpha_composite(logo,(W-84-60,H-logo.height-52))
    return d

def rows(d,y,items,size=40,gap=60,x=72,bullet=True):
    for t in items:
        cont=t.startswith('~'); t=t.lstrip('~')
        if bullet and not cont: d.ellipse((x,y+size*0.45,x+12,y+size*0.45+12),fill=GOLD)
        d.text((x+(34 if bullet else 0),y),t,font=f(M,size),fill=CREAM); y+=gap
    return y

def box(im,y,h,lines):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
    od.rounded_rectangle((60,y,W-60,y+h),28,fill=(255,240,215,22),outline=LINE,width=2)
    im.alpha_composite(ov); d=ImageDraw.Draw(im); yy=y+30
    for i,t in enumerate(lines):
        d.text((96,yy),t,font=f(B if i==0 else M,38 if i==0 else 34),fill=GOLD if i==0 else CREAM); yy+=52
    return d

# 2 — тесто
im=bg(); d=frame(im,2,'ШАГ 1','ТЕСТО')
y=rows(d,270,['500 г муки','250 мл тёплого молока','7 г сухих дрожжей','50 г сахара','1 яйцо','60 г мягкого сливочного масла','щепотка соли'],size=46,gap=78)
box(im,y+50,250,['В комбайне ATARIA:','крюк, скорость 1–2','месить 8–10 минут, таймер — и свободны','потом накрыть и 1 час в тепло'])
im.convert('RGB').save('s2.jpg',quality=93)

# 3 — сборка (схема)
im=bg(); d=frame(im,3,'ШАГ 2','СБОРКА')
d.text((72,232),'Начинка: густое варенье или масло + сахар + корица',font=f(M,34),fill=SOFT)
cy=560; R=128; cxs=[200,540,880]
# a) слои
x=cxs[0]
for i in range(4):
    yy=cy+50-i*26
    d.ellipse((x-R,yy-R*0.32,x+R,yy+R*0.32),fill=(214,170,110) if i%2==0 else (196,150,92),outline=(120,70,40),width=3)
    if i<3: d.ellipse((x-R+18,yy-R*0.32-6,x+R-18,yy+R*0.32-14),fill=(122,40,52))
d.ellipse((x-R,cy-28-R*0.32,x+R,cy-28+R*0.32),fill=(222,180,120),outline=(120,70,40),width=3)
# b) надрезы
x=cxs[1]
d.ellipse((x-R,cy-R,x+R,cy+R),fill=(222,180,120),outline=(120,70,40),width=3)
for k in range(16):
    a=k*math.pi/8; d.line((x+44*math.cos(a),cy+44*math.sin(a),x+R*math.cos(a),cy+R*math.sin(a)),fill=(120,70,40),width=3)
d.ellipse((x-40,cy-40,x+40,cy+40),outline=GOLD,width=5)
# c) звезда
x=cxs[2]; pts=[]
for k in range(16):
    r=R if k%2==0 else R*0.55; a=k*math.pi/8-math.pi/2
    pts.append((x+r*math.cos(a),cy+r*math.sin(a)))
d.polygon(pts,fill=(222,170,100),outline=(120,70,40))
for k in range(8):
    a=k*math.pi/4-math.pi/2
    d.arc((x+70*math.cos(a)-26,cy+70*math.sin(a)-26,x+70*math.cos(a)+26,cy+70*math.sin(a)+26),20,250,fill=(122,40,52),width=5)
for i,(x,t) in enumerate(zip(cxs,['4 круга','16 лучей','звезда'])):
    d.text((x,cy+R+40),t,font=f(XB,34),fill=GOLD,anchor='ma')
    if i<2: d.text(((cxs[i]+cxs[i+1])/2,cy),'→',font=f(B,44),fill=SOFT,anchor='mm')
rows(d,860,['делим тесто на 4 части, раскатываем круги по 26 см',
            'кладём слоями: круг, начинка — и так 3 раза,',
            '~сверху четвёртый круг без начинки',
            'в центр стакан, режем на 16 лучей',
            'два соседних луча скручиваем друг от друга 2 раза,',
            '~кончики защипываем'],size=35,gap=62)
im.convert('RGB').save('s3.jpg',quality=93)

# 4 — выпечка
im=bg(); d=frame(im,4,'ШАГ 3','ВЫПЕЧКА')
y=rows(d,290,['20 минут дать пирогу отдохнуть','смазать желтком','180° — 20–25 минут до золотистого','остудить 10 минут, сверху пудра'],size=46,gap=96)
box(im,y+70,310,['Чтобы точно получилось:','варенье густое — жидкое вытечет','скручивайте смелее, тесто прощает','звезда растёт в духовке, оставьте место','на противне'])
im.convert('RGB').save('s4.jpg',quality=93)

# 5 — финал: фото + вопрос
im=raw.copy().convert('RGBA')
ov=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
for yy in range(H-620,H):
    a=int(235*((yy-(H-620))/620)**0.9); od.line([(0,yy),(W,yy)],fill=(22,13,7,a))
im=Image.alpha_composite(im,ov); d=ImageDraw.Draw(im)
d.text((W-72,74),'5/5',font=f(B,28),fill=CREAM,anchor='ra')
d.text((72,H-430),'Испечёте —',font=f(XB,72),fill=CREAM)
d.text((72,H-345),'покажите звезду',font=f(XB,72),fill=CREAM)
d.text((72,H-240),'Пишите в комментах: с вареньем или с корицей? 👇'.replace(' 👇',''),font=f(M,34),fill=SOFT)
d.text((72,H-186),'Сохраните, чтобы не потерять',font=f(B,34),fill=GOLD)
im.alpha_composite(logo,(W-84-60,H-logo.height-52))
im.convert('RGB').save('s5.jpg',quality=93)
print('ok')
