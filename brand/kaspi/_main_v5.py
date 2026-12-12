# Главная v5: исходник Kaspi + коробка, вписанная в сцену (цвет, контактная и падающая тени), премиальная подпись.
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S=1800
base=Image.open('wave_35x60/original/k01.jpg').convert('RGB').resize((S,S),Image.LANCZOS)
can=np.asarray(base).astype(np.float32)/255
bx=cv2.imread('wave_35x60/gen/box_cutout.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/255
rgb,al=bx[...,:3][...,::-1],bx[...,3]
sc=0.74; w,h=int(bx.shape[1]*sc),int(bx.shape[0]*sc)
rgb=cv2.resize(rgb,(w,h),interpolation=cv2.INTER_AREA); al=cv2.resize(al,(w,h),interpolation=cv2.INTER_AREA)
# цвет под тёплую сцену: тёплый оттенок, приподнятые чёрные как в фото
rgb=np.clip(rgb*np.array([1.06,1.0,0.92])+np.array([0.018,0.012,0.006]),0,1)
rgb=cv2.GaussianBlur(rgb,(0,0),1.5); al=cv2.GaussianBlur(al,(0,0),1.2)
X0,Y0=30,S-h-40
# точки дна коробки (в координатах вырезки, масштаб): левый низ (15,433), правый низ (845,674) у исходника -> масштаб
def P(x,y): return (X0+x*sc, Y0+y*sc)
bl,br,brr=P(15,433),P(845,674),P(1033,592)
# 1) падающая тень вправо-назад (свет слева-спереди)
sh=np.zeros((S,S),np.float32)
poly=np.array([bl,br,brr,(brr[0]+160,brr[1]-60),(br[0]+190,br[1]-20),(bl[0]+220,bl[1]-30)],np.float32)
cv2.fillPoly(sh,[poly.astype(np.int32)],1.0); sh=cv2.GaussianBlur(sh,(0,0),34)*0.55
# 2) контактная тень (AO) вдоль нижних рёбер
ao=np.zeros((S,S),np.float32)
cv2.line(ao,tuple(map(int,bl)),tuple(map(int,br)),1.0,14); cv2.line(ao,tuple(map(int,br)),tuple(map(int,brr)),1.0,14)
ao=cv2.GaussianBlur(ao,(0,0),9)*0.55
dark=np.clip(sh+ao,0,0.8)
can=can*(1-dark[...,None])+np.array([0.16,0.12,0.10])*dark[...,None]
# 3) коробка
reg=can[Y0:Y0+h,X0:X0+w]; reg[:]=reg*(1-al[...,None])+rgb*al[...,None]
# 4) лёгкий тёплый отражённый свет от простыни на нижней грани коробки
img=Image.fromarray((np.clip(can,0,1)*255).astype(np.uint8))
# 5) премиальная подпись: золотые линии + разрядка
d=ImageDraw.Draw(img); GOLD=(226,201,140)
f=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf',34)
txt='В  ПОДАРОЧНОЙ  ПРЕМИУМ-КОРОБКЕ'
sp=5; ws=[d.textlength(c,font=f) for c in txt]; tw=sum(ws)+sp*(len(txt)-1)
cy=610; x=S/2-tw/2
for c,wd in zip(txt,ws): d.text((x,cy),c,font=f,fill=GOLD,anchor='lm'); x+=wd+sp
for sgn in (-1,1):
    x1=S/2+sgn*(tw/2+30); x2=S/2+sgn*(tw/2+150)
    d.line([(x1,cy),(x2,cy)],fill=GOLD,width=2)
    d.polygon([(x1+sgn*-2,cy),(x1+sgn*8,cy-6),(x1+sgn*18,cy),(x1+sgn*8,cy+6)],fill=GOLD)
img.save('wave_35x60/kaspi_01_main_v5.jpg',quality=96)
