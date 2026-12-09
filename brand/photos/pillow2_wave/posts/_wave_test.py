# Тестовый кадр «Волна» без генерации: реальное фото владельца 03_side_wave.jpg + ретушь + текст
import sys
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
R='/home/user/Ataria/brand/photos/pillow2_wave/real/03_side_wave.jpg'
F='/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/'
import glob
cg=sorted(glob.glob(F+'*'))
out=sys.argv[1]
im=ImageOps.exif_transpose(Image.open(R)).convert('RGB')
W,H=im.size                      # 1932x2576
cw=W-110; ch=int(cw*5/4)
top=H-ch-40
im=im.crop((0,top,cw,top+ch)).resize((2160,2700),Image.LANCZOS)
# мягкая цветокоррекция: чуть тепла, мягкий контраст
a=np.asarray(im).astype(np.float32)/255
a=a**0.96
a[...,0]*=1.01; a[...,2]*=0.985
a=np.clip(a,0,1)
im=Image.fromarray((a*255).astype(np.uint8))
im=ImageEnhance.Contrast(im).enhance(1.04)
# градиент сверху (стена) и снизу (покрывало) под текст
ov=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
for y in range(0,760):
    al=int(185*(1-y/760)**1.6); d.line([(0,y),(2160,y)],fill=(247,244,237,al))
for y in range(2700-640,2700):
    t=(y-(2700-640))/640; al=int(215*t**1.4); d.line([(0,y),(2160,y)],fill=(247,244,237,al))
im=Image.alpha_composite(im.convert('RGBA'),ov)
d=ImageDraw.Draw(im)
NAVY=(31,42,68)
def font(name,size):
    for p in cg:
        if name.lower() in p.lower(): return ImageFont.truetype(p,size)
    return ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Regular.otf',size)
serif=ImageFont.truetype(F+'CormorantGaramond[wght].ttf',170)
try: serif.set_variation_by_axes([500])
except Exception as e: print(e)
inter=lambda w,s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',s)
def ctext(y,txt,f,fill,sp=0):
    if sp:
        ws=[d.textlength(c,font=f) for c in txt]; tw=sum(ws)+sp*(len(txt)-1); x=(2160-tw)/2
        for c,w in zip(txt,ws): d.text((x,y),c,font=f,fill=fill); x+=w+sp
    else:
        tw=d.textlength(txt,font=f); d.text(((2160-tw)/2,y),txt,font=f,fill=fill)
ctext(150,'ATARIA',inter('Medium',46),NAVY,sp=22)
ctext(235,'Подушка «Волна»',serif,NAVY)
d.line([(1020,470),(1140,470)],fill=NAVY,width=3)
f=inter('Regular',50)
ctext(2700-330,'35 × 60 см   ·   валики 13 и 11 см',f,NAVY)
ctext(2700-240,'memory foam   ·   съёмный чехол',f,NAVY)
im.convert('RGB').resize((1080,1350),Image.LANCZOS).save(out,quality=95)
