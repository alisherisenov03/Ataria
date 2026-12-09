from PIL import Image, ImageDraw, ImageFont
import sys
O='/home/user/Ataria/brand/photos/pillow2_wave/model3d/'
F='/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
I=lambda w,s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',s)
NAVY=(31,42,68); BG=(247,245,241); RED=(176,58,46)
def load(n): return Image.open(f'out_{n}.png').convert('RGB')
# annotate end view
e=load('end'); d=ImageDraw.Draw(e); f=I('Medium',30)
def hdim(y,x1,x2,t):
    d.line([(x1,y),(x2,y)],fill=RED,width=3)
    for x in (x1,x2): d.line([(x,y-12),(x,y+12)],fill=RED,width=3)
    tw=d.textlength(t,font=f); d.rectangle([((x1+x2-tw)/2-10,y-22),((x1+x2+tw)/2+10,y+22)],fill=BG); d.text(((x1+x2-tw)/2,y-18),t,font=f,fill=RED)
def vdim(x,y1,y2,t,side):
    d.line([(x,y1),(x,y2)],fill=RED,width=3)
    for y in (y1,y2): d.line([(x-12,y),(x+12,y)],fill=RED,width=3)
    tw=d.textlength(t,font=f); tx=x+20 if side>0 else x-20-tw
    d.text((tx,(y1+y2)/2-18),t,font=f,fill=RED)
px=lambda z: 900-z*40; py=lambda y: 400-(y-6.5)*40
hdim(py(0)+50,px(17.5),px(-17.5),'35 см')
d.line([(px(-12.5),py(13)),(px(-17.5)+80,py(13))],fill=RED,width=1)
vdim(px(-17.5)+60,py(13),py(0),'13 см',1)
vdim(px(17.5)-60,py(11),py(0),'11 см',-1)
d.line([(px(12),py(11)),(px(17.5)-60,py(11))],fill=RED,width=1)
d.text((px(-12.5)-150,py(13)-75),'высокий валик',font=I('Regular',26),fill=NAVY)
d.text((px(12)-110,py(11)-75),'низкий валик',font=I('Regular',26),fill=NAVY)
e.save(O+'view_end_profile.png')
fr=load('front'); d=ImageDraw.Draw(fr)
s=700/24; x1=1000-30*s; x2=1000+30*s; y=350+(6.5+1.5)*s+20
hdim(y,x1,x2,'60 см'); fr.save(O+'view_front_low_roller.png')
for n,fn in [('hero','view_hero_3-4.png'),('top','view_top.png'),('back','view_back_high_roller.png'),('flip','view_flipped_zipper.png'),('label','view_label_closeup.png'),('endpersp','view_end_3-4.png')]:
    load(n).save(O+fn)
# board
Wb=2160; pad=60
items=[('Вид 3/4',O+'view_hero_3-4.png'),('Торец: профиль «волна»',O+'view_end_profile.png'),('Вид сверху',O+'view_top.png'),('Перевёрнута: низ с молнией',O+'view_flipped_zipper.png'),('Спереди: сторона низкого валика, бирка',O+'view_front_low_roller.png'),('Сзади: сторона высокого валика',O+'view_back_high_roller.png'),('Бирка крупно',O+'view_label_closeup.png'),('Торец 3/4',O+'view_end_3-4.png')]
rows=[[0],[1],[2,3],[4],[5],[6,7]]
ims={i:Image.open(p) for i,(t,p) in enumerate(items)}
layout=[];y=330
for r in rows:
    cw=(Wb-pad*(len(r)+1))//len(r)
    hs=[]
    for i in r:
        im=ims[i]; sc=cw/im.width; hs.append(int(im.height*sc))
    h=max(hs); layout.append((r,y,cw,h)); y+=h+110
H=y+380
B=Image.new('RGB',(Wb,H),BG); d=ImageDraw.Draw(B)
t=ImageFont.truetype(F,120); t.set_variation_by_axes([500])
d.text((pad,70),'ATARIA · Подушка «Волна»',font=t,fill=NAVY)
d.text((pad,230),'3D-эталон по реальным фото и видео · проверка параметров · 0 кредитов',font=I('Regular',38),fill=(90,96,110))
for r,y0,cw,h in layout:
    for k,i in enumerate(r):
        x=pad+k*(cw+pad); im=ims[i].resize((cw,int(ims[i].height*cw/ims[i].width)),Image.LANCZOS)
        B.paste(im,(x,y0+40)); d.text((x,y0-5),items[i][0],font=I('Medium',36),fill=NAVY)
spec=['Размер 60 × 35 см; валики 13 см и 11 см; плавная ложбинка между ними; низ плоский.',
'Чехол: белый трикотаж с объёмными точками; на торцах — мелкий плоский узор.',
'Знак-крылья вытканы тон-в-тон: сверху, по бокам, на торцах и снизу.',
'Тёмно-синий кант: только по контуру торцов (волна + вертикальные рёбра), снизу канта нет.',
'Бирка: маленькая чёрная, вертикальная, у нижнего угла, рядом с кантом.',
'Молния: белая, на нижней стороне, по центру вдоль длинной стороны.']
yy=H-360
for s_ in spec: d.text((pad,yy),'•  '+s_,font=I('Regular',36),fill=NAVY); yy+=56
B.save(O+'wave_3d_etalon_board.jpg',quality=92); print(B.size)
