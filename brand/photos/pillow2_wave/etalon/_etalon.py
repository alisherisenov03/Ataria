# Эталон «Волна»: реальные кадры владельца + разметка деталей. 0 кредитов.
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance
R='/home/user/Ataria/brand/photos/pillow2_wave/real/'
O='/home/user/Ataria/brand/photos/pillow2_wave/etalon/'
SERIF='/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
I=lambda w,s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',s)
NAVY=(31,42,68); IV=(247,244,238); GR=(105,110,122)
W,H=2160,2700; PH=1880   # photo area height
def load(f): return ImageOps.exif_transpose(Image.open(R+f)).convert('RGB')
def grade(im):
    im=ImageEnhance.Brightness(im).enhance(1.04); return ImageEnhance.Contrast(im).enhance(1.03)
def page(src,box,title,marks,legend,out,inset=None):
    im=grade(load(src)).crop(box); s=W/im.width
    im=im.resize((W,int(im.height*s)),Image.LANCZOS)
    oy=(im.height-PH)//2; im=im.crop((0,oy,W,oy+PH))
    P=Image.new('RGB',(W,H),IV); P.paste(im,(0,0)); d=ImageDraw.Draw(P)
    # title chip
    t=ImageFont.truetype(SERIF,78); t.set_variation_by_axes([550])
    d.text((70,PH+40),title,font=t,fill=NAVY)
    if inset:
        f,ib,pos,cap=inset; ii=grade(load(f)).crop(ib); iw=640; ii=ii.resize((iw,int(ii.height*iw/ii.width)),Image.LANCZOS)
        x,y=pos; d.rounded_rectangle([x-8,y-8,x+iw+8,y+ii.height+8],radius=18,fill=(255,255,255)); P.paste(ii,(x,y))
        d.rounded_rectangle([x,y+ii.height-70,x+iw,y+ii.height],radius=0,fill=(31,42,68)); 
        d.text((x+24,y+ii.height-58),cap,font=I('Medium',36),fill=(255,255,255))
    f=I('SemiBold',44)
    for n,(x,y) in marks:
        X=(x-box[0])*s; Y=(y-box[1])*s-oy
        d.ellipse([X-38,Y-38,X+38,Y+38],fill=(255,255,255)); d.ellipse([X-32,Y-32,X+32,Y+32],fill=NAVY)
        tw=d.textlength(str(n),font=f); d.text((X-tw/2,Y-28),str(n),font=f,fill=(255,255,255))
    y=PH+170; fl=I('Regular',40); fb=I('SemiBold',40)
    for n,txt in legend:
        d.ellipse([70,y+2,118,y+50],fill=NAVY); tw=d.textlength(str(n),font=I('SemiBold',30)); d.text((94-tw/2,y+7),str(n),font=I('SemiBold',30),fill=(255,255,255))
        d.text((150,y+2),txt,font=fl,fill=NAVY); y+=74
    P.resize((1080,1350),Image.LANCZOS).save(O+out,quality=94)
# 1 — общий вид (фото 01)
page('01_top_three_quarter.jpg',(100,560,1832,2725),'Общий вид',
 [(1,(1050,1560)),(2,(672,1617)),(3,(1640,1355)),(4,(372,1945)),(5,(1250,1760))],
 [(1,'Размер 60 × 35 см, цельный блок memory foam, края мягко скруглены'),
  (2,'Знак-крылья ATARIA вытканы тон-в-тон, разбросаны по чехлу'),
  (3,'Тёмно-синий кант — только по контуру двух торцов'),
  (4,'Торец: гладкий трикотаж с мелким узором, без пупырышек'),
  (5,'Верх и бока: белый трикотаж с объёмными точками рядами')],'wave_etalon_1_general.jpg')
# 2 — волна (фото 03) + вставка бирки (кадр 13 с)
page('03_side_wave.jpg',(0,800,1932,2481),'Профиль «волна»',
 [(1,(560,1070)),(2,(1080,1300)),(3,(1400,1420)),(4,(1548,1640)),(5,(1200,1665)),(6,(1010,1480))],
 [(1,'Валик'),
  (2,'Плавная ложбинка между валиками'),
  (3,'Второй валик. Валики 13 см и 11 см, низ плоский'),
  (4,'Кант идёт по волне и вниз по вертикальным рёбрам торца'),
  (5,'По нижнему краю торца канта нет'),
  (6,'Знак-крылья вытканы и на торце'),
  ('Б','Бирка: чёрная, ATARIA, вшита в нижний шов торца у угла')],'wave_etalon_2_profile.jpg',
 inset=('gd_frame_13s_label.jpg',(560,1520,1060,1890),(1470,1150),'Бирка ATARIA'))
# 3 — низ (кадр 45 с)
page('gd_frame_45s_zipper.jpg',(0,480,1080,1420),'Низ подушки',
 [(1,(560,785)),(2,(905,828)),(3,(430,640)),(4,(400,1150))],
 [(1,'Белая молния вдоль длинной стороны, по центру низа'),
  (2,'Бегунок у края — молния почти незаметна снаружи'),
  (3,'Знак-крылья вытканы и на нижней стороне'),
  (4,'Низ ровный, тот же трикотаж с точками')],'wave_etalon_3_bottom.jpg')
